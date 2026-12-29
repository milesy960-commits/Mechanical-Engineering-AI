using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed class DrawingDimensionReading
{
    public string id { get; set; }
    public double millimeters { get; set; }
    public bool dangling { get; set; }
    public bool numeric_override { get; set; }
    public bool shows_value { get; set; }
    public string prefix { get; set; }
    public string suffix { get; set; }
    public string above { get; set; }
    public string below { get; set; }
    public int attached_entities { get; set; }
    public double[] position_m { get; set; }
}

public sealed class SteppedShaftDrawingReading
{
    public string revision { get; set; }
    public string template { get; set; }
    public string sheet_format { get; set; }
    public bool first_angle { get; set; }
    public double view_scale { get; set; }
    public double sheet_scale { get; set; }
    public string material { get; set; }
    public string drawing_name { get; set; }
    public string drawing_number { get; set; }
    public string notice { get; set; }
    public double[] sheet_size_m { get; set; }
    public double[] view_bounds_m { get; set; }
    public string referenced_model { get; set; }
    public List<DrawingDimensionReading> dimensions { get; set; }
}

public static class SteppedShaftDrawing
{
    private const string ProgId = "SldWorks.Application.31";
    private const string DiameterSymbol = "<MOD-DIAM>";
    private const double Epsilon = 1e-7;

