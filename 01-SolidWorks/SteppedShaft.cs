using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed class ShaftSegmentReading
{
    public double start_x_mm { get; set; }
    public double end_x_mm { get; set; }
    public double length_mm { get; set; }
    public double diameter_mm { get; set; }
}

public sealed class ShaftReading
{
    public string solidworks_revision { get; set; }
    public string template { get; set; }
    public string reopened_path { get; set; }
    public int body_count { get; set; }
    public double left_x_mm { get; set; }
    public double total_length_mm { get; set; }
    public double max_diameter_mm { get; set; }
    public double volume_mm3 { get; set; }
    public List<ShaftSegmentReading> segments { get; set; }
}

public static class SteppedShaft
{
    private const string ProgId = "SldWorks.Application.31";
    private const double PositionToleranceM = 1e-8;
    private const double DirectionTolerance = 1e-8;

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

    private static IFeature FindXYPlane(IModelDoc2 doc)
    {
        for (IFeature feature = doc.FirstFeature() as IFeature; feature != null;
             feature = feature.GetNextFeature() as IFeature)
        {
            if (feature.GetTypeName2() != "RefPlane") continue;
            IRefPlane plane = (IRefPlane)feature.GetSpecificFeature2();
            double[] transform = (double[])plane.Transform.ArrayData;
            // Rotation row 3 is the plane normal. Translation Z is the plane offset.
            if (Math.Abs(Math.Abs(transform[8]) - 1) < DirectionTolerance &&
                Math.Abs(transform[11]) < PositionToleranceM) return feature;
        }
        throw new InvalidOperationException("Template needs a reference plane in global XY.");
    }

    private static void Build(IModelDoc2 doc, double[] pointsMm, TextWriter log)
    {
        doc.ClearSelection2(true);
        Require(FindXYPlane(doc).Select2(false, 0), "Cannot select the XY plane.");
        ISketchManager manager = doc.SketchManager;
        manager.InsertSketch(true);
        ISketch sketch = manager.ActiveSketch;
        Require(sketch != null, "Cannot start the XY sketch.");
        bool previousAddToDb = manager.AddToDB;
        ISketchSegment axis;
        try
        {
            manager.AddToDB = true;
            for (int i = 0; i < pointsMm.Length - 2; i += 2)
            {
                Require(manager.CreateLine(pointsMm[i] * 0.001, pointsMm[i + 1] * 0.001, 0,
                    pointsMm[i + 2] * 0.001, pointsMm[i + 3] * 0.001, 0) != null,
                    "Cannot create profile edge " + (i / 2 + 1));
            }
            // Separate construction entity along global X. Negative X avoids overlap with the profile.
            axis = manager.CreateCenterLine(-pointsMm[pointsMm.Length - 4] * 0.001, 0, 0, 0, 0, 0);
            Require(axis != null, "Cannot create the X-axis centerline.");
        }
        finally
        {
            manager.AddToDB = previousAddToDb;
            log.WriteLine("SketchManager.AddToDB restored: " + manager.AddToDB);
        }
        manager.InsertSketch(true);
        Require(manager.ActiveSketch == null, "Cannot exit the XY sketch.");
        IFeature profile = (IFeature)sketch;
        doc.ClearSelection2(true);
        Require(profile.Select2(false, 0), "Cannot select the profile sketch.");
        SelectData axisSelection = ((ISelectionMgr)doc.SelectionManager).CreateSelectData();
        axisSelection.Mark = 16;
        Require(axis.Select4(true, axisSelection), "Cannot select the revolve axis with mark 16.");
        int blind = (int)swEndConditions_e.swEndCondBlind;
        IFeature revolve = doc.FeatureManager.FeatureRevolve2(
            SingleDir: true, IsSolid: true, IsThin: false, IsCut: false,
            ReverseDir: false, BothDirectionUpToSameEntity: false, Dir1Type: blind, Dir2Type: blind,
            Dir1Angle: 2 * Math.PI, Dir2Angle: 0, OffsetReverse1: false, OffsetReverse2: false,
            OffsetDistance1: 0, OffsetDistance2: 0, ThinType: 0, ThinThickness1: 0, ThinThickness2: 0,
            Merge: true, UseFeatScope: false, UseAutoSelect: true);
        Require(revolve != null && doc.ForceRebuild3(false), "Revolve or rebuild failed.");
    }

    private static bool AlongX(double x, double y, double z)
    {
        return Math.Abs(Math.Abs(x) - 1) < DirectionTolerance &&
            Math.Abs(y) < DirectionTolerance && Math.Abs(z) < DirectionTolerance;
    }

