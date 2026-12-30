using System;
using System.IO;
using System.Globalization;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

// SolidWorks API coordinates are in sheet metres. Log millimetres, lower-left origin.
public static class DrawingLayout
{
    public static ISldWorks Application()
    {
        var app = AppDomain.CurrentDomain.GetData("DrawingOwnedSolidWorks") as ISldWorks;
        if (app == null) throw new InvalidOperationException("No verified SolidWorks session. Use run-stage.ps1.");
        return app;
    }

    public static void Show() { Application().Visible = true; }

    static string Mm(params double[] coords)
    {
        return String.Join(",", Array.ConvertAll(coords, x => (x * 1000).ToString("F4", CultureInfo.InvariantCulture)));
    }

    public static Dictionary<string,double[]> Snapshot(IDrawingDoc drawing, TextWriter log, string when)
    {
        var pos = new Dictionary<string,double[]>();
        var sheet = (IView)drawing.GetFirstView();
        for (var v = (IView)sheet.GetNextView(); v != null; v = (IView)v.GetNextView())
        {
            var p = (double[])v.Position;
            pos.Add(v.Name, p);
            log.WriteLine("VIEW {0} {1} xy_mm={2} outline_mm={3}", when, v.Name, Mm(p), Mm((double[])v.GetOutline()));
        }
        log.WriteLine("VIEW {0} count={1}", when, pos.Count);
        log.Flush();
        return pos;
    }

    public static void Compare(IDrawingDoc drawing, TextWriter log, Dictionary<string,double[]> before, bool fixedViews = false)
    {
        var after = Snapshot(drawing, log, "AFTER");
        bool moved = false;
        foreach (var pair in before)
        {
            double[] now;
            if (!after.TryGetValue(pair.Key, out now)) throw new InvalidOperationException("Missing view " + pair.Key);
            double dx = now[0] - pair.Value[0], dy = now[1] - pair.Value[1];
            if (Math.Abs(dx) > 1e-7 || Math.Abs(dy) > 1e-7)
            {
                moved = true;
                log.WriteLine("VIEW MOVED {0} delta_mm={1}", pair.Key, Mm(dx,dy));
            }
        }
        if (fixedViews && moved) throw new InvalidOperationException("Unexpected view movement. See VIEW MOVED.");
    }

    internal sealed class Bounds
    {
        public double Left = Double.PositiveInfinity, Bottom = Double.PositiveInfinity;
        public double Right = Double.NegativeInfinity, Top = Double.NegativeInfinity;
        public void Include(double x, double y)
        {
            if (Double.IsInfinity(x) || Double.IsNaN(x) || Double.IsInfinity(y) || Double.IsNaN(y))
                throw new InvalidDataException("Nonfinite coordinate");
            Left = Math.Min(Left,x); Bottom = Math.Min(Bottom,y);
            Right = Math.Max(Right,x); Top = Math.Max(Top,y);
        }
        public void Point(double[] a, int index)
        {
            Include(a[index], a[index+1]);
        }
        public override string ToString() { return Mm(Left,Bottom,Right,Top); }
    }

    // GB landscape sheet format: 25 mm binding margin, 10 mm other margins
    // on A0-A2 (5 on smaller sheets); title block 180 x 56 mm at bottom right.
    public static string CheckBox(double width, double height, double x0, double y0, double x1, double y1)
    {
        var b = new Bounds();
        b.Include(x0,y0); b.Include(x1,y1); b.Include(width,height);
        if (x1 <= x0 || y1 <= y0 || height <= 0 || width <= 0) return "INVALID_BOX";
        double margin = Math.Max(width,height) >= 0.59 ? 0.010 : 0.005;
        bool outside = x0 < 0.025 || x1 > width-margin || y0 < margin || y1 > height-margin;
        bool title = x1 > width-margin-0.180 && y0 < margin+0.056 && x0 < width-margin && y1 > margin;
        return outside ? (title ? "OUTSIDE_FRAME+TITLE_BLOCK" : "OUTSIDE_FRAME") : title ? "TITLE_BLOCK" : "OK";
    }

    internal static void TextBox(Bounds b, IDisplayData d, int i)
    {
        var p = (double[])d.GetTextPositionAtIndex(i);
        double w = d.GetTextInBoxWidthAtIndex(i);
        double h = Math.Max(d.GetTextHeightAtIndex(i),d.GetTextInBoxHeightAtIndex(i));
        if (!(w > 0 && h > 0))
        {
            if (String.IsNullOrWhiteSpace(d.GetTextAtIndex(i))) return;
            throw new InvalidDataException("No text extents: " + d.GetTextAtIndex(i));
        }
        double x = 0, y = 0;
        switch ((swTextPosition_e)d.GetTextRefPositionAtIndex(i))
        {
            case swTextPosition_e.swLOWER_LEFT: break;
            case swTextPosition_e.swUPPER_LEFT: y = -h; break;
            case swTextPosition_e.swCENTER: x = -w/2; y = -h/2; break;
            case swTextPosition_e.swUPPER_RIGHT: x = -w; y = -h; break;
            case swTextPosition_e.swLOWER_RIGHT: x = -w; break;
            case swTextPosition_e.swUPPER_CENTER: x = -w/2; y = -h; break;
            default: throw new InvalidDataException("Unknown text reference");
        }
        double angle = d.GetTextAngleAtIndex(i), c = Math.Cos(angle), s = Math.Sin(angle);
        foreach (double u in new[]{x,x+w})
            foreach (double v in new[]{y,y+h})
                b.Include(p[0]+c*u-s*v,p[1]+s*u+c*v);
    }

