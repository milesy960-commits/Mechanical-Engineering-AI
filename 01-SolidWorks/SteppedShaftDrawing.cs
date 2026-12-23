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
        try { return (ISldWorks)Marshal.GetActiveObject(ProgId); }
        catch (COMException ex)
        {
            if (ex.ErrorCode != unchecked((int)0x800401E3)) throw;
            return (ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID(ProgId, true));
        }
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
            owned |= Object.ReferenceEquals(open, document);
        }
        Require(matches == 1 && owned, "Refusing to close an unrelated document: " + title);
        app.CloseDoc(title);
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
        Require(((IAnnotation)notice.GetAnnotation()).SetPosition2(0.035, props[6] - 0.055, 0),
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
        bool saved = doc.Extension.SaveAs(path, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
            (int)swSaveAsOptions_e.swSaveAsOptions_Silent, export, ref errors, ref warnings);
        log.WriteLine("SaveAs " + Path.GetFileName(path) + ": errors=" + errors + ", warnings=" + warnings);
        Require(saved && errors == 0 && File.Exists(path), "SaveAs failed: " + path);
    }

    public static SteppedShaftDrawingReading Run(string model, string template, string target,
        Dictionary<string, double> expected, string[] title, int scaleDenominator, TextWriter log)
    {
        ISldWorks app = Connect();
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
            ISheet sheet = drawing.IGetCurrentSheet();
            double[] props = (double[])sheet.GetProperties2();
            sheet.SetProperties2((int)props[0], (int)props[1], 1, scaleDenominator, true, props[5], props[6], props[7] != 0);
            Require(sheet.GetTemplateName().IndexOf("gb", StringComparison.OrdinalIgnoreCase) >= 0,
                "The template does not reference a GB sheet format.");
            IView view = drawing.CreateDrawViewFromModelView3(model, "*Front", props[5] / 2, props[6] * 0.56, 0);
            if (view == null)
                view = drawing.CreateDrawViewFromModelView3(model, "*\u524d\u89c6", props[5] / 2, props[6] * 0.56, 0);
            Require(view != null, "Front view creation returned null.");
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
            AddDimensions(app, owned, drawing, view, log);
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
                    dimension.shows_value && String.IsNullOrEmpty(dimension.suffix) &&
                    String.IsNullOrEmpty(dimension.above) && String.IsNullOrEmpty(dimension.below) &&
                    (dimension.prefix ?? "") == (dimension.id.StartsWith("D") ? DiameterSymbol : ""),
                    "Dangling or overridden dimension: " + dimension.id + " prefix " + dimension.prefix);
            }
            var pdf = (IExportPdfData)app.GetExportFileData((int)swExportDataFileType_e.swExportPdfData);
            pdf.ViewPdfAfterSaving = false;
            app.SetUserPreferenceToggle(pdfWeights, true);
            Save(owned, target + ".pdf", pdf, log);
            Save(owned, target + ".dwg", null, log);
            return read;
        }
        finally
        {
            app.SetUserPreferenceToggle(inputToggle, oldToggle);
            app.SetUserPreferenceToggle(pdfWeights, oldPdfWeights);
            try { if (owned != null) CloseOwned(app, owned); }
            finally
            {
                if (ownedPart != null && app.GetOpenDocumentByName(model) != null)
                    CloseOwned(app, ownedPart);
            }
        }
    }
}
