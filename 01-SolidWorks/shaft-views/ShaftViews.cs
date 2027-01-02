using System;
using System.IO;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

// Isolated native drafting adapter. Geometry selection follows the proven
// SteppedShaftDrawing, RemovedSectionProbe and AnnotationProbe operations.
public static partial class ShaftViews
{
    public static bool NativeOnly;
    static bool Detail(IView v) { return v.Type==(int)swDrawingViewTypes_e.swDrawingDetailView; }
    const string DiameterSymbol = "<MOD-DIAM>";
    const double Epsilon = 1e-7;
    public class Slot {
        public string id,label;
        public int index;
        public double station,left,right,width,depth,diameter,lo,hi;
        public bool opened;
        public string[] dims;
    }
    public class Plan {
        public string title,id,material,endSide;
        public double[][] segments,chain;
        public Slot[] slots,cuts;
        public Dictionary<string,double> expected;
    }
    static bool Has(Slot s,string name) { return Array.IndexOf(s.dims,name)>=0; }
    private static T Call<T>(TextWriter log, string name, Func<T> invoke)
    {
        log.WriteLine(DateTimeOffset.Now.ToString("o") + " BEFORE " + name);
        log.Flush();
        var result = invoke();
        log.WriteLine(DateTimeOffset.Now.ToString("o") + " AFTER " + name);
        log.Flush();
        return result;
    }

    private static void Require(bool ok, string error)
    {
        if (!ok) throw new InvalidOperationException(error);
    }

    static double[] Pt(IMathUtility math, IView view, double x, double y, double z)
    {
        var p = (IMathPoint)math.CreatePoint(new[] { x, y, z });
        return (double[])((IMathPoint)p.MultiplyTransform(view.ModelToViewTransform)).ArrayData;
    }
    private static double[] Project(IMathUtility math, IView view, double x, double y)
    {
        IMathPoint point = (IMathPoint)math.CreatePoint(new double[] { x, y, 0 });
        return (double[])((IMathPoint)point.MultiplyTransform(view.ModelToViewTransform)).ArrayData;
    }

    private static Array Visible(IView view, swViewEntityType_e type)
    {
        Array components = view.GetVisibleComponents() as Array;
        if (components != null)
        {
            foreach (Component2 component in components)
            {
                Array entities = view.GetVisibleEntities2(component, (int)type) as Array;
                if (entities != null && entities.Length > 0) return entities;
            }
        }
        Array fallback = view.GetVisibleEntities2(null, (int)type) as Array;
        Require(fallback != null && fallback.Length > 0, "No visible drawing entities of type " + type);
        return fallback;
    }

    private static void Name(IDisplayDimension display, string id, bool diameter, TextWriter log)
    {
        Require(display != null, "Cannot create " + id);
        if (diameter && display.GetText((int)swDimensionTextParts_e.swDimensionTextPrefix) != DiameterSymbol)
            display.SetText((int)swDimensionTextParts_e.swDimensionTextPrefix, DiameterSymbol);
        IAnnotation annotation = (IAnnotation)display.GetAnnotation();
        Require(annotation.SetName(id), "Cannot identify " + id);
        log.WriteLine("Added " + id + ": " + display.GetDimension2(0).SystemValue * 1000);
    }

    private static IEdge FeaturedRim(IView view, double left, double right, double radius)
    {
        IEdge best = null;
        double bestRadius = 0;
        foreach (IEdge edge in Visible(view, swViewEntityType_e.swViewEntityType_Edge))
        {
            var curve = (ICurve)edge.GetCurve();
            if (!curve.IsCircle()) continue;
            var c = (double[])curve.CircleParams;
            if (c[0] < left - Epsilon || c[0] > right + Epsilon || Math.Abs(c[1]) > Epsilon ||
                Math.Abs(c[2]) > Epsilon || Math.Abs(Math.Abs(c[3]) - 1) > Epsilon) continue;
            if (radius > 0 && Math.Abs(c[6] - radius) > Epsilon) continue;
            if (c[6] > bestRadius || radius > 0 && c[0] > ((double[])((ICurve)best.GetCurve()).CircleParams)[0])
            { best = edge; bestRadius = c[6]; }
        }
        Require(best != null, "No native rim at " + left + ".." + right + ", radius " + radius);
        return best;
    }

    private static void AddFeaturedDimensions(ISldWorks app, IModelDoc2 doc, IDrawingDoc drawing,
        IView view, double[][] segments, double[][] chain, TextWriter log)
    {
        Require(drawing.ActivateView(view.Name), "Cannot activate featured shaft view.");
        view.SetDisplayMode3(false, (int)swDisplayMode_e.swHIDDEN_GREYED, false, false);
        doc.ForceRebuild3(false);
        var math = (IMathUtility)app.GetMathUtility();
        var bounds = (double[])view.GetOutline();
        // Select generators at projected stations instead of enumerating every
        // silhouette. Only retry away from the centre when selection actually fails.
        double scale=view.ScaleDecimal;
        for (int i=0;i<segments.Length;i++)
        {
            double a=segments[i][0], b=segments[i][1], r=segments[i][2]/2;
            var middle=Project(math,view,(a+b)/2,0);
            // The two opposing silhouette generators define the diameter.
            double first=1;
            Trace(log,"Associating D"+(i+1)+" first="+first);
            doc.ClearSelection2(true);
            for (int side=0;side<2;side++)
            {
                bool selected=false;
                foreach (double fraction in new[] {0.5,0.25,0.75,0.1,0.9})
                {
                    var modelX=a+fraction*(b-a);
                    var point=fraction==0.5?middle:Project(math,view,modelX,0);
                    var y=point[1]+(side==0?first:-first)*r*scale;
                    foreach (string type in new[] {"SILHOUETTE","EDGE"})
                    {
                        Trace(log,"BEFORE SelectByID2 D"+(i+1)+" side="+side+" "+type+" x="+modelX);
                        selected=doc.Extension.SelectByID2("",type,point[0],y,0,side!=0,0,null,0);
                        Trace(log,"AFTER SelectByID2 D"+(i+1)+" selected="+selected);
                        if (selected) break;
                    }
                    if (selected) break;
                }
                Require(selected,"Missing longitudinal generator "+side+" for D"+(i+1));
            }
            Trace(log,"BEFORE AddVerticalDimension2 D"+(i+1));
            var diameter=(IDisplayDimension)doc.AddVerticalDimension2(middle[0]+segments[i][3],bounds[3]+0.013,0);
            Trace(log,"AFTER AddVerticalDimension2 D"+(i+1));
            diameter.WitnessVisibility = (int)swWitnessLineVisibility_e.swWitnessLineNone;
            Name(diameter, "D" + (i + 1), true, log);
        }
        for (int i = 0; i < chain.Length; i++)
        {
            double a = chain[i][0], b = chain[i][1];
            var left = FeaturedRim(view, a, a, 0);
            var right = FeaturedRim(view, b, b, 0);
            var middle = Project(math, view, (a + b) / 2, 0);
            doc.ClearSelection2(true);
            Require(view.SelectEntity(left, false) && view.SelectEntity(right, true), "Cannot select both axial references.");
            var dim = (IDisplayDimension)doc.AddHorizontalDimension2(middle[0], bounds[1] - chain[i][2], 0);
            Name(dim, "A" + (i + 1), false, log);
            if (chain[i][3] != 0)
            {
                dim.SetText((int)swDimensionTextParts_e.swDimensionTextPrefix, "(");
                dim.SetText((int)swDimensionTextParts_e.swDimensionTextSuffix, ")");
            }
        }
        doc.ClearSelection2(true);
    }

