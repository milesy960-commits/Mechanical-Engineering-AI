using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class GdtProbe
{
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

    static IDisplayDimension FindDimension(IView v,string name)
    {
        for(var d=v.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
            if(((IAnnotation)d.GetAnnotation()).GetName()==name) return d;
        throw new InvalidOperationException("Cannot find " + name);
    }
    static double[] Position(IDisplayDimension d) { return (double[])((IAnnotation)d.GetAnnotation()).GetPosition(); }
    static void Pick(IModelDoc2 doc,IDisplayDimension d)
    {
        doc.ClearSelection2(true);
        Require(((IAnnotation)d.GetAnnotation()).Select3(false,null),"Cannot select dimension for native annotation.");
    }
    static void Datum(IModelDoc2 doc, IView v, IDisplayDimension d, string label, double x, double y, TextWriter log)
    {
        doc.ClearSelection2(true);
        var refs=(Array)((IAnnotation)d.GetAnnotation()).GetAttachedEntities3();
        Require(refs!=null && refs.Length>0,"No model entity for datum.");
        object edge=refs.GetValue(0);
        var sil=edge as ISilhouetteEdge;
        if(sil!=null)
        {
            var sel=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
            sel.View=(View)v;
            var a=(double[])sil.GetStartPoint().ArrayData;
            var b=(double[])sil.GetEndPoint().ArrayData;
            sel.X=(a[0]+b[0])/2.0; sel.Y=(a[1]+b[1])/2.0; sel.Z=(a[2]+b[2])/2.0;
            Require(sil.Select2(false,sel),"Could not select cylindrical generator for datum.");
        }
        else Require(v.SelectEntity(edge,false),"Could not select cylindrical surface edge for datum.");
        var datum = Call(log,"InsertDatumTag2 "+label,()=>(IDatumTag)doc.InsertDatumTag2());
        Require(datum!=null,"Could not create datum "+label);
        Require(datum.SetText(0,label),"Could not set datum letter "+label);
        // GB/T 1182 datum presentation: square letter compartment and filled
        // triangular anchor.  These are per-tag settings so the result does
        // not depend on the active template's previous detailing style.
        bool square = datum.SetDisplayStyle(false,(int)swDatumDisplayType_e.swDatumDisplayType_Square);
        datum.FilledTriangle = true;
        log.WriteLine("Datum style "+label+" square="+square+" filledTriangle="+datum.FilledTriangle);
        var ann=(IAnnotation)datum.GetAnnotation();
        bool moved=ann.SetPosition2(x,y,0);
        int attached=ann.GetAttachedEntityCount3();
        bool dangling=ann.IsDangling();
        log.WriteLine("Annotation moved="+moved+", attachments="+attached+", dangling="+dangling);
        Require(moved && !dangling && attached>0,
            "Datum is not attached: "+label);
    }
    static string DatumXml(params string[] labels)
    {
        if(labels.Length==0) return "";
        string tags="";
        foreach(string label in labels) tags+="<DatumDetail><DatumLetter>"+label+"</DatumLetter></DatumDetail>";
        if(labels.Length>1) tags="<Datums><SubDatums>"+tags+"</SubDatums></Datums>";
        return "<DatumCompartment>"+tags+"</DatumCompartment>";
    }
    static void Tolerance(IModelDoc2 doc,string symbol,string mm,double x,double y,TextWriter log,params string[] datums)
    {
        var g = Call(log,"InsertGtol "+symbol,()=>(IGtol)doc.InsertGtol());
        Require(g!=null,"Could not create geometric tolerance "+symbol);
        if (g.CanConvertFormat())
        {
            g.SetFrameSymbols2(1,"<IGTOL-"+symbol+">",false,"",false,"","","","");
            g.SetFrameValues2(1,mm,"",datums.Length==0?"":String.Join("-",datums),"","");
            log.WriteLine("ConvertFormat status "+g.ConvertFormat());
        }
        var frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
        if(frame==null)
        {
            Require(g.AddFrame(),"Could not create first tolerance frame.");
            frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
        }
        string xml="<GtolFrame><ToleranceSymbol>IGTOL-"+symbol+"</ToleranceSymbol><ToleranceRangeInfo><PrimaryToleranceValue>"+
            mm+"</PrimaryToleranceValue></ToleranceRangeInfo>"+DatumXml(datums)+"</GtolFrame>";
        Require(frame!=null && Call(log,"SetSymbolXml "+symbol,()=>frame.SetSymbolXml(xml)), "Tolerance frame XML rejected "+symbol);
        var actual=frame.GetSymbolXml();
        Require(actual.Contains("IGTOL-"+symbol) && Math.Abs(LeaderPlan.Value(actual)-double.Parse(mm,System.Globalization.CultureInfo.InvariantCulture))<1e-9,"Tolerance frame readback mismatch "+symbol);
        foreach(var datum in datums)
            Require(actual.Contains("<DatumLetter>"+datum+"</DatumLetter>"),"Datum letter readback mismatch "+datum);
        var ann=(IAnnotation)g.GetAnnotation();
        bool moved=ann.SetPosition2(x,y,0);
        int attached=ann.GetAttachedEntityCount3();
        bool dangling=ann.IsDangling();
        log.WriteLine("Annotation moved="+moved+", attachments="+attached+", dangling="+dangling);
        Require(!dangling && attached>0,
            "Tolerance frame is not attached: "+symbol);
        log.WriteLine(actual);
    }

    public static void Run(string path, TextWriter log, string parameterJson)
    {
        var app = DrawingLayout.Application();
        Require(Call(log, "GetOpenDocumentByName", () => app.GetOpenDocumentByName(path)) == null,
            "The drawing copy is already open.");
        int errors = 0, warnings = 0;
        var doc = Call(log, "ISldWorks.OpenDoc6", () => app.OpenDoc6(path,
            (int)swDocumentTypes_e.swDocDRAWING, (int)swOpenDocOptions_e.swOpenDocOptions_Silent,
            "", ref errors, ref warnings));
        Require(doc != null && errors == 0, "Cannot open the new drawing copy: " + errors);
        try
        {
            string opened = Call(log, "IModelDoc2.GetPathName", () => doc.GetPathName());
            Require(String.Equals(path, opened, StringComparison.OrdinalIgnoreCase), "Unexpected document path.");
            var drawing = (IDrawingDoc)doc;
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            Require(drawing.ActivateView(main.Name),"Cannot activate main view for tolerances.");
            var first=FindDimension(main,"D1");
            var bearingLeft=FindDimension(main,"D3");
            var gear=FindDimension(main,"D4");
            var bearingRight=FindDimension(main,"D7");
            bool gb = app.SetUserPreferenceIntegerValue(
                (int)swUserPreferenceIntegerValue_e.swDetailingDimensionStandard,
                (int)swDetailingStandard_e.swDetailingStandardGB);
            bool squareDatum = app.SetUserPreferenceIntegerValue(
                (int)swUserPreferenceIntegerValue_e.swDetailingDatumDisplayType,
                (int)swDatumDisplayType_e.swDatumDisplayType_Square);
            log.WriteLine("Document detailing standard GB="+gb+" datum display square="+squareDatum);
            // Keep the model silhouette attachment. PrintLayoutFix will check
            // the actual triangle side after the final diameter layout.
            double[] p;
            foreach(var datum in DrawingParameterConfig.DatumDimensions(parameterJson))
            {
                var d=FindDimension(main,datum.Value);
                var dim=(IAnnotation)d.GetAnnotation();
                var data=(IDisplayData)dim.GetDisplayData();
                var edge=((Array)dim.GetAttachedEntities3()).GetValue(0) as ISilhouetteEdge;
                Require(data.GetArrowHeadCount()==2 && edge!=null,"Missing datum silhouette on "+datum.Value);
                var point=(double[])((IMathPoint)edge.GetStartPoint().MultiplyTransform(main.ModelToViewTransform)).ArrayData;
                var one=(double[])data.GetArrowHeadAtIndex2(0);
                var two=(double[])data.GetArrowHeadAtIndex2(1);
                double side=point[1]>(one[1]+two[1])/2 ? 1 : -1;
                Datum(doc,main,d,datum.Key,one[0],point[1]+side*0.009,log);
            }
            var radial1=DrawingParameterConfig.FindTolerance(parameterJson,"shaft_segment_1_axis","circular_runout");
            var radial4=DrawingParameterConfig.FindTolerance(parameterJson,"shaft_segment_4_axis","circular_runout");
            foreach(var pair in new[] { new object[]{first,radial1}, new object[]{gear,radial4} })
            {
                var d=(IDisplayDimension)pair[0]; var spec=(DrawingParameterConfig.GeometricTolerance)pair[1];
                Pick(doc,d); p=Position(d);
                Tolerance(doc,"SRUN",spec.value.ToString("0.000",System.Globalization.CultureInfo.InvariantCulture),p[0]+0.018,p[1]-0.007,log,spec.datum.Split('-'));
            }
            var leftCyl=DrawingParameterConfig.FindTolerance(parameterJson,"bearing_seat_left_axis","cylindricity");
            var rightCyl=DrawingParameterConfig.FindTolerance(parameterJson,"bearing_seat_right_axis","cylindricity");
            foreach(var d in new[] {bearingLeft,bearingRight})
            {
                Pick(doc,d); p=Position(d);
                var spec = d == bearingLeft ? leftCyl : rightCyl;
                Tolerance(doc,"CYL",spec.value.ToString("0.000",System.Globalization.CultureInfo.InvariantCulture),p[0]+0.018,p[1]-0.007,log);
            }
            for(var v=main;v!=null;v=(IView)v.GetNextView())
            {
                if(!v.Name.EndsWith("A-A") && !v.Name.EndsWith("B-B")) continue;
                bool left=v.Name.EndsWith("A-A");
                Require(drawing.ActivateView(v.Name),"Cannot activate section for symmetry frame.");
                var d=FindDimension(v,left?"KeyWidthA":"KeyWidthB");
                Pick(doc,d); p=Position(d);
                var spec=DrawingParameterConfig.FindTolerance(parameterJson,left?"keyway_1":"keyway_4","symmetry");
                // Keep the frame vertically below the slot-width dimension,
                // with the same x coordinate as that dimension's line.
                Tolerance(doc,"SYMMETRY",spec.value.ToString("0.000",System.Globalization.CultureInfo.InvariantCulture),p[0],p[1]-0.018,log,spec.datum);
            }
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Could not save native GD&T.");
            DrawingLayout.Compare(drawing, log, baseline);
        }
        finally
        {
            string title = Call(log, "IModelDoc2.GetTitle", () => doc.GetTitle());
            var docs = (Array)Call(log, "ISldWorks.GetDocuments", () => app.GetDocuments());
            int matches = 0;
            bool owned = false;
            foreach (IModelDoc2 item in docs)
            {
                if (!String.Equals(title, item.GetTitle(), StringComparison.OrdinalIgnoreCase)) continue;
                matches++;
                owned |= Object.ReferenceEquals(doc, item);
            }
            Require(matches == 1 && owned, "Refusing to close an ambiguously titled document.");
            Call(log, "ISldWorks.CloseDoc", () => { app.CloseDoc(title); return true; });
        }
    }
}