    static Bounds Measure(IAnnotation a)
    {
        var b = new Bounds();
        var note = a.GetSpecificAnnotation() as INote;
        if (note != null)
        {
            var extent = (double[])note.GetExtent();
            b.Point(extent,0); b.Point(extent,3);
        }
        var d = a.GetDisplayData() as IDisplayData;
        if (d == null) throw new InvalidDataException("Missing display data");
        int n = d.GetLineCount();
        for (int i=0;i<n;i++)
        {
            var l = (double[])d.GetLineAtIndex3(i);
            b.Point(l,4); b.Point(l,7);
        }
        n = d.GetTextCount();
        for (int i=0;i<n;i++) TextBox(b,d,i);
        n = d.GetTriangleCount();
        for (int i=0;i<n;i++)
        {
            var t = (double[])d.GetTriangleAtIndex(i);
            b.Point(t,0); b.Point(t,3); b.Point(t,6);
        }
        n = d.GetArrowHeadCount();
        for (int i=0;i<n;i++)
        {
            var t = (double[])d.GetArrowHeadAtIndex2(i);
            b.Point(t,0);
            foreach (var w in new[]{-t[7]/2,t[7]/2})
                b.Include(t[0]+t[3]*t[6]-t[4]*w,t[1]+t[4]*t[6]+t[3]*w);
        }
        n = d.GetArcCount();
        for (int i=0;i<n;i++)
        {
            // Conservative full-circle envelope also covers arcs crossing angle zero.
            var t = (double[])d.GetArcAtIndex2(i);
            double dx=t[4]-t[10], dy=t[5]-t[11], r=Math.Sqrt(dx*dx+dy*dy);
            b.Include(t[10]-r,t[11]-r); b.Include(t[10]+r,t[11]+r);
        }
        n = d.GetPolygonCount();
        for (int i=0;i<n;i++)
        {
            var t = (double[])d.GetPolygonAtIndex(i);
            for (int j=0;j<(int)t[4];j++) b.Point(t,5+3*j);
        }
        n = d.GetPolyLineCount();
        for (int i=0;i<n;i++)
        {
            var t = (double[])d.GetPolylineAtIndex2(i);
            if (t.Length != 7+3*(int)t[6]) throw new InvalidDataException("Unsupported polyline");
            for (int j=0;j<(int)t[6];j++) b.Point(t,7+3*j);
        }
        if (d.GetEllipseCount()!=0 || d.GetParabolaCount()!=0) throw new InvalidDataException("Unsupported annotation curve");
        if (Double.IsInfinity(b.Left)) throw new InvalidDataException("Empty bounds");
        return b;
    }

    public static void Validate(IDrawingDoc drawing, TextWriter log)
    {
        if (drawing.GetSheetCount()!=1) throw new InvalidDataException("Single-sheet GB drawing required.");
        var sheet = drawing.IGetCurrentSheet();
        var props = (double[])sheet.GetProperties2();
        if ((sheet.GetTemplateName()??"").IndexOf("gb",StringComparison.OrdinalIgnoreCase)<0)
            throw new InvalidDataException("Unknown sheet format. Cannot infer GB border.");
        double w = props[5], h = props[6], m = Math.Max(w,h)>=0.59 ? 0.010 : 0.005;
        log.WriteLine("LAYOUT sheet_mm={0} frame_mm={1} title_mm={2}",Mm(w,h),Mm(0.025,m,w-m,h-m),Mm(w-m-0.180,m,w-m,m+0.056));
        var failures = new List<string>();
        int views=0, annotations=0, template=0;
        Action<string,Bounds> check = (name,b) => {
            var result = CheckBox(w,h,b.Left,b.Bottom,b.Right,b.Top);
            string line = result+" "+name+" box_mm="+b;
            log.WriteLine("LAYOUT "+line);
            if (result!="OK") failures.Add(line);
        };
        var first = (IView)drawing.GetFirstView();
        for (var v=first;v!=null;v=(IView)v.GetNextView())
        {
            var name = v.Name;
            if (v != first)
            {
                var o = (double[])v.GetOutline();
                var box = new Bounds();
                box.Point(o,0); box.Point(o,2);
                check("VIEW "+name,box);
                views++;
            }
            for (var a=v.GetFirstAnnotation3();a!=null;a=a.GetNext3())
            {
                // Exclude only sheet-format entities, never arbitrary notes in the title zone.
                if (a.OwnerType==(int)swAnnotationOwner_e.swAnnotationOwner_DrawingTemplate) { template++; continue; }
                var type = (swAnnotationType_e)a.GetType();
                if (type!=swAnnotationType_e.swNote && type!=swAnnotationType_e.swDisplayDimension &&
                    type!=swAnnotationType_e.swGTol && type!=swAnnotationType_e.swDatumTag && type!=swAnnotationType_e.swSFSymbol) continue;
                string label = name+"/"+type+"/"+a.GetName();
                try
                {
                    var datum = a.GetSpecificAnnotation() as IDatumTag;
                    if (datum!=null) label += "/"+datum.GetTextAtIndex(0);
                    check(label,Measure(a));
                    annotations++;
                }
                catch (Exception ex)
                {
                    string failure = "UNMEASURED "+label+" "+ex.Message;
                    failures.Add(failure); log.WriteLine("LAYOUT "+failure);
                }
            }
        }
        if (views==0) failures.Add("No drawing views");
        log.WriteLine("LAYOUT views={0} annotations={1} format_entities={2} failures={3}",views,annotations,template,failures.Count);
        log.Flush();
        if (failures.Count>0) throw new InvalidDataException("Drawing layout rejected before export:\n"+String.Join("\n",failures));
    }
}