    private static double[] ViewSketchPoint(IMathUtility math, IView view, double[] sheet)
    {
        var point = (IMathPoint)math.CreatePoint(new[] { sheet[0], sheet[1], 0.0 });
        var sketch = (ISketch)view.GetSketch();
        return (double[])((IMathPoint)point.MultiplyTransform(sketch.ModelToSketchTransform)).ArrayData;
    }

    private static void Trace(TextWriter log, string action)
    {
        log.WriteLine(DateTimeOffset.Now.ToString("o") + " " + action);
        log.Flush();
    }

    private static IEdge SlotFloorArc(IView view, string featureName, double x, double radius, TextWriter log)
    {
        var part = (IPartDoc)view.ReferencedDocument;
        var feature = (IFeature)part.FeatureByName(featureName);
        Require(feature != null, "Missing model keyway feature " + featureName);
        foreach (IFace2 face in (Array)feature.GetFaces())
        {
            foreach (IEdge e in (Array)face.GetEdges())
            {
                var curve = (ICurve)e.GetCurve();
                if (!curve.IsCircle()) continue;
                var c = (double[])curve.CircleParams;
                Trace(log, featureName + " circular edge " + String.Join(",", c));
                if (Math.Abs(c[0] - x) < Epsilon && Math.Abs(c[2]) < Epsilon &&
                    Math.Abs(Math.Abs(c[4]) - 1) < Epsilon && Math.Abs(c[6] - radius) < Epsilon) return e;
            }
        }
        throw new InvalidOperationException("No model keyway end arc centered at x=" + x);
    }

    private static void SlotLength(IModelDoc2 doc, IView view, IEdge first, IEdge second, double x,
        double y, double expected, string name, TextWriter log)
    {
        doc.ClearSelection2(true);
        Require(view.SelectEntity(first, false) && view.SelectEntity(second, true), "Cannot associate " + name);
        var dim = (IDisplayDimension)doc.AddHorizontalDimension2(x, y, 0);
        Require(dim != null, "Cannot insert " + name);
        var value = dim.GetDimension2(0);
        bool passed = false;
        foreach (int a in new[] { 1, 2, 3 })
        {
            value.SetArcEndCondition(1, a);
            foreach (int b in new[] { 1, 2, 3 })
            {
                value.SetArcEndCondition(2, b);
                if (Math.Abs(value.SystemValue - expected) < Epsilon) { passed = true; break; }
            }
            if (passed) break;
        }
        Require(passed, "Arc endpoints did not yield " + name + " expected " + expected + ", measured " + value.SystemValue);
        Name(dim, name, false, log);
        if(expected<.016) {
            dim.CenterText=false;
            var annotation=(IAnnotation)dim.GetAnnotation();
            Require(annotation.SetPosition2(x,y,0),"Cannot offset short dimension");
        }
    }