    private static ShaftReading Measure(IModelDoc2 doc)
    {
        Array bodies = ((IPartDoc)doc).GetBodies2((int)swBodyType_e.swSolidBody, false) as Array;
        int count = bodies == null ? 0 : bodies.Length;
        Require(count == 1, "Expected exactly one solid. Actual: " + count);
        IBody2 body = (IBody2)bodies.GetValue(0);
        var segments = new List<ShaftSegmentReading>();
        foreach (IFace2 face in (Array)body.GetFaces())
        {
            ISurface surface = (ISurface)face.GetSurface();
            if (surface.IsPlane()) continue;
            Require(surface.IsCylinder(), "Unexpected non-cylindrical shaft surface.");
            double[] cylinder = (double[])surface.CylinderParams;
            Require(AlongX(cylinder[3], cylinder[4], cylinder[5]) &&
                Math.Abs(cylinder[1]) < PositionToleranceM && Math.Abs(cylinder[2]) < PositionToleranceM,
                "Cylinder is not coaxial with global X through the origin.");

            var ends = new List<double>();
            foreach (IEdge edge in (Array)face.GetEdges())
            {
                foreach (IFace2 neighbor in (Array)edge.GetTwoAdjacentFaces2())
                {
                    if (neighbor == null) continue;
                    ISurface side = (ISurface)neighbor.GetSurface();
                    if (!side.IsPlane()) continue;
                    double[] plane = (double[])side.PlaneParams;
                    Require(AlongX(plane[0], plane[1], plane[2]), "A shoulder is not normal to X.");
                    double x = plane[3];
                    if (!ends.Exists(value => Math.Abs(value - x) < PositionToleranceM)) ends.Add(x);
                }
            }
            Require(ends.Count == 2, "Cylinder does not have two distinct planar ends.");
            ends.Sort();
            segments.Add(new ShaftSegmentReading {
                start_x_mm = ends[0] * 1000,
                end_x_mm = ends[1] * 1000,
                length_mm = (ends[1] - ends[0]) * 1000,
                diameter_mm = cylinder[6] * 2000
            });
        }
        Require(segments.Count > 0, "No cylindrical faces were measured.");
        segments.Sort((left, right) => left.start_x_mm.CompareTo(right.start_x_mm));
        double maxDiameter = 0;
        foreach (ShaftSegmentReading segment in segments)
            maxDiameter = Math.Max(maxDiameter, segment.diameter_mm);
        IMassProperty mass = doc.Extension.CreateMassProperty();
        Require(mass != null, "Cannot read mass properties.");
        mass.UseSystemUnits = true;
        return new ShaftReading {
            body_count = count,
            left_x_mm = segments[0].start_x_mm,
            total_length_mm = segments[segments.Count - 1].end_x_mm - segments[0].start_x_mm,
            max_diameter_mm = maxDiameter,
            volume_mm3 = mass.Volume * 1e9,
            segments = segments,
            reopened_path = doc.GetPathName()
        };
    }

    private static void CloseOwned(ISldWorks app, IModelDoc2 owned)
    {
        string title = owned.GetTitle();
        int sameTitle = 0;
        bool ownsTitle = false;
        Array documents = app.GetDocuments() as Array;
        if (documents == null) return;
        foreach (IModelDoc2 candidate in documents)
        {
            if (!String.Equals(candidate.GetTitle(), title, StringComparison.OrdinalIgnoreCase)) continue;
            sameTitle++;
            ownsTitle |= Object.ReferenceEquals(candidate, owned);
        }
        Require(sameTitle == 1 && ownsTitle, "Refusing to close an ambiguous or unrelated document.");
        app.CloseDoc(title);
    }

    public static ShaftReading Run(double[] pointsMm, string output, string template, TextWriter log)
    {
        return RunWithFeatures(pointsMm, output, template, log, null, (doc, revision, resolvedTemplate) => {
            ShaftReading reading = Measure(doc);
            reading.solidworks_revision = revision;
            reading.template = resolvedTemplate;
            return reading;
        });
    }

    public static T RunWithFeatures<T>(double[] pointsMm, string output, string template,
        TextWriter log, Action<IModelDoc2> featureBuilder, Func<IModelDoc2, string, string, T> readback)
    {
        ISldWorks app = Connect();
        string revision = app.RevisionNumber();
        Require(revision.Split('.')[0] == "31", "Expected SolidWorks 2023. Found " + revision);
        log.WriteLine("SolidWorks revision " + revision);
        if (String.IsNullOrWhiteSpace(template))
            template = app.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplatePart);
        Require(File.Exists(template), "Part template missing. Configure the SolidWorks default or pass -TemplatePath.");
        Require(!File.Exists(output) && app.GetOpenDocumentByName(output) == null, "Output must be new.");
        log.WriteLine("Template: " + template);
        IModelDoc2 owned = null;
        try
        {
            owned = app.NewDocument(template, 0, 0, 0) as IModelDoc2;
            Require(owned != null && owned is IPartDoc, "Cannot create a new part.");
            Array initial = ((IPartDoc)owned).GetBodies2((int)swBodyType_e.swSolidBody, false) as Array;
            Require(initial == null || initial.Length == 0, "Part template must be empty.");
            Build(owned, pointsMm, log);
            if (featureBuilder != null) featureBuilder(owned);
            int errors = 0, warnings = 0;
            bool saved = owned.Extension.SaveAs(output, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, ref errors, ref warnings);
            log.WriteLine("SaveAs errors=" + errors + "; warnings=" + warnings);
            Require(saved && errors == 0 && File.Exists(output), "SaveAs failed.");
            Require(SamePath(owned.GetPathName(), output), "SaveAs did not bind the new part to the requested path.");
            CloseOwned(app, owned);
            owned = null;
            Require(app.GetOpenDocumentByName(output) == null, "Saved part did not close.");
            log.WriteLine("Saved part closed. Reopening from disk.");
            IModelDoc2 reopened = app.OpenDoc6(output, (int)swDocumentTypes_e.swDocPART,
                (int)(swOpenDocOptions_e.swOpenDocOptions_Silent | swOpenDocOptions_e.swOpenDocOptions_ReadOnly),
                "", ref errors, ref warnings);
            if (reopened != null && SamePath(reopened.GetPathName(), output)) owned = reopened;
            log.WriteLine("OpenDoc6 errors=" + errors + "; warnings=" + warnings);
            Require(owned != null && errors == 0, "Could not reopen the saved part.");
            return readback(owned, revision, template);
        }
        finally
        {
            if (owned != null)
            {
                CloseOwned(app, owned);
                log.WriteLine("Closed the part owned by this run.");
            }
        }
    }

    private static bool SamePath(string actual, string expected)
    {
        return !String.IsNullOrWhiteSpace(actual) &&
            String.Equals(Path.GetFullPath(actual), expected, StringComparison.OrdinalIgnoreCase);
    }
}