    private sealed class OutlinePair
    {
        public double Left;
        public double Right;
        public double Radius;
        public ISilhouetteEdge Upper;
        public ISilhouetteEdge Lower;
        public IEdge UpperSeam;
        public IEdge LowerSeam;
    }

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }

    private static ISldWorks Connect()
    {
        if (!String.IsNullOrEmpty(System.Environment.GetEnvironmentVariable("DRAWING_SW_IDENTITY")))
            return DrawingLayout.Application();
        try { return (ISldWorks)Marshal.GetActiveObject(ProgId); }
        catch (COMException ex)
        {
            if (ex.ErrorCode == unchecked((int)0x800401E3))
                return (ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID(ProgId, true));
            throw;
        }
    }

    public static ISldWorks ConnectForPipeline()
    {
        return Connect();
    }

    public static void SetVisibleForPipeline(bool visible)
    {
        if (visible) Connect().Visible = true;
    }

    private static bool SamePath(string one, string two)
    {
        return !String.IsNullOrWhiteSpace(one) && !String.IsNullOrWhiteSpace(two) &&
            String.Equals(Path.GetFullPath(one), Path.GetFullPath(two), StringComparison.OrdinalIgnoreCase);
    }

    private static void CloseOwned(ISldWorks app, IModelDoc2 document)
    {
        string title = document.GetTitle();
        int matches = 0;
        bool owned = false;
        foreach (IModelDoc2 open in (Array)app.GetDocuments())
        {
            if (!String.Equals(open.GetTitle(), title, StringComparison.OrdinalIgnoreCase)) continue;
            matches++;
            owned |= Object.ReferenceEquals(open, document) || SamePath(open.GetPathName(), document.GetPathName());
        }
        Require(matches == 1 && owned, "Refusing to close an unrelated document: " + title);
        try { app.CloseDoc(title); }
        catch (COMException ex)
        {
            if (ex.ErrorCode != unchecked((int)0x80010105)) throw;
            System.Threading.Thread.Sleep(1000);
            app.CloseDoc(title);
        }
    }

    private static IView ModelView(IDrawingDoc drawing)
    {
        IView sheetView = (IView)drawing.GetFirstView();
        return sheetView == null ? null : (IView)sheetView.GetNextView();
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

    private static List<OutlinePair> FindOutlines(IView view, TextWriter log)
    {
        var pairs = new List<OutlinePair>();
        foreach (ISilhouetteEdge edge in Visible(view, swViewEntityType_e.swViewEntityType_SilhouetteEdge))
        {
            IFace2 face = edge.GetFace();
            Require(face != null, "The silhouette has no source face.");
            ISurface surface = (ISurface)face.GetSurface();
            if (!surface.IsCylinder()) continue;
            var start = (double[])edge.GetStartPoint().ArrayData;
            var end = (double[])edge.GetEndPoint().ArrayData;
            log.WriteLine("Silhouette: " + String.Join(",", start) + " to " + String.Join(",", end));
            double left = Math.Min(start[0], end[0]), right = Math.Max(start[0], end[0]);
            Require(right - left > Epsilon && Math.Abs(start[1] - end[1]) < Epsilon,
                "A shaft silhouette did not project along X.");
            OutlinePair pair = pairs.Find(candidate => Math.Abs(candidate.Left - left) < Epsilon &&
                Math.Abs(candidate.Right - right) < Epsilon);
            if (pair == null)
            {
                pair = new OutlinePair { Left = left, Right = right };
                pairs.Add(pair);
            }
            double[] cylinder = (double[])surface.CylinderParams;
            Require(Math.Abs(Math.Abs(start[1]) - cylinder[6]) < Epsilon,
                "Silhouette points are not in the expected model coordinates.");
            pair.Radius = cylinder[6];
            if (start[1] > 0)
            {
                Require(pair.Upper == null, "Duplicate upper silhouette.");
                pair.Upper = edge;
            }
            else
            {
                Require(pair.Lower == null, "Duplicate lower silhouette.");
                pair.Lower = edge;
            }
        }
        pairs.Sort((a, b) => a.Left.CompareTo(b.Left));
        Require(pairs.Count > 1, "Could not identify the axial steps.");
        foreach (IEdge edge in Visible(view, swViewEntityType_e.swViewEntityType_Edge))
        {
            ICurve curve = edge.GetCurve() as ICurve;
            if (curve == null || !curve.IsLine()) continue;
            IVertex first = edge.GetStartVertex() as IVertex;
            IVertex last = edge.GetEndVertex() as IVertex;
            if (first == null || last == null) continue;
            double[] a = (double[])first.GetPoint(), b = (double[])last.GetPoint();
            if (Math.Abs(a[1] - b[1]) >= Epsilon || Math.Abs(a[2]) >= Epsilon || Math.Abs(b[2]) >= Epsilon) continue;
            OutlinePair pair = pairs.Find(p =>
                Math.Abs(p.Left - Math.Min(a[0], b[0])) < Epsilon &&
                Math.Abs(p.Right - Math.Max(a[0], b[0])) < Epsilon &&
                Math.Abs(p.Radius - Math.Abs(a[1])) < Epsilon);
            if (pair == null) continue;
            if (a[1] > 0) pair.UpperSeam = edge;
            else pair.LowerSeam = edge;
        }
        return pairs;
    }

    private static void SelectSilhouette(IModelDoc2 doc, IView view, ISilhouetteEdge edge, bool append)
    {
        SelectData selection = ((ISelectionMgr)doc.SelectionManager).CreateSelectData();
        selection.View = (View)view;
        var a = (double[])edge.GetStartPoint().ArrayData;
        var b = (double[])edge.GetEndPoint().ArrayData;
        selection.X = (a[0] + b[0]) / 2.0;
        selection.Y = (a[1] + b[1]) / 2.0;
        selection.Z = (a[2] + b[2]) / 2.0;
        Require(edge.Select2(append, selection), "Cannot select a drawing silhouette.");
    }

    private static bool HasOutline(OutlinePair pair, bool upper)
    {
        return upper ? pair.Upper != null || pair.UpperSeam != null : pair.Lower != null || pair.LowerSeam != null;
    }

    private static void SelectOutline(IModelDoc2 doc, IView view, OutlinePair pair, bool upper, bool append)
    {
        ISilhouetteEdge silhouette = upper ? pair.Upper : pair.Lower;
        if (silhouette != null) SelectSilhouette(doc, view, silhouette, append);
        else Require(view.SelectEntity(upper ? pair.UpperSeam : pair.LowerSeam, append), "Cannot select shaft seam.");
    }

    private static IEdge FindRim(IView view, double x, double radius)
    {
        IEdge best = null;
        double bestRadius = 0;
        foreach (IEdge edge in Visible(view, swViewEntityType_e.swViewEntityType_Edge))
        {
            ICurve curve = edge.GetCurve() as ICurve;
            if (curve == null || !curve.IsCircle()) continue;
            double[] circle = (double[])curve.CircleParams;
            if (Math.Abs(circle[0] - x) < Epsilon && circle[6] > bestRadius &&
                (radius == 0 || Math.Abs(circle[6] - radius) < Epsilon))
            {
                best = edge;
                bestRadius = circle[6];
            }
        }
        return best;
    }

    private static IDisplayDimension DimensionRim(IModelDoc2 doc, IView view, IEdge rim, double radius,
        double x, double y, TextWriter log)
    {
        // A projected circle can be dimensioned either by its projected height or as a model circle.
        // Accept a candidate only when the resulting native dimension reads the measured diameter.
        var methods = new Func<double, double, double, object>[] {
            doc.AddVerticalDimension2, doc.AddDimension2, doc.AddDiameterDimension2
        };
        foreach (var method in methods)
        {
            doc.ClearSelection2(true);
            Require(view.SelectEntity(rim, false), "Cannot select the model circle.");
            IDisplayDimension candidate = method(x, y, 0) as IDisplayDimension;
            if (candidate == null) continue;
            double before = candidate.GetDimension2(0).SystemValue;
            candidate.SetText((int)swDimensionTextParts_e.swDimensionTextPrefix, DiameterSymbol);
            double after = candidate.GetDimension2(0).SystemValue;
            log.WriteLine("Rim dimension candidate before=" + before * 1000 + ", after=" + after * 1000 +
                ", actual diameter=" + radius * 2000);
            if (Math.Abs(after - 2 * radius) < Epsilon) return candidate;
            doc.ClearSelection2(true);
            Require(((IAnnotation)candidate.GetAnnotation()).Select3(false, null) &&
                doc.Extension.DeleteSelection2(0), "Cannot remove the rejected trial annotation.");
        }
        throw new InvalidOperationException("No associative dimension reports the projected rim diameter.");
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

    private static void AddDimensions(ISldWorks app, IModelDoc2 doc, IDrawingDoc drawing, IView view, TextWriter log)
    {
        Require(drawing.ActivateView(view.Name), "Cannot activate the drawing view.");
        doc.ForceRebuild3(false);
        doc.GraphicsRedraw2();
        var pairs = FindOutlines(view, log);
        double[] bounds = (double[])view.GetOutline();
        IMathUtility math = (IMathUtility)app.GetMathUtility();
        Require(drawing.ActivateView(view.Name), "Cannot activate the drawing view.");
        for (int i = 0; i < pairs.Count; i++)
        {
            OutlinePair pair = pairs[i];
            doc.ClearSelection2(true);
            double[] midpoint = Project(math, view, (pair.Left + pair.Right) / 2, 0);
            IDisplayDimension diameter;
            if (HasOutline(pair, true) && HasOutline(pair, false))
            {
                SelectOutline(doc, view, pair, true, false);
                SelectOutline(doc, view, pair, false, true);
                diameter = doc.AddVerticalDimension2(midpoint[0], midpoint[1] + 0.007, 0) as IDisplayDimension;
            }
            else
            {
                IEdge rim = FindRim(view, pair.Left, pair.Radius) ?? FindRim(view, pair.Right, pair.Radius);
                Require(rim != null && view.SelectEntity(rim, false), "Cannot select rim for diameter " + (i + 1));
                diameter = DimensionRim(doc, view, rim, pair.Radius, midpoint[0], midpoint[1] + 0.007, log);
                diameter.WitnessVisibility = (int)swWitnessLineVisibility_e.swWitnessLineNone;
            }
            Name(diameter, "D" + (i + 1), true, log);
            if (i == pairs.Count - 1) continue;
            doc.ClearSelection2(true);
            SelectOutline(doc, view, pair, HasOutline(pair, true), false);
            Name((IDisplayDimension)doc.AddHorizontalDimension2(midpoint[0], bounds[3] + 0.017, 0),
                "L" + (i + 1), false, log);
        }

        doc.ClearSelection2(true);
        var totalEnds = new IEdge[2];
        var totalRadii = new double[2];
        foreach (IEdge edge in Visible(view, swViewEntityType_e.swViewEntityType_Edge))
        {
            ICurve curve = edge.GetCurve() as ICurve;
            if (curve == null || !curve.IsCircle()) continue;
            double[] circle = (double[])curve.CircleParams;
            int endIndex = Math.Abs(circle[0] - pairs[0].Left) < Epsilon ? 0 :
                Math.Abs(circle[0] - pairs[pairs.Count - 1].Right) < Epsilon ? 1 : -1;
            if (endIndex >= 0 && circle[6] > totalRadii[endIndex])
            {
                totalEnds[endIndex] = edge;
                totalRadii[endIndex] = circle[6];
            }
        }
        Require(totalEnds[0] != null && totalEnds[1] != null, "Cannot locate both actual end rim edges.");
        Require(view.SelectEntity(totalEnds[0], false) && view.SelectEntity(totalEnds[1], true), "Cannot select both end rims.");
        Name((IDisplayDimension)doc.AddHorizontalDimension2((bounds[0] + bounds[2]) / 2, bounds[3] + 0.030, 0),
            "Total", false, log);
        doc.ClearSelection2(true);
        drawing.ActivateView("");
        double[] left = Project(math, view, pairs[0].Left, 0);
        double[] right = Project(math, view, pairs[pairs.Count - 1].Right, 0);
        double[] sheet = (double[])drawing.IGetCurrentSheet().GetProperties2();
        double sheetScale = sheet[2] / sheet[3];
        ISketchManager sketch = doc.SketchManager;
        bool previous = sketch.AddToDB;
        try
        {
            sketch.AddToDB = true;
            ISketchSegment axis = sketch.CreateLine((left[0] - 0.004) / sheetScale, left[1] / sheetScale, 0,
                (right[0] + 0.004) / sheetScale, right[1] / sheetScale, 0);
            Require(axis != null, "Cannot draw the full shaft axis.");
            axis.Width = (int)swLineWeights_e.swLW_THIN;
            axis.Style = (int)swLineStyles_e.swLineCENTER;
            Require(axis.Style == (int)swLineStyles_e.swLineCENTER, "Cannot set the centerline style.");
        }
        finally { sketch.AddToDB = previous; }
        doc.ClearSelection2(true);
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
        Trace(log, "BEFORE Visible silhouette cache");
        var cachedSilhouettes = Visible(view, swViewEntityType_e.swViewEntityType_SilhouetteEdge);
        Trace(log, "AFTER Visible silhouette cache");
        Trace(log, "BEFORE Visible edge cache");
        var cachedEdges = Visible(view, swViewEntityType_e.swViewEntityType_Edge);
        Trace(log, "AFTER Visible edge cache");
        for (int i = 0; i < segments.Length; i++)
        {
            double a = segments[i][0], b = segments[i][1], r = segments[i][2] / 2;
            var middle = Project(math, view, (a + b) / 2, 0);
            log.WriteLine("Associating D" + (i + 1));
            var pair = new OutlinePair();
            foreach (ISilhouetteEdge edge in cachedSilhouettes)
            {
                var surface = (ISurface)edge.GetFace().GetSurface();
                if (!surface.IsCylinder()) continue;
                var c = (double[])surface.CylinderParams;
                if (Math.Abs(c[6] - r) > Epsilon || Math.Abs(Math.Abs(c[3]) - 1) > Epsilon ||
                    Math.Abs(c[1]) > Epsilon || Math.Abs(c[2]) > Epsilon) continue;
                var start = (double[])edge.GetStartPoint().ArrayData;
                var end = (double[])edge.GetEndPoint().ArrayData;
                if (Math.Abs(Math.Abs(start[2]) - r) > Epsilon ||
                    Math.Min(start[0], end[0]) < a - Epsilon || Math.Max(start[0], end[0]) > b + Epsilon) continue;
                if (start[2] > 0) pair.Upper = edge;
                else pair.Lower = edge;
            }
            foreach (IEdge edge in cachedEdges)
            {
                var curve = (ICurve)edge.GetCurve();
                if (!curve.IsLine()) continue;
                var sv = (IVertex)edge.GetStartVertex();
                var ev = (IVertex)edge.GetEndVertex();
                if (sv == null || ev == null) continue;
                var start = (double[])sv.GetPoint();
                var end = (double[])ev.GetPoint();
                if (Math.Abs(start[1]) > Epsilon || Math.Abs(end[1]) > Epsilon ||
                    Math.Abs(Math.Abs(start[2]) - r) > Epsilon || Math.Abs(start[2] - end[2]) > Epsilon ||
                    Math.Abs(start[0] - end[0]) < Epsilon ||
                    Math.Min(start[0], end[0]) < a - Epsilon || Math.Max(start[0], end[0]) > b + Epsilon) continue;
                if (start[2] > 0) pair.UpperSeam = edge;
                else pair.LowerSeam = edge;
            }
            IDisplayDimension diameter;
            if (HasOutline(pair, true) && HasOutline(pair, false))
            {
                doc.ClearSelection2(true);
                Trace(log, "BEFORE SelectOutline upper D" + (i + 1));
                SelectOutline(doc, view, pair, true, false);
                Trace(log, "AFTER SelectOutline upper D" + (i + 1));
                Trace(log, "BEFORE SelectOutline lower D" + (i + 1));
                SelectOutline(doc, view, pair, false, true);
                Trace(log, "AFTER SelectOutline lower D" + (i + 1));
                Trace(log, "BEFORE AddVerticalDimension2 D" + (i + 1));
                diameter = (IDisplayDimension)doc.AddVerticalDimension2(middle[0], middle[1] + 0.022, 0);
                Trace(log, "AFTER AddVerticalDimension2 D" + (i + 1));
            }
            else
            {
                log.WriteLine("Missing paired axial outlines for D" + (i + 1));
                doc.ClearSelection2(true);
                for (int side = 0; side < 2; side++)
                {
                    bool selected = false;
                    foreach (double fraction in new[] { 0.5, 0.25, 0.75, 0.1, 0.9 })
                    {
                        var modelX = a + fraction * (b - a);
                        var projected = Project(math, view, modelX, 0);
                        var yy = projected[1] + (side == 0 ? 1 : -1) * r * view.ScaleDecimal;
                        foreach (string selectionType in new[] { "SILHOUETTE", "EDGE" })
                        {
                            selected = doc.Extension.SelectByID2("", selectionType, projected[0], yy, 0, side != 0, 0, null, 0);
                            if (selected) { log.WriteLine("Generator " + side + " " + selectionType + " at x=" + modelX); break; }
                        }
                        if (selected) break;
                    }
                    Require(selected, "Missing longitudinal generator " + side + " for D" + (i + 1));
                }
                Trace(log, "BEFORE AddVerticalDimension2 fallback D" + (i + 1));
                diameter = (IDisplayDimension)doc.AddVerticalDimension2(middle[0], middle[1] + 0.022, 0);
                Trace(log, "AFTER AddVerticalDimension2 fallback D" + (i + 1));
            }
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
            var dim = (IDisplayDimension)doc.AddHorizontalDimension2(middle[0], bounds[3] + chain[i][2], 0);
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
    }

    private static void AddCenterLine(ISketchManager sk, double x1, double x2, double y, double factor)
    {
        var line = sk.CreateLine(x1 / factor, y / factor, 0, x2 / factor, y / factor, 0);
        Require(line != null, "Cannot create drawing centerline.");
        line.Width = (int)swLineWeights_e.swLW_THIN;
        line.Style = (int)swLineStyles_e.swLineCENTER;
        Require(line.Style == (int)swLineStyles_e.swLineCENTER, "Cannot set dot-dash centerline.");
    }

    public static void ReviseFeaturedMain(string drawingPath, string target, double[][] slots,
        double totalLength, double gearShoulder, TextWriter log)
    {
        Trace(log, "before Connect");
        var app = Connect();
        Trace(log, "after Connect");
        int errors = 0, warnings = 0;
        Require(app.GetOpenDocumentByName(drawingPath) == null, "Drawing copy already open.");
        Trace(log, "before OpenDoc6");
        var doc = app.OpenDoc6(drawingPath, (int)swDocumentTypes_e.swDocDRAWING,
            (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref errors, ref warnings);
        Trace(log, "after OpenDoc6");
        Require(doc != null && SamePath(doc.GetPathName(), drawingPath), "Unable to open owned drawing copy.");
        int inputToggle = (int)swUserPreferenceToggle_e.swInputDimValOnCreate;
        bool oldToggle = app.GetUserPreferenceToggle(inputToggle);
        try
        {
            Require(errors == 0, "OpenDoc6 error " + errors);
            app.SetUserPreferenceToggle(inputToggle, false);
            var drawing = (IDrawingDoc)doc;
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var view = ModelView(drawing);
            var math = (IMathUtility)app.GetMathUtility();
            Trace(log, "before ActivateView and rebuild");
            Require(drawing.ActivateView(view.Name), "Cannot activate the main view.");
            Require(doc.ForceRebuild3(false), "Cannot rebuild main view.");
            Trace(log, "after ActivateView and rebuild");
            var expected = new Dictionary<string,double>();
            for (IDisplayDimension dim = view.GetFirstDisplayDimension5(); dim != null; dim = dim.GetNext5())
                expected.Add(((IAnnotation)dim.GetAnnotation()).GetName(), dim.GetDimension2(0).SystemValue);
            Require(expected.Count == 15, "Unexpected number of original main-view dimensions.");
            expected.Add("K1", slots[0][1]);
            expected.Add("K2", slots[1][1] - slots[1][0]);
            expected.Add("K3", gearShoulder - slots[1][1]);
            var bounds = (double[])view.GetOutline();
            var axis = Project(math, view, 0, 0);
            var axisEnd = Project(math, view, totalLength, 0);
            Trace(log, "before finding slot edges");
            var a0 = FeaturedRim(view, 0, 0, 0);
            var a1 = SlotFloorArc(view, "ShaftKeyway-1", slots[0][1] - slots[0][2] / 2, slots[0][2] / 2, log);
            var b0 = SlotFloorArc(view, "ShaftKeyway-2", slots[1][0] + slots[1][2] / 2, slots[1][2] / 2, log);
            var b1 = SlotFloorArc(view, "ShaftKeyway-2", slots[1][1] - slots[1][2] / 2, slots[1][2] / 2, log);
            var shoulder = FeaturedRim(view, gearShoulder, gearShoulder, 0);
            Trace(log, "after finding slot edges");
            double bottom = bounds[1] - 0.017;
            SlotLength(doc, view, a0, a1, Project(math, view, slots[0][1] / 2, 0)[0],
                bottom, slots[0][1], "K1", log);
            SlotLength(doc, view, b0, b1, Project(math, view, (slots[1][0] + slots[1][1]) / 2, 0)[0],
                bottom, slots[1][1] - slots[1][0], "K2", log);
            SlotLength(doc, view, b1, shoulder, Project(math, view, gearShoulder + 0.018, 0)[0],
                bottom - 0.008, gearShoulder - slots[1][1], "K3", log);
            Trace(log, "after creating slot dimensions");

            for (IDisplayDimension dim = view.GetFirstDisplayDimension5(); dim != null; dim = dim.GetNext5())
            {
                var ann = (IAnnotation)dim.GetAnnotation();
                if (ann.GetName() != "D4") continue;
                var pos = (double[])ann.GetPosition();
                Require(ann.SetPosition2(pos[0], axis[1] + 0.022, 0), "Cannot move diameter 70 text.");
            }

            Trace(log, "before CreateBreakOutSection");
            doc.ClearSelection2(true);
            Require(drawing.ActivateView(view.Name), "Cannot activate main view for broken-out section.");
            var point = Project(math, view, 0.009, 0);
            var local = ViewSketchPoint(math, view, point);
            var sk = doc.SketchManager;
            bool old = sk.AddToDB;
            ISketchSegment circle;
            try { sk.AddToDB = true; circle = sk.CreateCircleByRadius(local[0], local[1], 0, 0.017); }
            finally { sk.AddToDB = old; }
            Require(circle != null && circle.Select4(false, null), "Broken-out profile selection failed.");
            Require(drawing.CreateBreakOutSection(0.042), "CreateBreakOutSection returned false.");
            Trace(log, "after CreateBreakOutSection");

            doc.ClearSelection2(true);
            Require(view.SetDisplayMode3(false, (int)swDisplayMode_e.swHIDDEN, false, false), "Cannot suppress hidden lines.");
            drawing.ActivateView("");
            var sheet = (double[])drawing.IGetCurrentSheet().GetProperties2();
            double scale = sheet[2] / sheet[3];
            old = sk.AddToDB;
            try
            {
                sk.AddToDB = true;
                double cursor = axis[0] - 0.004;
                foreach (var slot in slots)
                {
                    double left = Project(math, view, slot[0], 0)[0] - 0.002;
                    double right = Project(math, view, slot[1], 0)[0] + 0.002;
                    if (left > cursor) AddCenterLine(sk, cursor, left, axis[1], scale);
                    AddCenterLine(sk, left, right, axis[1], scale);
                    cursor = right;
                }
                AddCenterLine(sk, cursor, axisEnd[0] + 0.004, axis[1], scale);
            }
            finally { sk.AddToDB = old; }
            Trace(log, "before rebuild and export");
            Require(doc.ForceRebuild3(false), "Rebuild after revisions failed.");
            Require(doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref errors, ref warnings) && errors == 0,
                "Could not save the main-view revision.");
            Trace(log, "before main-view close and reopen");
            CloseOwned(app, doc);
            doc = null;
            var reopened = app.OpenDoc6(drawingPath, (int)swDocumentTypes_e.swDocDRAWING,
                (int)(swOpenDocOptions_e.swOpenDocOptions_Silent | swOpenDocOptions_e.swOpenDocOptions_ReadOnly),
                "", ref errors, ref warnings);
            Require(reopened != null && SamePath(reopened.GetPathName(), drawingPath), "Could not reopen the owned copy.");
            doc = reopened;
            Require(errors == 0, "Reopen error " + errors);
            Trace(log, "after main-view reopen");
            var main = ModelView((IDrawingDoc)doc);
            var seen = new HashSet<string>();
            for (IDisplayDimension dim = main.GetFirstDisplayDimension5(); dim != null; dim = dim.GetNext5())
            {
                var ann = (IAnnotation)dim.GetAnnotation();
                string name = ann.GetName();
                double goal;
                double actual = dim.GetDimension2(0).SystemValue;
                int attachments = ann.GetAttachedEntityCount3();
                Require(seen.Add(name) && expected.TryGetValue(name, out goal) && Math.Abs(actual - goal) < Epsilon &&
                    !ann.IsDangling() && attachments == 2 && !dim.GetOverride() && dim.ShowDimensionValue,
                    "Invalid reopened dimension " + name + ": " + actual);
                log.WriteLine("Readback " + name + " = " + actual * 1000 + " mm; attachments=" + attachments);
            }
            Require(seen.Count == expected.Count, "Reopened main-view dimension count differs.");
            var pdf = (IExportPdfData)app.GetExportFileData((int)swExportDataFileType_e.swExportPdfData);
            pdf.ViewPdfAfterSaving = false;
            DrawingLayout.Compare((IDrawingDoc)doc, log, baseline);
            Save(doc, target, pdf, log);
            Trace(log, "after rebuild and export");
        }
        finally
        {
            app.SetUserPreferenceToggle(inputToggle, oldToggle);
            Trace(log, "before CloseOwned");
            if (doc != null) CloseOwned(app, doc);
            Trace(log, "after CloseOwned");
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
        drawing.ActivateView("");
        INote notice = (INote)doc.InsertNote(title[3]);
        Require(notice != null, "Cannot add the process-validation notice.");
        double[] props = (double[])sheet.GetProperties2();
        Require(((IAnnotation)notice.GetAnnotation()).SetPosition2(0.250, props[6] - 0.030, 0),
            "Cannot position the process-validation notice.");
    }

    private static SteppedShaftDrawingReading ReadDrawing(IModelDoc2 doc, string template, string model, string revision, string[] title)
    {
        IDrawingDoc drawing = (IDrawingDoc)doc;
        ISheet sheet = drawing.IGetCurrentSheet();
        double[] props = (double[])sheet.GetProperties2();
        IView view = ModelView(drawing);
        string reference = view.ReferencedDocument == null ? view.GetReferencedModelName() : view.ReferencedDocument.GetPathName();
        Require(SamePath(reference, model), "Reopened drawing references an unexpected file: " + reference);
        var readings = new List<DrawingDimensionReading>();
        for (IDisplayDimension display = view.GetFirstDisplayDimension5(); display != null; display = display.GetNext5())
        {
            IAnnotation annotation = (IAnnotation)display.GetAnnotation();
            readings.Add(new DrawingDimensionReading {
                id = annotation.GetName(),
                millimeters = display.GetDimension2(0).SystemValue * 1000,
                dangling = annotation.IsDangling(),
                numeric_override = display.GetOverride(),
                shows_value = display.ShowDimensionValue,
                prefix = display.GetText((int)swDimensionTextParts_e.swDimensionTextPrefix),
                suffix = display.GetText((int)swDimensionTextParts_e.swDimensionTextSuffix),
                above = display.GetText((int)swDimensionTextParts_e.swDimensionTextCalloutAbove),
                below = display.GetText((int)swDimensionTextParts_e.swDimensionTextCalloutBelow),
                attached_entities = annotation.GetAttachedEntityCount3(),
                position_m = (double[])annotation.GetPosition()
            });
        }
        var result = new SteppedShaftDrawingReading {
            revision = revision, template = template, sheet_format = sheet.GetTemplateName(),
            first_angle = props[4] != 0, view_scale = view.ScaleDecimal, sheet_scale = props[2] / props[3], sheet_size_m = new double[] {props[5], props[6]},
            view_bounds_m = (double[])view.GetOutline(), referenced_model = reference, dimensions = readings
        };
        foreach (INote note in (Array)((IView)drawing.GetFirstView()).GetNotes())
        {
            string content = note.GetText();
            if (content == title[0]) result.drawing_name = content;
            if (content == title[1]) result.drawing_number = content;
            if (content == title[2]) result.material = content;
            if (content == title[3]) result.notice = content;
        }
        return result;
    }

    private static void Save(IModelDoc2 doc, string path, object export, TextWriter log)
    {
        Require(!File.Exists(path), "Refusing to overwrite " + path);
        int errors = 0, warnings = 0;
        if (path.EndsWith(".pdf", StringComparison.OrdinalIgnoreCase) || path.EndsWith(".dwg", StringComparison.OrdinalIgnoreCase))
            DrawingLayout.Validate((IDrawingDoc)doc, log);
        bool saved = doc.Extension.SaveAs(path, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
            (int)swSaveAsOptions_e.swSaveAsOptions_Silent, export, ref errors, ref warnings);
        log.WriteLine("SaveAs " + Path.GetFileName(path) + ": errors=" + errors + ", warnings=" + warnings);
        Require(saved && errors == 0 && File.Exists(path), "SaveAs failed: " + path);
    }

    public static SteppedShaftDrawingReading Run(string model, string template, string target,
        Dictionary<string, double> expected, string[] title, int scaleDenominator, TextWriter log, double[][] featuredSegments, double[][] axialChain, bool visible)
    {
        ISldWorks app = Connect();
        if (visible) app.Visible = true;
        string revision = app.RevisionNumber();
        Require(revision.Split('.')[0] == "31", "SolidWorks 2023 is required.");
        int inputToggle = (int)swUserPreferenceToggle_e.swInputDimValOnCreate;
        bool oldToggle = app.GetUserPreferenceToggle(inputToggle);
        int pdfWeights = (int)swUserPreferenceToggle_e.swPDFExportUseCurrentPrintLineWeights;
        bool oldPdfWeights = app.GetUserPreferenceToggle(pdfWeights);
        IModelDoc2 owned = null;
        IModelDoc2 ownedPart = null;
        try
        {
            Require(app.GetOpenDocumentByName(model) == null, "The generated model copy is already open.");
            int partErrors = 0, partWarnings = 0;
            IModelDoc2 part = app.OpenDoc6(model, (int)swDocumentTypes_e.swDocPART,
                (int)(swOpenDocOptions_e.swOpenDocOptions_Silent | swOpenDocOptions_e.swOpenDocOptions_ReadOnly),
                "", ref partErrors, ref partWarnings);
            if (part != null && SamePath(part.GetPathName(), model)) ownedPart = part;
            log.WriteLine("Opened model copy: errors=" + partErrors + ", warnings=" + partWarnings);
            Require(ownedPart != null && partErrors == 0, "Could not open the model copy for drawing.");
            owned = app.NewDocument(template, 0, 0, 0) as IModelDoc2;
            Require(owned != null && owned is IDrawingDoc, "Cannot create the GB template drawing.");
            IDrawingDoc drawing = (IDrawingDoc)owned;
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            ISheet sheet = drawing.IGetCurrentSheet();
            double[] props = (double[])sheet.GetProperties2();
            sheet.SetProperties2((int)props[0], (int)props[1], 1, scaleDenominator, true, props[5], props[6], props[7] != 0);
            string actualTemplate = sheet.GetTemplateName();
            log.WriteLine("Requested drwdot path: " + template);
            log.WriteLine("ISheet.GetTemplateName(): " + actualTemplate);
            Require(actualTemplate.IndexOf("gb", StringComparison.OrdinalIgnoreCase) >= 0,
                "The template does not reference a GB sheet format.");
            IView view = null;
            if (featuredSegments == null)
            {
                view = drawing.CreateDrawViewFromModelView3(model, "*Front", props[5] / 2, props[6] * 0.56, 0)
                    ?? drawing.CreateDrawViewFromModelView3(model, "*\u524d\u89c6", props[5] / 2, props[6] * 0.56, 0);
            }
            else
            {
                var viewNames = (Array)part.GetModelViewNames();
                log.WriteLine("Model views: " + String.Join(",", (string[])viewNames));
                foreach (string name in new[] { "*\u4e0a\u89c6", "*Top", "*\u4fef\u89c6" })
                {
                    view = drawing.CreateDrawViewFromModelView3(model, name, props[5] * 0.46, props[6] * 0.56, 0);
                    if (view == null) continue;
                    var t = (double[])view.ModelToViewTransform.ArrayData;
                    log.WriteLine("Selected " + name + ": " + String.Join(",", t));
                    Require(t[0] > 1 - Epsilon && t[5] > 1 - Epsilon && Math.Abs(t[1]) < Epsilon,
                        "Main view must face the +Y keyways with X to the right.");
                    break;
                }
            }
            Require(view != null, "Could not create the requested model view.");
            // The first view can autoscale the sheet. Restore the requested
            // scale for the title block, sheet sketch, and model view together.
            sheet.SetProperties2((int)props[0], (int)props[1], 1, scaleDenominator, true, props[5], props[6], props[7] != 0);
            view.ScaleDecimal = 1.0 / scaleDenominator;
            log.WriteLine("View reference: " + view.GetReferencedModelName() + "; requested: " + model);
            Require(view.ReferencedDocument != null && SamePath(view.ReferencedDocument.GetPathName(), model),
                "The front view points at an unexpected document.");
            app.SetUserPreferenceToggle(inputToggle, false);
            const int opt = (int)swUserPreferenceOption_e.swDetailingNoOptionSpecified;
            var extension = owned.Extension;
            Require(extension.SetUserPreferenceDouble((int)swUserPreferenceDoubleValue_e.swPageSetupPrinterThinLineWeight, opt, 0.00025) &&
                extension.SetUserPreferenceDouble((int)swUserPreferenceDoubleValue_e.swPageSetupPrinterNormalLineWeight, opt, 0.00050) &&
                extension.SetUserPreferenceInteger((int)swUserPreferenceIntegerValue_e.swLineFontVisibleEdgesThickness, opt, (int)swLineWeights_e.swLW_NORMAL) &&
                extension.SetUserPreferenceInteger((int)swUserPreferenceIntegerValue_e.swLineFontDimensionsThickness, opt, (int)swLineWeights_e.swLW_THIN),
                "Could not set GB drawing line weights.");
            SetNotes(owned, drawing, sheet, title, log);
            if (featuredSegments == null) AddDimensions(app, owned, drawing, view, log);
            else
            {
                drawing.ActivateView("");
                owned.ViewZoomtofit2();
                owned.GraphicsRedraw2();
                if (System.Environment.GetEnvironmentVariable("D002_PROJECTION_DIAGNOSTIC") == "1")
                {
                    var diagnostic = (IExportPdfData)app.GetExportFileData((int)swExportDataFileType_e.swExportPdfData);
                    diagnostic.ViewPdfAfterSaving = false;
                    Save(owned, target + "-projection-diagnostic.pdf", diagnostic, log);
                }
                AddFeaturedDimensions(app, owned, drawing, view, featuredSegments, axialChain, log);
                view.SetDisplayMode3(false, (int)swDisplayMode_e.swHIDDEN, false, false);

            }
            Require(owned.ForceRebuild3(false), "Cannot rebuild the drawing.");
            string native = target + ".SLDDRW";
            Save(owned, native, null, log);
            Require(SamePath(owned.GetPathName(), native), "Drawing saved under unexpected path.");
            CloseOwned(app, owned);
            owned = null;
            Require(app.GetOpenDocumentByName(native) == null, "Drawing is still open after close.");
            int errors = 0, warnings = 0;
            var reopened = app.OpenDoc6(native, (int)swDocumentTypes_e.swDocDRAWING,
                (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref errors, ref warnings);
            if (reopened != null && SamePath(reopened.GetPathName(), native)) owned = reopened;
            Require(owned != null && errors == 0, "Cannot reopen the native drawing. Error: " + errors);
            var read = ReadDrawing(owned, template, model, revision, title);
            Require(Math.Abs(read.view_scale - 1.0 / scaleDenominator) < Epsilon &&
                Math.Abs(read.sheet_scale - read.view_scale) < Epsilon, "Unexpected reopened sheet or view scale.");
            Require(read.first_angle && read.drawing_name == title[0] && read.drawing_number == title[1] && read.material == title[2] && read.notice == title[3], "Projection or title block verification failed.");
            Require(read.dimensions.Count == expected.Count, "Wrong count of dimensions after reopen.");
            var seen = new HashSet<string>();
            foreach (var dimension in read.dimensions)
            {
                log.WriteLine("Readback " + dimension.id + ": " + dimension.millimeters + " mm, attachments=" + dimension.attached_entities);
                double value;
                Require(seen.Add(dimension.id) && expected.TryGetValue(dimension.id, out value) &&
                    Math.Abs(dimension.millimeters - value) <= 0.001, "Unexpected dimension: " + dimension.id);
                Require(!dimension.dangling && dimension.attached_entities > 0 && !dimension.numeric_override &&
                    dimension.shows_value && (String.IsNullOrEmpty(dimension.suffix) || dimension.suffix == ")" && dimension.prefix == "(") &&
                    String.IsNullOrEmpty(dimension.above) && String.IsNullOrEmpty(dimension.below) &&
                    ((dimension.prefix ?? "") == (dimension.id.StartsWith("D") ? DiameterSymbol : "") ||
                    dimension.prefix == "(" && dimension.suffix == ")"),
                    "Dangling or overridden dimension: " + dimension.id + " prefix " + dimension.prefix);
            }
            var pdf = (IExportPdfData)app.GetExportFileData((int)swExportDataFileType_e.swExportPdfData);
            pdf.ViewPdfAfterSaving = false;
            DrawingLayout.Compare((IDrawingDoc)owned, log, baseline);
            Save(owned, target + ".pdf", pdf, log);
            Save(owned, target + ".dwg", null, log);
            return read;
        }
        finally
        {
            try { app.SetUserPreferenceToggle(inputToggle, oldToggle); }
            catch (COMException e) { log.WriteLine("Could not restore input preference: " + e.ErrorCode); }
            try { app.SetUserPreferenceToggle(pdfWeights, oldPdfWeights); }
            catch (COMException e) { log.WriteLine("Could not restore PDF preference: " + e.ErrorCode); }
            try { if (owned != null) CloseOwned(app, owned); }
            finally
            {
                if (ownedPart != null && app.GetOpenDocumentByName(model) != null)
                    CloseOwned(app, ownedPart);
            }
        }
    }
}