    static void Check(IDisplayDimension d, string name, double expected)
    {
        Require(d != null, "No dimension generated for " + name);
        var a = (IAnnotation)d.GetAnnotation();
        double v = d.GetDimension2(0).SystemValue;
        Require(Math.Abs(v - expected) < 1e-7 && !a.IsDangling() && !d.GetOverride(),
            "Wrong or nonassociative result for " + name + ": " + v);
        Require(a.SetName(name), "Cannot identify " + name);
    }
    static void SectionDimensions(IModelDoc2 doc, IDrawingDoc drawing, IMathUtility math, IView view,
        string label, double x, double nominalDiameter, double width, double depth, Slot slot, TextWriter log)
    {
        var edges = view.GetVisibleEntities2(null, (int)swViewEntityType_e.swViewEntityType_Edge) as Array;
        Require(edges != null, "No section edges.");
        IEdge floor = null, plus = null, minus = null, outline = null;
        foreach (IEdge e in edges)
        {
            var c = (ICurve)e.GetCurve();
            if (c.IsCircle() && Math.Abs(((double[])c.CircleParams)[6] * 2 - nominalDiameter) < 1e-7)
            { outline = e; continue; }
            if (!c.IsLine()) continue;
            var a = (double[])((IVertex)e.GetStartVertex()).GetPoint();
            var b = (double[])((IVertex)e.GetEndVertex()).GetPoint();
            if (Math.Abs(a[1] - b[1]) < 1e-7 && Math.Abs(a[2] - b[2]) > 1e-7) floor = e;
            if (Math.Abs(a[2] - b[2]) < 1e-7 && Math.Abs(Math.Abs(a[2]) - width / 2) < 1e-7)
            { if (a[2] > 0) plus = e; else minus = e; }
        }
        Require(floor != null && plus != null && minus != null && outline != null, "Incomplete section geometry " + label);
        Require(drawing.ActivateView(view.Name), "Could not activate section " + label);
        var position = Pt(math, view, x, 0, 0);
        doc.ClearSelection2(true);
        if(Has(slot,"width")) {
        Require(view.SelectEntity(plus, false) && view.SelectEntity(minus, true), "Cannot select keyway sides.");
        var w = (IDisplayDimension)doc.AddVerticalDimension2(position[0] + nominalDiameter * 0.5 + 0.023, position[1], 0);
        Check(w, slot.id+".width", width);
        }
        if(Has(slot,"diameter_minus_depth")) {
        doc.ClearSelection2(true);
        Require(view.SelectEntity(floor, false) && view.SelectEntity(outline, true), "Cannot select keyway floor and outer circle.");
        var d = (IDisplayDimension)doc.AddHorizontalDimension2(position[0], position[1] - nominalDiameter * 0.5 - 0.016, 0);
        Require(d != null, "Cannot dimension keyway depth.");
        var value = d.GetDimension2(0);
        for (int i = 1; i <= 2 && Math.Abs(value.SystemValue - (nominalDiameter-depth)) > 1e-7; i++)
            value.SetArcEndCondition(i, (int)swArcEndCondition_e.swArcEndConditionMax);
        Check(d, slot.id+".diameter_minus_depth", nominalDiameter - depth);
        d.CenterText=true;
        Require(((IAnnotation)d.GetAnnotation()).SetPosition2(position[0]-depth/2,position[1]-nominalDiameter/2-.016,0),"Depth placement");
        }
        log.WriteLine("Section " + label + " verified widths and d-t depths.");
    }

    static void PrintStyles(IModelDoc2 doc) {
        var ext=doc.Extension;
        const int opt=(int)swUserPreferenceOption_e.swDetailingNoOptionSpecified;
        Require(ext.SetUserPreferenceDouble((int)swUserPreferenceDoubleValue_e.swPageSetupPrinterThinLineWeight,opt,.00025)
             && ext.SetUserPreferenceDouble((int)swUserPreferenceDoubleValue_e.swPageSetupPrinterNormalLineWeight,opt,.00050),"Print widths");
        foreach(var pref in new[]{
            swUserPreferenceIntegerValue_e.swLineFontVisibleEdgesThickness,
            swUserPreferenceIntegerValue_e.swLineFontDimensionsThickness,
            swUserPreferenceIntegerValue_e.swLineFontCrosshatchThickness,
            swUserPreferenceIntegerValue_e.swLineFontCosmeticThreadThickness,
            swUserPreferenceIntegerValue_e.swLineFontSketchCurvesThickness,
            swUserPreferenceIntegerValue_e.swLineFontConstructionCurvesThickness,
            swUserPreferenceIntegerValue_e.swLineFontDetailCircleThickness,
            swUserPreferenceIntegerValue_e.swLineFontDetailBorderThickness,
            swUserPreferenceIntegerValue_e.swLineFontBreakLineThickness}) {
            int weight=(int)(pref==swUserPreferenceIntegerValue_e.swLineFontVisibleEdgesThickness?
                swLineWeights_e.swLW_NORMAL:swLineWeights_e.swLW_THIN);
            Require(ext.SetUserPreferenceInteger((int)pref,opt,weight) &&
                    ext.GetUserPreferenceInteger((int)pref,opt)==weight,"Line style "+pref);
        }
    }

    private static void Save(IModelDoc2 doc, string path, object export, TextWriter log)
    {
        if(!path.EndsWith(".pdf",StringComparison.OrdinalIgnoreCase)) {
            SaveFile(doc,path,export,log);
            return;
        }
        var app=(ISldWorks)AppDomain.CurrentDomain.GetData("DrawingOwnedSolidWorks");
        int key=(int)swUserPreferenceToggle_e.swPDFExportUseCurrentPrintLineWeights;
        bool old=app.GetUserPreferenceToggle(key);
        try {
            app.SetUserPreferenceToggle(key,true);
            Require(app.GetUserPreferenceToggle(key),"PDF print weights");
            SaveFile(doc,path,export,log);
        } finally { app.SetUserPreferenceToggle(key,old); }
    }

    private static void SaveFile(IModelDoc2 doc, string path, object export, TextWriter log)
    {
        Require(!File.Exists(path), "Refusing to overwrite " + path);
        int errors = 0, warnings = 0;
        bool saved = doc.Extension.SaveAs(path, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
            (int)swSaveAsOptions_e.swSaveAsOptions_Silent, export, ref errors, ref warnings);
        log.WriteLine("SaveAs " + Path.GetFileName(path) + ": errors=" + errors + ", warnings=" + warnings);
        Require(saved && errors == 0 && File.Exists(path), "SaveAs failed: " + path);
    }


