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

    private static string HoleName(string[] threads,int index)
    {
        bool tapped=threads[index].Length>0;
        int ordinal=1;
        for(int j=0;j<index;j++)if((threads[j].Length>0)==tapped)ordinal++;
        return (tapped?"ShaftTappedHole":"ShaftPinHole")+(ordinal==1?"":"-"+ordinal);
    }

    private static void AddHole(IModelDoc2 doc,string thread,double[] hole,string name)
    {
        double x=hole[hole.Length-1],sign=x>0?-1:1;
        doc.ClearSelection2(true);
        Require(doc.Extension.SelectByRay(x-sign*.010,hole[0],hole[1],sign,0,0,1e-6,
            (int)swSelectType_e.swSelFACES,false,0,0),"Missing face "+name);
        if(thread.Length>0) {
            var tap=hole;
            // Hole Wizard blind depth is measured before the drill point.
            double drillAngle = 118 * Math.PI / 180;
            double tip = tap[2] / (2 * Math.Tan(drillAngle / 2));
            var tapped = (IFeature)doc.FeatureManager.HoleWizard5((int)swWzdGeneralHoleTypes_e.swWzdTap,
                (int)swWzdHoleStandards_e.swStandardGB,
                (int)swWzdHoleStandardFastenerTypes_e.swStandardGBTappedHole, thread,
                (int)swEndConditions_e.swEndCondBlind, tap[2], tap[3] - tip, -1,
                tap[4], -1, -1, -1, -1, drillAngle,
                (int)swWzdHoleCosmeticThreadTypes_e.swCosmeticThreadWithoutCallout,
                -1, -1, -1, -1, -1, "", false, false, true, false, false, false);
            Require(tapped != null, "Hole Wizard failed to create the tapped hole.");
            tapped.Name=name;
            return;
        }
        var pin=hole;
        var sk = doc.SketchManager;
        sk.InsertSketch(true);
        var active = sk.ActiveSketch;
        var t = (double[])active.ModelToSketchTransform.ArrayData;
        var feature = (IFeature)active;
        bool previous = sk.AddToDB;
        try
        {
            sk.AddToDB = true;
            Require(sk.CreateCircleByRadius(x*t[0] + pin[0] * t[3] + pin[1] * t[6] + t[9],
                x*t[1] + pin[0] * t[4] + pin[1] * t[7] + t[10], 0, pin[2] / 2) != null, "Pin hole circle failed.");
        }
        finally { sk.AddToDB = previous; }
        sk.InsertSketch(true);
        doc.ClearSelection2(true);
        Require(feature.Select2(false, 0), "Pin hole sketch selection failed.");
        var cut = doc.FeatureManager.FeatureCut4(true, false, sign*t[2] > 0, 0, 0, pin[3], 0,
            false, false, false, false, 0, 0, false, false, false, false,
            false, false, true, false, false, false,
            (int)swStartConditions_e.swStartSketchPlane, 0, false, false);
        Require(cut != null, "Pin hole cut failed.");
        cut.Name = name;
        var props = ((IFeature)cut).CustomPropertyManager;
        props.Add3("DiameterTolerance", (int)swCustomInfoType_e.swCustomInfoText,
            String.Format(System.Globalization.CultureInfo.InvariantCulture, "+{0:G}/+{1:G} mm", pin[4] * 1000, pin[5] * 1000),
            (int)swCustomPropertyAddOption_e.swCustomPropertyReplaceValue);
    }

    private static object ReadHoles(IModelDoc2 doc, string[] threads, double[][] holes)
    {
        var readings = new List<object>();
        if (holes.Length == 0) return readings;
        var names=new string[holes.Length];
        for (int i = 0; i < names.Length; i++)
        {
            names[i]=HoleName(threads,i);
            double high=0,depth=0,origin=holes[i][holes[i].Length-1];
            double[] cylinder = null;
            foreach (IFace2 face in FeatureFaces(doc, names[i]))
            {
                var surface = (ISurface)face.GetSurface();
                var bounds=(double[])face.GetBox();
                high=Math.Max(high,origin>0?origin-bounds[0]:bounds[3]);
                if (!surface.IsCylinder()) continue;
                var p = (double[])surface.CylinderParams;
                if (Math.Abs(Math.Abs(p[3]) - 1) < Tol && Math.Abs(p[6] * 2 - holes[i][2]) < Tol) {
                    cylinder=p;
                    foreach(IEdge edge in (Array)face.GetEdges()) {
                        var curve=(ICurve)edge.GetCurve();
                        if(curve.IsCircle())depth=Math.Max(depth,Math.Abs(((double[])curve.CircleParams)[0]-origin));
                    }
                }
            }
            Require(cylinder != null, "Missing drilled cylinder for " + names[i]);
            Require(Math.Abs(cylinder[1] - holes[i][0]) < Tol && Math.Abs(cylinder[2] - holes[i][1]) < Tol &&
                Math.Abs(high - holes[i][3]) < Tol, "Hole position or depth mismatch for " + names[i] + ": " + high);
            var feature = (IFeature)((IPartDoc)doc).FeatureByName(names[i]);
            if (threads[i].Length>0)
            {
                var data = (IWizardHoleFeatureData2)feature.GetDefinition();
                Require(data.FastenerSize == threads[i] && Math.Abs(data.ThreadDepth - holes[i][4]) < Tol,
                    "Thread designation or depth differs: " + data.FastenerSize + ", " + data.ThreadDepth);
                readings.Add(new { thread = data.FastenerSize, cylinder_depth_mm=depth*1000, thread_depth_mm = data.ThreadDepth * 1000,
                    diameter_mm = cylinder[6] * 2000, total_depth_mm = high * 1000,
                    y_mm = cylinder[1] * 1000, z_mm = cylinder[2] * 1000 });
            }
            else readings.Add(new { diameter_mm = cylinder[6] * 2000, depth_mm = high * 1000,
                y_mm = cylinder[1] * 1000, z_mm = cylinder[2] * 1000 });
        }
        return readings;
    }

    private static void CaptureView(IModelDoc2 doc, swStandardViews_e view, string file)
    {
        doc.ShowNamedView2("", (int)view);
        doc.ViewZoomtofit2();
        doc.GraphicsRedraw2();
        Require(doc.SaveBMP(file, 1600, 1000) && File.Exists(file), "Could not export " + file);
    }

    private static void Capture(IModelDoc2 doc, string directory)
    {
        doc.ClearSelection2(true);
        CaptureView(doc, swStandardViews_e.swIsometricView, Path.Combine(directory, "shaft-overall.bmp"));
        CaptureView(doc, swStandardViews_e.swLeftView, Path.Combine(directory, "shaft-left-end.bmp"));

        var manager = doc.ModelViewManager;
        var section = (SectionViewData)manager.CreateSectionViewData();
        section.FirstPlane = Plane(doc, 2);
        section.FirstColor = 0x00AA44;
        section.Redraw = true;
        section.ShowSectionCap = true;
        section.KeepCapColor = true;
        section.GraphicsOnlySection = true;
        Require(manager.CreateSectionView(section), "Could not display the keyway section.");
        CaptureView(doc, swStandardViews_e.swIsometricView, Path.Combine(directory, "shaft-keyway-section.bmp"));
    }

    private static double RadiusAt(List<double[]> cylinders, double x)
    {
        double radius = 0;
        foreach (var cylinder in cylinders)
            if (x >= cylinder[0] && x <= cylinder[1]) radius = Math.Max(radius, cylinder[2]);
        return radius;
    }

    private static object ReadEnvelope(IBody2 body, double[] profile, double left, double right)
    {
        var cylinders = new List<double[]>();
        var shoulders = new List<double>();
        var blends = new List<double[]>();
        foreach (IFace2 face in (Array)body.GetFaces())
        {
            var surface = (ISurface)face.GetSurface();
            if (surface.IsPlane())
            {
                var p = (double[])surface.PlaneParams;
                if (Math.Abs(Math.Abs(p[0]) - 1) < Tol) shoulders.Add(p[3]);
            }
            if (surface.IsTorus())
            {
                var t = (double[])surface.TorusParams;
                if (Math.Abs(Math.Abs(t[3]) - 1) < Tol && Math.Abs(t[1]) < Tol && Math.Abs(t[2]) < Tol)
                {
                    blends.Add(t);
                }
            }
            if (surface.IsCylinder())
            {
                var c = (double[])surface.CylinderParams;
                if (Math.Abs(Math.Abs(c[3]) - 1) >= Tol || Math.Abs(c[1]) >= Tol || Math.Abs(c[2]) >= Tol) continue;
                var bounds = (double[])face.GetBox();
                cylinders.Add(new[] { bounds[0], bounds[3], c[6] });
            }
        }
        var readings = new List<object>();
        double start = left;
        for (int i = 2; i < profile.Length - 4; i += 4)
        {
            double targetEnd = profile[i + 2] * 0.001;
            bool last = i + 4 == profile.Length - 4;
            double end = last ? right : shoulders.Find(x => Math.Abs(x - targetEnd) < Tol);
            string endSource = last ? "body_end" : "shoulder_plane";
            if (!last && end == 0)
            {
                double nextMiddle = (targetEnd + profile[i + 6] * 0.001) / 2;
                double currentMiddle = (start + targetEnd) / 2;
                foreach (var t in blends)
                {
                    if (Math.Abs(t[0] - targetEnd) > t[7] + Tol) continue;
                    double rLeft = RadiusAt(cylinders, currentMiddle);
                    double rRight = RadiusAt(cylinders, nextMiddle);
                    double radicand = t[7] * t[7] - Math.Pow(t[6] - Math.Max(rLeft, rRight), 2);
                    if (radicand < 0) continue;
                    double candidate = t[0] + Math.Sign(rRight - rLeft) * Math.Sqrt(radicand);
                    if (Math.Abs(candidate - targetEnd) < Tol) { end = candidate; break; }
                }
                endSource = "torus_virtual_shoulder";
            }
            Require(end > start && Math.Abs(end - targetEnd) < Tol, "Missing axial shoulder geometry at " + targetEnd + "; planes: " + String.Join(",", shoulders));
            Require(Math.Abs(start - profile[i] * 0.001) < Tol, "Shaft segment start differs.");
            double middle = (start + end) / 2;
            double diameter = 0;
            foreach (var cylinder in cylinders)
                if (middle >= cylinder[0] && middle <= cylinder[1]) diameter = Math.Max(diameter, cylinder[2] * 2000);
            Require(diameter > 0 && Math.Abs(diameter - 2 * profile[i + 1]) < Tol * 1000, "Shaft segment diameter differs.");
            readings.Add(new { start_x_mm = start * 1000, end_x_mm = end * 1000,
                length_mm = (end - start) * 1000, diameter_mm = diameter, end_source = endSource });
            start = end;
        }
        return readings;
    }

    private static void HideReferencePlanes(IModelDoc2 doc)
    {
        doc.ClearSelection2(true);
        for (IFeature f = doc.FirstFeature() as IFeature; f != null; f = f.GetNextFeature() as IFeature)
            if (f.GetTypeName2() == "RefPlane")
                Require(f.Select2(true, 0), "Cannot select reference plane for hiding.");
        doc.BlankRefGeom();
        doc.ClearSelection2(true);
    }

    public static object Run(double[] profile, double[][] slots, double[][] fillets, double[][] chamfers, string[] threads, double[][] holes, string output, string template, TextWriter log, bool capture)
    {
        return SteppedShaft.RunWithFeatures<object>(profile, output, template, log,
            doc => {
                for (int i = 0; i < slots.Length; i++) AddSlot(doc, slots[i], i + 1);
                AddFinishes(doc, fillets, chamfers);
                for(int j=0;j<holes.Length;j++) AddHole(doc,threads[j],holes[j],HoleName(threads,j));
                HideReferencePlanes(doc);
            },
            (doc, revision, path) => {
                Require(doc.ForceRebuild3(false), "Rebuild after reopen failed.");
                var bodies = (Array)((IPartDoc)doc).GetBodies2((int)swBodyType_e.swSolidBody, false);
                Require(bodies != null && bodies.Length == 1, "Expected one body.");
                var body = (IBody2)bodies.GetValue(0);
                double xMax, y, z, xMin = 0;
                Require(body.GetExtremePoint(1, 0, 0, out xMax, out y, out z) &&
                    body.GetExtremePoint(-1, 0, 0, out xMin, out y, out z), "Could not read shaft ends.");
                double yMin, yMax, zLow, zHigh, unused;
                Require(body.GetExtremePoint(0, -1, 0, out unused, out yMin, out unused), "Missing -Y");
                Require(body.GetExtremePoint(0, 1, 0, out unused, out yMax, out unused), "Missing +Y");
                Require(body.GetExtremePoint(0, 0, -1, out unused, out unused, out zLow), "Missing -Z");
                Require(body.GetExtremePoint(0, 0, 1, out unused, out unused, out zHigh), "Missing +Z");
                double maxRadius = 0;
                for (int j = 3; j < profile.Length - 4; j += 4)
                    maxRadius = Math.Max(maxRadius, profile[j] / 1000);
                Require(Math.Abs(zHigh - maxRadius) < Tol && Math.Abs(zLow + maxRadius) < Tol &&
                    Math.Abs(yMin + maxRadius) < Tol && Math.Abs(yMax - maxRadius) < Tol, "Unexpected radial bounds");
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
                int count = 0, slotCount = 0, holeCount = 0;
                for (var f = doc.FirstFeature() as IFeature; f != null; f = f.GetNextFeature() as IFeature)
                {
                    bool warn;
                    int code = f.GetErrorCode2(out warn);
                    Require(code == 0, "Feature error " + f.Name + ": " + code);
                    for (var child = f.GetFirstSubFeature() as IFeature; child != null; child = child.GetNextSubFeature() as IFeature)
                    {
                        Require(child.GetErrorCode2(out warn) == 0, "Subfeature error " + child.Name);
                        count++;
                    }
                    count++;
                    if (f.Name.StartsWith("ShaftKeyway-")) slotCount++;
                    if (f.Name.StartsWith("ShaftTappedHole") || f.Name.StartsWith("ShaftPinHole")) holeCount++;
                }
                Require(count > 0 && slotCount == slots.Length && holeCount == holes.Length, "Feature count mismatch");
                log.WriteLine("Tree checked={0} errors=0 slots={1} holes={2}", count, slotCount, holeCount);
                var finishes = ReadFinishes(doc, fillets, chamfers);
                var holeReadings = ReadHoles(doc, threads, holes);
                if (capture) Capture(doc, Path.GetDirectoryName(output));
                var mass = (IMassProperty2)doc.Extension.CreateMassProperty2();
                Require(mass != null, "No mass properties after reopening.");
                mass.UseSystemUnits = true;
                mass.AccuracyLevel = (int)swMassPropertyAccuracyLevel_e.swMassPropertyAccuracyLevel_Higher;
                int status;
                var mp = (double[])doc.Extension.GetMassProperties2(2, out status, false);
                Require(status == 0 && mp != null && mp[3] > 0, "High accuracy volume unavailable");
                log.WriteLine("GetMassProperties2 accuracy=2 status={0} volume_mm3={1:R}", status, mp[3]*1e9);
                return new { segments = ReadEnvelope(body, profile, xMin, xMax),
                    envelope_mm = new[] { xMin*1000, yMin*1000, zLow*1000, xMax*1000, yMax*1000, zHigh*1000 },
                    feature_count = count, feature_errors = 0,
                    high_accuracy_volume_mm3 = mp[3] * 1e9, volume_mm3 = mass.Volume * 1e9, body_count = bodies.Length, total_length_mm = (xMax - xMin) * 1000,
                    revision, rebuild_passed = true, keyways = readings, finishes, holes = holeReadings };
            });
    }
}
