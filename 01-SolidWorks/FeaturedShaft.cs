using System;
using System.Collections.Generic;
using System.IO;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class FeaturedShaft
{
    private const double Tol = 1e-7;

    private static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidOperationException(message);
    }

    private static IFeature Plane(IModelDoc2 doc, int normalComponent)
    {
        for (IFeature f = doc.FirstFeature() as IFeature; f != null; f = f.GetNextFeature() as IFeature)
        {
            if (f.GetTypeName2() != "RefPlane") continue;
            var t = (double[])((IRefPlane)f.GetSpecificFeature2()).Transform.ArrayData;
            if (Math.Abs(Math.Abs(t[6 + normalComponent]) - 1) < Tol &&
                Math.Abs(t[9 + normalComponent]) < Tol) return f;
        }
        throw new InvalidOperationException("Required global principal plane not found.");
    }

    private static void AddSlot(IModelDoc2 doc, double[] slot, int index)
    {
        double x0 = slot[0], x1 = slot[1], half = slot[2] / 2;
        double baseRadius = slot[4];
        double left = slot[5] == 1 ? x0 + half : x0 - half;
        double right = x1 - half;
        double floor = baseRadius - slot[3];
        var plane = Plane(doc, 1);
        var t = (double[])((IRefPlane)plane.GetSpecificFeature2()).Transform.ArrayData;
        doc.ClearSelection2(true);
        Require(plane.Select2(false, 0), "Cannot select XZ plane.");
        int distance = (int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_Distance;
        int flip = (int)swRefPlaneReferenceConstraints_e.swRefPlaneReferenceConstraint_OptionFlip;
        var offset = (IRefPlane)doc.FeatureManager.InsertRefPlane(t[7] > 0 ? distance : distance | flip, floor, 0, 0, 0, 0);
        Require(offset != null, "Cannot insert keyway floor plane.");
        var offsetTransform = (double[])offset.Transform.ArrayData;
        Require(Math.Abs(offsetTransform[10] - floor) < Tol, "Offset plane is not at the keyway floor.");
        doc.ClearSelection2(true);
        Require(((IFeature)offset).Select2(false, 0), "Cannot select floor plane.");
        var sk = doc.SketchManager;
        sk.InsertSketch(true);
        var active = sk.ActiveSketch;
        var sketch = (IFeature)active;
        var transform = (double[])active.ModelToSketchTransform.ArrayData;
        Func<double, double, double[]> point = (x, z) => new[] {
            x * transform[0] + floor * transform[3] + z * transform[6] + transform[9],
            x * transform[1] + floor * transform[4] + z * transform[7] + transform[10]
        };
        Func<double, double, double, double, ISketchSegment> line = (x, z, xx, zz) => {
            var a = point(x, z); var b = point(xx, zz);
            return sk.CreateLine(a[0], a[1], 0, b[0], b[1], 0);
        };
        Func<double, double, double, double, double, ISketchSegment> arc = (x, z, xx, zz, mid) => {
            var a = point(x, z); var b = point(xx, zz); var c = point(mid, 0);
                        var center = point(x, 0);
            var cross = (a[0] - center[0]) * (c[1] - center[1]) -
                (a[1] - center[1]) * (c[0] - center[0]);
            return sk.CreateArc(center[0], center[1], 0, a[0], a[1], 0, b[0], b[1], 0, (short)(cross > 0 ? 1 : -1));
        };
        bool previous = sk.AddToDB;
        try
        {
            sk.AddToDB = true;
            Require(line(left, -half, right, -half) != null, "Slot lower line");
            Require(arc(right, -half, right, half, x1) != null, "Slot right arc");
            Require(line(right, half, left, half) != null, "Slot upper line");
            if (slot[5] == 1)
                Require(arc(left, half, left, -half, x0) != null, "Slot left arc");
            else
                Require(line(left, half, left, -half) != null, "Slot open end line");
        }
        finally { sk.AddToDB = previous; }
        sk.InsertSketch(true);
        doc.ClearSelection2(true);
        Require(sketch.Select2(false, 0), "Cannot select slot contour.");
        var cut = doc.FeatureManager.FeatureCut4(
            true, false, transform[5] > 0, 0, 0, slot[3] + half, 0,
            false, false, false, false, 0, 0, false, false, false, false,
            false, false, true, false, false, false,
            (int)swStartConditions_e.swStartSketchPlane, 0, false, false);
        Require(cut != null, "Cut returned null for slot " + index); Require(doc.ForceRebuild3(false), "Rebuild failed for slot " + index);
        cut.Name = "ShaftKeyway-" + index;
    }

    private static IBody2 Solid(IModelDoc2 doc)
    {
        var bodies = (Array)((IPartDoc)doc).GetBodies2((int)swBodyType_e.swSolidBody, false);
        Require(bodies != null && bodies.Length == 1, "Expected one solid.");
        return (IBody2)bodies.GetValue(0);
    }

    private static void SelectCircularEdges(IModelDoc2 doc, double x, bool smallest)
    {
        var edges = new List<IEdge>();
        double chosen = smallest ? double.PositiveInfinity : double.NegativeInfinity;
        foreach (IEdge edge in (Array)Solid(doc).GetEdges())
        {
            var curve = (ICurve)edge.GetCurve();
            if (!curve.IsCircle()) continue;
            var p = (double[])curve.CircleParams;
            if (Math.Abs(p[0] - x) > Tol || Math.Abs(p[1]) > Tol ||
                Math.Abs(p[2]) > Tol || Math.Abs(Math.Abs(p[3]) - 1) > Tol) continue;
            if (smallest ? p[6] < chosen - Tol : p[6] > chosen + Tol)
            {
                edges.Clear();
                chosen = p[6];
            }
            if (Math.Abs(p[6] - chosen) < Tol) edges.Add(edge);
        }
        Require(edges.Count > 0, "No circular edge at x=" + x);
        doc.ClearSelection2(true);
        var data = ((ISelectionMgr)doc.SelectionManager).CreateSelectData();
        data.Mark = 1;
        foreach (IEdge edge in edges)
            Require(((IEntity)edge).Select4(true, data), "Cannot select edge at x=" + x);
    }

    private static void AddFinishes(IModelDoc2 doc, double[][] fillets, double[][] chamfers)
    {
        for (int i = 0; i < fillets.Length; i++)
        {
            SelectCircularEdges(doc, fillets[i][0], true);
            var f = doc.FeatureManager.FeatureFillet(
                (int)swFeatureFilletOptions_e.swFeatureFilletUniformRadius, fillets[i][1],
                (int)swFeatureFilletType_e.swFeatureFilletType_Simple,
                (int)swFilletOverFlowType_e.swFilletOverFlowType_Default, null, null, null);
            Require(f != null, "Fillet failed at x=" + fillets[i][0]);
            ((IFeature)f).Name = "ShaftFillet-" + (i + 1);
        }
        for (int i = 0; i < chamfers.Length; i++)
        {
            SelectCircularEdges(doc, chamfers[i][0], false);
            var f = doc.FeatureManager.InsertFeatureChamfer(0, (int)swChamferType_e.swChamferAngleDistance,
                chamfers[i][1], chamfers[i][2], 0, 0, 0, 0);
            Require(f != null, "Chamfer failed at x=" + chamfers[i][0]);
            f.Name = "ShaftChamfer-" + (i + 1);
        }
    }

    private static Array FeatureFaces(IModelDoc2 doc, string name)
    {
        var feature = (IFeature)((IPartDoc)doc).FeatureByName(name);
        bool warning;
        Require(feature != null && feature.GetErrorCode2(out warning) == 0, "Missing or failed feature: " + name);
        var faces = (Array)feature.GetFaces();
        Require(faces != null && faces.Length > 0, "Feature has no faces: " + name);
        return faces;
    }

    private static object ReadFinishes(IModelDoc2 doc, double[][] fillets, double[][] chamfers)
    {
        var rounds = new List<object>();
        var bevels = new List<object>();
        for (int i = 0; i < fillets.Length; i++)
        {
            double radius = double.NaN;
            foreach (IFace2 face in FeatureFaces(doc, "ShaftFillet-" + (i + 1)))
            {
                var surface = (ISurface)face.GetSurface();
                if (!surface.IsTorus()) continue;
                radius = ((double[])surface.TorusParams)[7];
                Require(Math.Abs(radius - fillets[i][1]) < Tol, "Fillet radius mismatch: " + radius);
            }
            Require(!double.IsNaN(radius), "No toroidal fillet surface.");
            rounds.Add(new { shoulder_x_mm = fillets[i][0] * 1000, radius_mm = radius * 1000 });
        }
        for (int i = 0; i < chamfers.Length; i++)
        {
            double low = double.PositiveInfinity, high = double.NegativeInfinity, angle = double.NaN;
            foreach (IFace2 face in FeatureFaces(doc, "ShaftChamfer-" + (i + 1)))
            {
                var surface = (ISurface)face.GetSurface();
                if (!surface.IsCone()) continue;
                var box = (double[])face.GetBox();
                low = Math.Min(low, box[0]);
                high = Math.Max(high, box[3]);
                angle = Math.Abs(((double[])surface.ConeParams)[7]);
            }
            Require(Math.Abs(high - low - chamfers[i][1]) < Tol &&
                Math.Abs(angle - chamfers[i][2]) < Tol, "Chamfer geometry mismatch: " + (high - low) + ", " + angle);
            bevels.Add(new { min_x_mm = low * 1000, max_x_mm = high * 1000,
                distance_mm = (high - low) * 1000, angle_deg = angle * 180 / Math.PI });
        }
        return new { fillets = rounds, chamfers = bevels };
    }

    public static object Run(double[] profile, double[][] slots, double[][] fillets, double[][] chamfers, string output, string template, TextWriter log)
    {
        return SteppedShaft.RunWithFeatures<object>(profile, output, template, log,
            doc => {
                for (int i = 0; i < slots.Length; i++) AddSlot(doc, slots[i], i + 1);
                AddFinishes(doc, fillets, chamfers);
            },
            (doc, revision, path) => {
                Require(doc.ForceRebuild3(false), "Rebuild after reopen failed.");
                var bodies = (Array)((IPartDoc)doc).GetBodies2((int)swBodyType_e.swSolidBody, false);
                Require(bodies != null && bodies.Length == 1, "Expected one body.");
                var body = (IBody2)bodies.GetValue(0);
                double xMax, y, z, xMin = 0;
                Require(body.GetExtremePoint(1, 0, 0, out xMax, out y, out z) &&
                    body.GetExtremePoint(-1, 0, 0, out xMin, out y, out z), "Could not read shaft ends.");
                var readings = new List<object>();
                for (int i = 0; i < slots.Length; i++)
                {
                    var cut = (IFeature)((IPartDoc)doc).FeatureByName("ShaftKeyway-" + (i + 1));
                    Require(cut != null, "Missing keyway after reopen.");
                    bool warning;
                    Require(cut.GetErrorCode2(out warning) == 0, "Keyway reports a rebuild error.");
                    double[] slot = slots[i];
                    double min = double.PositiveInfinity, max = double.NegativeInfinity;
                    double zMin = double.PositiveInfinity, zMax = double.NegativeInfinity;
                    double floor = double.NaN;
                    foreach (IFace2 face in (Array)cut.GetFaces())
                    {
                        var surface = (ISurface)face.GetSurface();
                        var box = (double[])face.GetBox();
                        min = Math.Min(min, box[0]); max = Math.Max(max, box[3]);
                        zMin = Math.Min(zMin, box[2]); zMax = Math.Max(zMax, box[5]);
                        if (surface.IsPlane())
                        {
                            var p = (double[])surface.PlaneParams;
                            if (Math.Abs(Math.Abs(p[1]) - 1) < Tol) floor = p[4];
                        }
                    }
                    double depth = slot[4] - floor, width = zMax - zMin;
                    Require(Math.Abs(width - slot[2]) < Tol && Math.Abs(depth - slot[3]) < Tol &&
                        Math.Abs(min - slot[0]) < Tol && Math.Abs(max - slot[1]) < Tol,
                        String.Format("Slot {0} measured x={1}..{2}, width={3}, depth={4} m", i+1,min,max,width,depth));
                    readings.Add(new { start_x_mm = min * 1000, end_x_mm = max * 1000,
                        width_mm = width * 1000, depth_mm = depth * 1000 });
                }
                return new { body_count = bodies.Length, total_length_mm = (xMax - xMin) * 1000,
                    revision, rebuild_passed = true, keyways = readings, finishes = ReadFinishes(doc, fillets, chamfers) };
            });
    }
}