    static IView Section(IModelDoc2 doc, IDrawingDoc drawing, IMathUtility math, IView main,
        double x, double column, double row, string label, TextWriter log)
    {
            var map = Call(log, "IView.ModelToViewTransform", () => main.ModelToViewTransform);
            var point = Call(log, "IMathUtility.CreatePoint", () => (IMathPoint)math.CreatePoint(new[] { x, 0.0, 0.0 }));
            var projected = Call(log, "IMathPoint.MultiplyTransform", () => (double[])((IMathPoint)point.MultiplyTransform(map)).ArrayData);
            var outline = Call(log, "IView.GetOutline", () => (double[])main.GetOutline());
            var mainName = Call(log, "IView.Name", () => main.Name);
            Require(Call(log, "IDrawingDoc.ActivateView", () => drawing.ActivateView(mainName)), "Cannot activate main view.");
            Call(log, "IModelDoc2.ClearSelection2", () => { doc.ClearSelection2(true); return true; });
            var sketch = Call(log, "IView.GetSketch", () => (ISketch)main.GetSketch());
            var transform = Call(log, "ISketch.ModelToSketchTransform", () => sketch.ModelToSketchTransform);
            var low = Call(log, "Transform lower cut point", () => (double[])((IMathPoint)((IMathPoint)math.CreatePoint(
                new[] { projected[0], outline[1] - 0.004, 0.0 })).MultiplyTransform(transform)).ArrayData);
            var high = Call(log, "Transform upper cut point", () => (double[])((IMathPoint)((IMathPoint)math.CreatePoint(
                new[] { projected[0], outline[3] + 0.004, 0.0 })).MultiplyTransform(transform)).ArrayData);
            var sk = Call(log, "IModelDoc2.SketchManager", () => doc.SketchManager);
            bool previous = Call(log, "ISketchManager.AddToDB.get", () => sk.AddToDB);
            ISketchSegment line;
            try
            {
                Call(log, "ISketchManager.AddToDB.set", () => { sk.AddToDB = true; return true; });
                line = Call(log, "ISketchManager.CreateLine", () => sk.CreateLine(low[0], low[1], 0, high[0], high[1], 0));
            }
            finally { Call(log, "Restore AddToDB", () => { sk.AddToDB = previous; return true; }); }
            Require(line != null && Call(log, "ISketchSegment.Select4", () => line.Select4(false, null)), "Cannot select cut line.");
            int options = (int)(swCreateSectionViewAtOptions_e.swCreateSectionView_NotAligned |
                swCreateSectionViewAtOptions_e.swCreateSectionView_DisplaySurfaceCut |
                swCreateSectionViewAtOptions_e.swCreateSectionView_ScaleWithModel);
            var section = Call(log, "IDrawingDoc.CreateSectionViewAt5", () =>
                drawing.CreateSectionViewAt5(column, row, 0, label, options, null, 0));
            Require(section != null, "Removed section creation returned null.");
            Require(section.GetSection()!=null,"Unassociated cut");

        log.WriteLine("STATION "+label+" x_mm="+x*1000);
        return section;
    }

    // Explicit gaps keep short axes legible even if the template dash pitch exceeds the view.
    static IEnumerable<double[]> Pattern(double diameter)
    {
        double length=diameter+.006;
        int pairs=Math.Max(1,(int)Math.Round(length/.028));
        double pitch=length/(2*pairs+1);
        for(int j=0;j<=2*pairs;j++) {
            double x=j*pitch;
            yield return new[]{(x+(j==0?0:.0018))/length,(x+pitch-(j==2*pairs?0:.0018))/length};
            if(j<2*pairs)yield return new[]{(x+pitch-.0005)/length,(x+pitch+.0005)/length};
        }
    }
    static IAnnotation SectionTitle(IView view)
    {
        for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
            if(a.GetSpecificAnnotation() is INote && a.GetLeaderCount()==0)return a;
        return null;
    }
    static void Axis(IModelDoc2 doc, IDrawingDoc drawing, IMathUtility math, IView v, bool cross, double span)
    {
        doc.ClearSelection2(true);
        Require(drawing.ActivateView(v.Name),"Axis view");
        var b=(double[])v.GetOutline();
        double x=(b[0]+b[2])/2,y=(b[1]+b[3])/2;
        b[0]=x-span/2;b[2]=x+span/2;b[1]=y-span/2;b[3]=y+span/2;
        var sk=doc.SketchManager;
        bool old=sk.AddToDB;
        try {
            sk.AddToDB=true;
            for(int i=0;i<(cross?2:1);i++) {
                var a=ViewSketchPoint(math,v,i==0?new[]{b[0]-.003,y}:new[]{x,b[1]-.003});
                var c=ViewSketchPoint(math,v,i==0?new[]{b[2]+.003,y}:new[]{x,b[3]+.003});
                if(cross) {
                    foreach(var interval in Pattern(span)) {
                        double u=interval[0],w=interval[1];
                        var dash=sk.CreateLine(a[0]+u*(c[0]-a[0]),a[1]+u*(c[1]-a[1]),0,
                            a[0]+w*(c[0]-a[0]),a[1]+w*(c[1]-a[1]),0);
                        Require(dash!=null,"Center stroke");
                        // Do not apply a second dash pattern to an individual stroke.
                        dash.Style=(int)swLineStyles_e.swLineCONTINUOUS;
                        dash.Width=(int)swLineWeights_e.swLW_THIN;
                    }
                    continue;
                }
                var line=sk.CreateLine(a[0],a[1],0,c[0],c[1],0);
                Require(line!=null,"Missing centerline");
                line.Style=(int)swLineStyles_e.swLineCENTER;
                line.Width=(int)swLineWeights_e.swLW_THIN;
            }
        } finally {sk.AddToDB=old;}
    }
    static void Slots(IModelDoc2 doc, IDrawingDoc drawing, IMathUtility math,IView main,Plan plan,TextWriter log)
    {
        var b=(double[])main.GetOutline();
        foreach(var s in plan.slots) {
            drawing.ActivateView(main.Name);
            string feature="ShaftKeyway-"+s.index;
            var first=s.opened?FeaturedRim(main,s.left,s.left,0):SlotFloorArc(main,feature,s.left+s.width/2,s.width/2,log);
            var last=SlotFloorArc(main,feature,s.right-s.width/2,s.width/2,log);
            foreach(var k in s.dims) {
                if(k=="width" || k=="diameter_minus_depth")continue;
                var left=first;var right=last;
                double pos=(s.left+s.right)/2;
                double row=b[3]+.034;
                if(k=="start_from_segment") {
                    right=first;left=FeaturedRim(main,s.lo,s.lo,0);
                    pos=s.lo-.014;row+=.015;
                }
                if(k=="gap_to_end") {
                    left=last;right=FeaturedRim(main,s.hi,s.hi,0);
                    pos=s.hi+.014;row+=.015;
                }
                string key=s.id+"."+k;
                SlotLength(doc,main,left,right,Project(math,main,pos,0)[0],row,plan.expected[key]/1000,key,log);
            }
        }
    }
    private static void SetNotes(IModelDoc2 doc, IDrawingDoc drawing, ISheet sheet, string[] title, TextWriter log)
    {
        IView sheetView = (IView)drawing.GetFirstView();
        Array notes = sheetView.GetNotes() as Array;
        INote material = null;
        INote weight = null;
        INote drawingName = null;
        var drawingNumbers = new List<INote>();
        if (notes != null)
        {
            foreach (INote note in notes)
            {
                string link = note.PropertyLinkedText ?? "";
                if (link.IndexOf("Material", StringComparison.OrdinalIgnoreCase) >= 0 || link.Contains("\u6750\u6599"))
                {
                    Require(material == null, "Multiple material fields in the template.");
                    material = note;
                }
                if (link == "$PRPSHEET:\"\u8d28\u91cf\"") weight = note;
                if (link == "$PRPSHEET:\"\u540d\u79f0\"") drawingName = note;
                if (link == "$PRPSHEET:\"\u4ee3\u53f7\"") drawingNumbers.Add(note);
                if (link.StartsWith("$PRP", StringComparison.Ordinal)) log.WriteLine("Template note: " + note.GetText() + " | " + link);
            }
        }
        Require(material != null, "The GB template has no linked SW-Material title field.");
        drawing.EditTemplate();
        try
        {
            Require(material.SetText(title[2]), "Cannot fill the template material field.");
            Require(weight != null && weight.SetText(" "), "Cannot clear the weight field.");
            Require(drawingName != null && drawingName.SetText(title[0]), "Cannot fill the drawing name.");
            Require(drawingNumbers.Count > 0, "Drawing number field is missing.");
            foreach (INote number in drawingNumbers) Require(number.SetText(title[1]), "Cannot fill the drawing number.");
        }
        finally { drawing.EditSheet(); }
    }
    sealed class Box {
        public string owner;
        public double x,y,r,t;
        public Box(string key,double a,double b,double c,double d) {
            owner=key;x=Math.Min(a,c);y=Math.Min(b,d);r=Math.Max(a,c);t=Math.Max(b,d);
        }
        public bool Hits(Box b) {
            const double gap=.0002;
            return x<=b.r+gap && b.x<=r+gap && y<=b.t+gap && b.y<=t+gap;
        }
    }
    // GB A2 sheet-format cells, measured from the right edge in sheet metres.
    static bool Cell(IView sheet,string expected,double x,double y,double r,double top,TextWriter log)
    {
        foreach(INote n in (Array)sheet.GetNotes()) {
            var a=(IAnnotation)n.GetAnnotation();
            var p=(double[])a.GetPosition();
            if(p[0]<=x || p[0]>=r || p[1]<=y || p[1]>=top)continue;
            var box=(double[])n.GetExtent();
            string actual=n.GetText().Trim();
            log.WriteLine("CELL expected="+expected+" actual="+actual+" extent="+String.Join(",",box));
            if(actual==expected && (box[0]<=x || box[3]>=r || box[1]<=y || box[4]>=top))
                throw new InvalidDataException("Title overflow: "+expected);
            return actual==expected;
        }
        return false;
    }

    static bool CenterPattern(IView v,double diameter,TextWriter log)
    {
        bool clear=true;
        for(var mark=v.GetFirstCenterMark();mark!=null;mark=mark.GetNext()) {
            log.WriteLine("CENTER MARK "+v.Name+" extensions="+mark.ShowLines+" size="+mark.Size);
            clear &= !mark.ShowLines && mark.Size<=.0021;
        }
        var strokes=new List<double[]>();
        foreach(ISketchSegment seg in (Array)((ISketch)v.GetSketch()).GetSketchSegments()) {
            var line=seg as ISketchLine;
            if(line==null)continue;
            if(seg.Style!=(int)swLineStyles_e.swLineCONTINUOUS &&
               seg.Style!=(int)swLineStyles_e.swLineCENTER)continue;
            if(seg.Style==(int)swLineStyles_e.swLineCENTER)
                log.WriteLine("Legacy template-dependent center stroke "+seg.GetLength());
            var a=(ISketchPoint)line.GetStartPoint2();
            var b=(ISketchPoint)line.GetEndPoint2();
            strokes.Add(new[]{a.X,a.Y,b.X,b.Y});
        }
        log.WriteLine("PATTERN "+v.Name+" strokes="+strokes.Count);
        for(int axis=0;axis<2;axis++) {
            var spans=new List<double[]>();
            foreach(var s in strokes) {
                int k=1-axis;
                if(Math.Abs(s[k]-s[k+2])>Epsilon)continue;
                spans.Add(new[]{Math.Min(s[axis],s[axis+2]),Math.Max(s[axis],s[axis+2]),s[k]});
            }
            spans.Sort((a,b)=>a[0].CompareTo(b[0]));
            if(spans.Count<5 || spans.Count%2==0)return false;
            for(int j=0;j<spans.Count;j++) {
                double len=spans[j][1]-spans[j][0];
                if(j%2==0?len<.005:(len<.0005 || len>.002))return false;
                if(j>0) {
                    double gap=spans[j][0]-spans[j-1][1];
                    if(gap<.0008 || gap>.002 || Math.Abs(spans[j][2]-spans[0][2])>Epsilon)return false;
                }
            }
            if(Math.Abs(spans[spans.Count-1][1]-spans[0][0]-diameter-.006)>Epsilon)return false;
        }
        return clear;
    }

    static Dictionary<string,bool> Measure(IModelDoc2 doc,Plan plan,TextWriter log)
    {
        var dr=(IDrawingDoc)doc;
        var sheet=(IView)dr.GetFirstView();
        double right=((double[])dr.IGetCurrentSheet().GetProperties2())[5]-.010;
        bool fields=Cell(sheet,plan.title,right-.050,.028,right,.048,log)
            & Cell(sheet,plan.id,right-.050,.019,right,.028,log)
            & Cell(sheet,plan.material,right-.100,.048,right-.050,.066,log);
        bool pattern=true,close=true,hidden=true;
        var views=new List<Box>();
        var lanes=new List<Box>();
        var dims=new List<Box>();
        int index=0;
        double max=0;
        foreach(var seg in plan.segments)max=Math.Max(max,seg[2]);
        for(var v=(IView)sheet.GetNextView();v!=null;v=(IView)v.GetNextView()) {
            var p=(double[])v.Position;
            if(Detail(v) || index>=2+plan.cuts.Length)continue;
            double d=index<2?max:plan.cuts[index-2].diameter;
            double w=index==0?plan.segments[plan.segments.Length-1][1]:d;
            views.Add(new Box(v.Name,p[0]-w/2,p[1]-d/2,p[0]+w/2,p[1]+d/2));
            if(index<2) {
                log.WriteLine("MODE "+v.Name+" "+v.GetDisplayMode2());
                hidden &= v.GetDisplayMode2()==(int)swDisplayMode_e.swHIDDEN;
            }
            if(index>0)pattern &= CenterPattern(v,d,log);
            if(index>1) {
                var title=SectionTitle(v);
                if(title==null)close=false;
                else {
                    var rect=(double[])((INote)title.GetSpecificAnnotation()).GetExtent();
                    double y=p[1]+d/2,gap=rect[1]-y;
                    log.WriteLine("LABEL "+v.Name+" gap_mm="+gap*1000);
                    close &= gap>=.004 && gap<=.009 && Math.Abs((rect[0]+rect[3])/2-p[0])<.002;
                    lanes.Add(new Box(v.Name,rect[0],y,rect[3],rect[4]));
                }
            }
            for(var dim=v.GetFirstDisplayDimension5();dim!=null;dim=dim.GetNext5()) {
                var a=(IAnnotation)dim.GetAnnotation();
                var data=(IDisplayData)a.GetDisplayData();
                for(int i=0;i<data.GetLineCount();i++) {
                    var l=(double[])data.GetLineAtIndex3(i);
                    dims.Add(new Box(a.GetName(),l[4],l[5],l[7],l[8]));
                }
            }
            index++;
        }
        foreach(var lane in lanes) {
            foreach(var b in views)if(b.owner!=lane.owner && lane.Hits(b))close=false;
            foreach(var b in dims)if(lane.Hits(b)){log.WriteLine("LANE "+lane.owner+" "+b.owner); close=false;}
        }
        Require(index==plan.cuts.Length+2,"View count");
        return new Dictionary<string,bool>{{"TITLE",fields},{"AXIS",pattern},{"LABEL",close},{"HLR",hidden}};
    }

    public static List<string> Failures(Dictionary<string,bool> facts)
    {
        var errors=new List<string>();
        if(!facts["TITLE"])errors.Add("TITLE");
        if(!facts["AXIS"])errors.Add("AXIS");
        if(!facts["LABEL"])errors.Add("LABEL");
        if(!facts["HLR"])errors.Add("HLR");
        return errors;
    }

    static void Gate(IModelDoc2 doc,Plan plan,TextWriter log)
    {
        var facts=Measure(doc,plan,log);
        var errors=Failures(facts);
        log.WriteLine("CHECK "+new JavaScriptSerializer().Serialize(facts));
        Require(errors.Count==0,"Rejected before export: "+String.Join(",",errors));
    }
    public static void TestOriginal(string file,string config,TextWriter log)
    {
        var app=(ISldWorks)AppDomain.CurrentDomain.GetData("DrawingOwnedSolidWorks");
        var plan=new JavaScriptSerializer().Deserialize<Plan>(File.ReadAllText(config));
        int err=0,warn=0;
        var doc=(IModelDoc2)app.OpenDoc6(file,3,3,"",ref err,ref warn);
        Require(doc!=null && err==0,"Cannot read original");
        try { Gate(doc,plan,log); }
        finally {app.CloseDoc(doc.GetTitle());}
    }
    static string Inspect(IModelDoc2 doc,Plan plan,TextWriter log)
    {
        var drawing=(IDrawingDoc)doc;
        var sheet=(IView)drawing.GetFirstView();
        Gate(doc,plan,log);
        bool marked=false;
        foreach(INote n in (Array)sheet.GetNotes())
            if(n.GetText()==plan.id+"    中间稿，不用于制造")marked=true;
        Require(marked,"Draft note missing");
        var texts=new List<Box>();
        var obstacles=new List<Box>();
        int count=0;
        var values=new SortedDictionary<string,double>();
        for(var v=(IView)sheet.GetNextView();v!=null;v=(IView)v.GetNextView()) {
            if(Detail(v) || count>=2+plan.cuts.Length)continue;
            count++;
            Require(Math.Abs(v.ScaleDecimal-1)<Epsilon,"View scale changed");
            var box=(double[])v.GetOutline();
            Require(v.ReferencedDocument!=null,"Missing view reference");
            double cx=(box[0]+box[2])/2,cy=(box[1]+box[3])/2;
            double radius=0;
            foreach(var s in plan.segments)radius=Math.Max(radius,s[2]/2);
            if(count>2)radius=plan.cuts[count-3].diameter/2;
            double half=count==1?plan.segments[plan.segments.Length-1][1]/2:radius;
            obstacles.Add(new Box(v.Name,cx-half,cy-radius,cx+half,cy+radius));
            log.WriteLine("VIEW "+v.Name+" "+String.Join(",",box));
            if(count==1 && plan.cuts.Length>0) {
                var cuts=(double[])v.GetSectionLineInfo2();
                Require(cuts!=null && cuts.Length==1+34*plan.cuts.Length,"Cut count");
                double origin=((double[])v.ModelToViewTransform.ArrayData)[9];
                var actual=new List<double>();
                for(int i=1;i<cuts.Length;i+=34)actual.Add(cuts[i+12]-origin);
                foreach(var cut in plan.cuts) {
                    int index=actual.FindIndex(x=>Math.Abs(x-cut.station)<Epsilon);
                    log.WriteLine("CUT "+cut.label+" station_m="+cut.station+" measured="+String.Join(",",actual));
                    Require(index>=0,"Incorrect cutting station");
                    actual.RemoveAt(index);
                }
            }
            if(count==2)Require(((double[])v.ModelToViewTransform.ArrayData)[2]*(plan.endSide=="right"?1:-1)>.9999,"Wrong end view");
            if(count>2)Require(v.GetSection()!=null && ((IDrSection)v.GetSection()).GetLabel()==plan.cuts[count-3].label,"Missing section");
            int axes=0;
            foreach(ISketchSegment segment in (Array)((ISketch)v.GetSketch()).GetSketchSegments())
                if(segment.Style==(int)swLineStyles_e.swLineCENTER)axes++;
            if(count==1)Require(axes>=1,"Missing axis in "+v.Name);
            log.WriteLine("AXES "+v.Name+" "+(count==1?axes.ToString():"verified X and Y dash-dot strokes"));
            for(var dim=v.GetFirstDisplayDimension5();dim!=null;dim=dim.GetNext5()) {
                var a=(IAnnotation)dim.GetAnnotation();
                string key=a.GetName();
                double value=dim.GetDimension2(0).SystemValue*1000;
                Require(!a.IsDangling() && !dim.GetOverride() && Math.Abs(value-plan.expected[key])<.0001,"Invalid "+key+" "+value);
                values.Add(key,Math.Round(value,6));
                var data=(IDisplayData)a.GetDisplayData();
                int runs=data.GetTextCount();
                Require(runs>0,"No text "+key);
                for(int j=0;j<data.GetLineCount();j++) {
                    var line=(double[])data.GetLineAtIndex3(j);
                    bool witness=Math.Abs(line[4]-line[7])<Epsilon && Math.Abs(Math.Sin(data.GetTextAngleAtIndex(0)))<Epsilon;
                    obstacles.Add(new Box(witness?key+" witness":key,line[4],line[5],line[7],line[8]));
                }
                for(int i=0;i<data.GetTextCount();i++) {
                    var xy=(double[])data.GetTextPositionAtIndex(i);
                    double w=data.GetTextInBoxWidthAtIndex(i),h=data.GetTextHeightAtIndex(i),angle=data.GetTextAngleAtIndex(i);
                    Require(h>0 && w>0,"Missing text extent");
                    string visible=data.GetTextAtIndex(i)??"";
                    Require((dim.GetDimension2(0).Tolerance.Type==(int)swTolType_e.swTolFITWITHTOL && i>0 && !visible.StartsWith(" ")) || !System.Text.RegularExpressions.Regex.IsMatch(visible,@"[.,]\d*0\s*\)?$"),"Trailing zero: "+visible);
                    if(!String.IsNullOrWhiteSpace(visible)) {
                        var text=new Box(key,xy[0],xy[1],xy[0]+w*Math.Cos(angle)-h*Math.Sin(angle),
                            xy[1]+w*Math.Sin(angle)+h*Math.Cos(angle));
                        texts.Add(text);obstacles.Add(text);
                    }
                    log.WriteLine("TEXT {0} {1} {2} {3} {4} {5} {6}",key,xy[0],xy[1],data.GetTextInBoxWidthAtIndex(i),data.GetTextHeightAtIndex(i),data.GetTextAngleAtIndex(i),data.GetTextAtIndex(i));
                }
            }
        }
        Require(count==plan.cuts.Length+2 && values.Count==plan.expected.Count,"Incomplete views/dimensions");
        int contacts=0;
        foreach(var text in texts)foreach(var b in obstacles)
            if(text.owner!=b.owner && text.Hits(b)) {
                contacts++;
                log.WriteLine("CONTACT "+text.owner+" / "+b.owner+" "+b.x+","+b.y+","+b.r+","+b.t);
            }
        log.WriteLine("CLEARANCE views="+count+" dimensions="+values.Count+" text_runs="+texts.Count+" contacts="+contacts);
        Require(texts.Count>=values.Count && contacts==0,"Dimension clearance");
        return new JavaScriptSerializer().Serialize(values);
    }
    public static void Run(string folder,string model,string template,TextWriter log)
    {
        var app=(ISldWorks)AppDomain.CurrentDomain.GetData("DrawingOwnedSolidWorks");
        var plan=new JavaScriptSerializer().Deserialize<Plan>(File.ReadAllText(Path.Combine(folder,"plan.json")));
        int err=0,warn=0;
        var part=app.OpenDoc6(model,1,3,"",ref err,ref warn);
        Require(part!=null && err==0,"Model open "+err);
        var doc=(IModelDoc2)app.NewDocument(template,0,0,0);
        var drawing=(IDrawingDoc)doc;
        var sheet=drawing.IGetCurrentSheet();
        var p=(double[])sheet.GetProperties2();
        sheet.SetProperties2((int)p[0],(int)p[1],1,1,true,p[5],p[6],p[7]!=0);
        var math=(IMathUtility)app.GetMathUtility();
        int toggle=(int)swUserPreferenceToggle_e.swInputDimValOnCreate;
        bool old=app.GetUserPreferenceToggle(toggle);
        try {
            app.SetUserPreferenceToggle(toggle,false);
            PrintStyles(doc);
            Require(doc.Extension.SetUserPreferenceInteger(
                (int)swUserPreferenceIntegerValue_e.swDetailingDimTrailingZero,
                (int)swUserPreferenceOption_e.swDetailingNoOptionSpecified,
                (int)swDetailingDimTrailingZero_e.swDimRemoveTrailingZeroes),"Trailing zero display");
            int opt=(int)swUserPreferenceOption_e.swDetailingNoOptionSpecified;
            var ext=doc.Extension;
            Require(ext.SetUserPreferenceToggle((int)swUserPreferenceToggle_e.swDetailingCenterMarkShowLines,opt,false),
                "Center mark extension preference");
            Require(ext.SetUserPreferenceDouble((int)swUserPreferenceDoubleValue_e.swDetailingCenterMarkSize,opt,.002),
                "Center mark size preference");
            double max=0;
            foreach(var seg in plan.segments)max=Math.Max(max,seg[2]);
            double len=plan.segments[plan.segments.Length-1][1];
            double free=p[5]-.025-.010, gap=(free-len-max)/3;
            Require(gap>.014,"Insufficient sheet width");
            double y=p[6]*.64;
            IView main=null;
            foreach(var name in new[]{"*上视","*Top","*俯视"}) {
                main=drawing.CreateDrawViewFromModelView3(model,name,.025+gap+len/2+(plan.endSide=="right"?gap+max:0),y,0);
                if(main!=null)break;
            }
            Require(main!=null,"Main view creation failed");
            sheet.SetProperties2((int)p[0],(int)p[1],1,1,true,p[5],p[6],p[7]!=0);
            main.ScaleDecimal=1;
            doc.ForceRebuild3(false);
            doc.ViewZoomtofit2();
            AddFeaturedDimensions(app,doc,drawing,main,plan.segments,plan.chain,log);
            Slots(doc,drawing,math,main,plan,log);
            doc.ClearSelection2(true);
            Require(doc.Extension.SelectByID2(main.Name,"DRAWINGVIEW",0,0,0,false,0,null,0),"Main view selection");
            var bounds=(double[])main.GetOutline();
            var end=(IView)drawing.CreateUnfoldedViewAt3(plan.endSide=="right"?bounds[0]-gap-max/2+.008:bounds[2]+gap+max/2-.008,y,0,false);
            Require(end!=null,"Left view");
            var sections=new List<IView>();
            for(int i=0;i<plan.cuts.Length;i++) {
                var s=plan.cuts[i];
                var sec=Section(doc,drawing,math,main,s.station,.025+free*(i+1)/(plan.cuts.Length+1),p[6]*.29,s.label,log);
                sections.Add(sec);
            }
            doc.ForceRebuild3(false);
            foreach(var v in new[]{main,end})
                v.SetDisplayMode3(false,(int)swDisplayMode_e.swHIDDEN,false,false);
            doc.ForceRebuild3(false);
            Axis(doc,drawing,math,main,false,len);
            // Keep the small cross at each hole, suppress the automatic extension
            // lines which otherwise fill the gaps in the plotted dash-dot axes.
            for(var mark=end.GetFirstCenterMark();mark!=null;mark=mark.GetNext()) {
                mark.UseDocDisplaySettings=false;
                mark.ShowLines=false;
                mark.Size=.002;
            }
            Axis(doc,drawing,math,end,true,max);
            for(int i=0;i<sections.Count;i++) {
                var s=plan.cuts[i];var sec=sections[i];
                Axis(doc,drawing,math,sec,true,s.diameter);

                SectionDimensions(doc,drawing,math,sec,s.label,s.station,s.diameter,s.width,s.depth,s,log);
            }
            doc.ClearSelection2(true);
            drawing.ActivateView("");
            SetNotes(doc,drawing,sheet,new[]{plan.title,plan.id,plan.material},log);
            var note=(INote)doc.InsertNote(plan.id+"    中间稿，不用于制造");
            Require(note!=null && ((IAnnotation)note.GetAnnotation()).SetPosition2(.025+free*.38,p[6]-.032,0),"Missing draft note");
            doc.ForceRebuild3(false);
            // SW keeps auto-positioning the label until the new view has been persisted.
            // Reacquire native annotations from a private working drawing.
            string work=Path.Combine(folder,"layout.SLDDRW");
            Save(doc,work,null,log);
            app.CloseDoc(doc.GetTitle());
            doc=(IModelDoc2)app.OpenDoc6(work,3,1,"",ref err,ref warn);
            Require(doc!=null && err==0,"Opening layout failed");
            drawing=(IDrawingDoc)doc;
            sections.Clear();
            for(var v=(IView)((IView)drawing.GetFirstView()).GetNextView();v!=null;v=(IView)v.GetNextView())
                if(v.GetSection()!=null)sections.Add(v);
            Require(sections.Count==plan.cuts.Length,"Lost section view");
            for(int i=0;i<sections.Count;i++) {
                var sec=sections[i];
                var center=(double[])sec.Position;
                var label=SectionTitle(sec);
                Require(label!=null,"Section label");
                ((INote)label.GetSpecificAnnotation()).LockPosition=false;
                Require(label.SetPosition2(center[0],center[1]+plan.cuts[i].diameter/2+.011,0),"Section position");
            }
            doc.ForceRebuild3(false);
            doc.GraphicsRedraw2();
            string path=Path.Combine(folder,"views.SLDDRW");
            string before=Inspect(doc,plan,log);
            Save(doc,path,null,log);
            app.CloseDoc(doc.GetTitle());
            Require(app.GetOpenDocumentByName(path)==null,"Close failed");
            doc=(IModelDoc2)app.OpenDoc6(path,3,1,"",ref err,ref warn);
            Require(doc!=null && err==0,"Reopen failed");
            doc.ForceRebuild3(false);
            string result=Inspect(doc,plan,log);
            Require(before==result,"Reopen mismatch");
            File.WriteAllText(Path.Combine(folder,"readback.json"),result);
            if(!NativeOnly)Save(doc,Path.Combine(folder,"views.pdf"),null,log);
            app.CloseDoc(doc.GetTitle());
            doc=null;
        } finally {
            app.SetUserPreferenceToggle(toggle,old);
            if(doc!=null)app.CloseDoc(doc.GetTitle());
            if(app.GetOpenDocumentByName(model)!=null)app.CloseDoc(part.GetTitle());
        }
    }
}
