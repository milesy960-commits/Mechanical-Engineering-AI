using System;
using System.IO;
using System.Collections.Generic;
using System.Globalization;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
using Box = DrawingLayout.Bounds;

// Native drawing display geometry in sheet metres. Never infer a line from its text position.
public sealed class AnnotationGeometry
{
    const double Eps=0.000001;   // 1 micrometre for coincident endpoints
    const double DatumLimit=0.001;
    const double SymLimit=0.00005;
    readonly TextWriter log;
    readonly Dictionary<string,string> datumDims,fitCodes;
    readonly HashSet<string> seen=new HashSet<string>();
    readonly HashSet<string> widths=new HashSet<string>();
    readonly HashSet<string> aligned=new HashSet<string>();
    int failures;
    AnnotationGeometry(string path, TextWriter writer)
    {
        log=writer;
        config=path;
        plan=LeaderPlan.Load(path);
        datumDims=DrawingParameterConfig.DatumDimensions(path);
        fitCodes=DrawingParameterConfig.FitCodes(path);
    }
    static string Mm(params double[] values)
    {
        return String.Join(",", Array.ConvertAll(values,z=>(z*1000).ToString("F4",CultureInfo.InvariantCulture)));
    }
    static void Need(bool ok,string msg)
    {
        if(!ok) throw new InvalidDataException(msg);
    }
    void Check(bool ok,string msg)
    {
        log.WriteLine("GEOMETRY "+(ok?"PASS ":"FAIL ")+msg);
        if(!ok) failures++;
    }
    static Dictionary<string,IAnnotation> Dimensions(IView view)
    {
        var dims=new Dictionary<string,IAnnotation>();
        for(var d=view.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
        {
            var a=(IAnnotation)d.GetAnnotation();
            dims.Add(a.GetName(),a);
        }
        return dims;
    }
    sealed class Vertical
    {
        public readonly double X, Low, High;
        public Vertical(IAnnotation dim)
        {
            var data=(IDisplayData)dim.GetDisplayData();
            Need(data.GetArrowHeadCount()==2,"Expected two arrows on "+dim.GetName());
            var p=(double[])data.GetArrowHeadAtIndex2(0);
            var q=(double[])data.GetArrowHeadAtIndex2(1);
            X=(p[0]+q[0])/2; Low=Math.Min(p[1],q[1]); High=Math.Max(p[1],q[1]);
            Need(Math.Abs(p[0]-q[0])<Eps && High-Low>Eps,"Nonvertical dimension "+dim.GetName());
        }
    }

    // SW 2023 GetSectionLineInfo2, single straight cuts. Arrow tips are in sheet space.
    static List<double> CutStations(IView view)
    {
        var result=new List<double>();
        var data=view.GetSectionLineInfo2() as double[];
        if(data==null || data.Length==0) return result;
        Need(data.Length==1+34*(int)data[0],"Unsupported section line data.");
        for(int i=1;i<data.Length;i+=34)
        {
            Need(data[i+1]==1 && Math.Abs(data[i+12]-data[i+21])<Eps,"Expected straight vertical cuts.");
            result.Add(data[i+12]);
        }
        return result;
    }

    // Keep vertical diameter text clear of the nearest keyway lip and outer generator.
    // Measure all displayed parts and place the stack outside if the band is too narrow.
    double DiameterText(IAnnotation dim,Vertical line,double x,List<Stroke> contour,TextWriter log,bool verify,bool datumAbove)
    {
        var data=(IDisplayData)dim.GetDisplayData();
        double blank=0, low=Double.PositiveInfinity, high=Double.NegativeInfinity;
        for(int i=0;i<data.GetTextCount();i++)
        {
            string text=data.GetTextAtIndex(i)??"";
            double length=data.GetTextInBoxWidthAtIndex(i);
            if(String.IsNullOrWhiteSpace(text))
            {
                if(text.Length>0 && length>0) blank=length/text.Length;
                continue;
            }
            Need(Math.Abs(Math.Sin(data.GetTextAngleAtIndex(i))-1)<Eps,"Expected vertical diameter text.");
            double start=((double[])data.GetTextPositionAtIndex(i))[1];
            low=Math.Min(low,start);
            high=Math.Max(high,start+length-(Char.IsWhiteSpace(text[text.Length-1])?blank:0));
        }
        Need(low<high,"No diameter text "+dim.GetName());
        double lip=(line.High+line.Low)/2;
        foreach(var s in contour)
        {
            if(x<Math.Min(s.X,s.U) || x>Math.Max(s.X,s.U) || Math.Abs(s.U-s.X)<Eps) continue;
            double y=s.Y+(s.V-s.Y)*(x-s.X)/(s.U-s.X);
            if(y<line.High-Eps) lip=Math.Max(lip,y);
        }
        double gap=Math.Min(low-lip,line.High-high);
        // Parenthesis arcs are not returned in the text runs. Reserve 1.5 mm
        // at each end of a stacked fit, opposite the corresponding datum.
        if(high-low+0.003>line.High-lip)
        {
            double clearance=datumAbove?line.Low-high:low-line.High;
            log.WriteLine("GB OUTSIDE "+dim.GetName()+" gap="+Mm(clearance));
            if(verify) Check(clearance>=0.0015,"DIAMETER_TEXT "+dim.GetName()+" outside gap_mm="+Mm(clearance));
            return datumAbove?clearance-0.0035:0.004-clearance;
        }
        // Preserve text already clear of the slot, outer line and datum triangle.
        double shift=gap>=0 && high+blank<=line.High ? 0 : (line.High+lip-low-high)/2;
        log.WriteLine("GEOMETRY DIAMETER_TEXT "+dim.GetName()+" band_mm="+Mm(lip,line.High)+
            " span_mm="+Mm(low,high)+" gap_mm="+Mm(gap)+" shift_mm="+Mm(shift));
        if(verify) Check(gap>=-Eps,"DIAMETER_TEXT "+dim.GetName()+" gap_mm="+Mm(gap));
        return shift;
    }

    public static void PlaceDatumsAndFinish(IView view,string path,TextWriter log)
    {
        var cuts=CutStations(view);
        var dims=Dimensions(view);
        var layout=new AnnotationGeometry(path,log);
        // Only slot lips are needed for preliminary text placement. Both validation
        // passes still use fresh native polylines after the rebuild.
        var transform=(double[])view.ModelToViewTransform.ArrayData;
        double k=view.ScaleDecimal/1000;
        foreach(var slot in layout.plan.Slots)
        {
            double y=transform[10]+slot.width_mm*k/2;
            layout.lines.Add(new Stroke("lip",transform[9]+slot.start_x_mm*k,y,transform[9]+slot.end_x_mm*k,y));
        }
        var map=layout.datumDims;
        var ids=layout.plan.Identify(view,true);
        var bore=DrawingParameterConfig.ReadBore(path,view,log);
        for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
        {
            var obj=a.GetSpecificAnnotation();
            var tag=obj as IDatumTag;
            if(tag!=null)
            {
                string letter=tag.GetTextAtIndex(0);
                var dim=dims[map[letter]];
                var line=new Vertical(dim);
                var triangle=(double[])((IDisplayData)a.GetDisplayData()).GetTriangleAtIndex(0);
                bool up=triangle[1]>(line.High+line.Low)/2;
                var p=(double[])dim.GetPosition();
                double x=line.X;
                foreach(double cut in cuts) if(Math.Abs(x-cut)<0.006) x=cut+0.015;
                double y=p[1]+layout.DiameterText(dim,line,x,layout.lines,log,false,up);
                // Reserve room for both the section arrow and stacked deviations.
                if(y<line.Low)
                {
                    // Use the open strip near the right end of the slot, beyond
                    // the lower frame. Keep clear of its axial witness line.
                    foreach(var slot in layout.plan.Slots)
                    {
                        double end=transform[9]+slot.end_x_mm*k;
                        if(x>transform[9]+slot.start_x_mm*k && x<end) x=end-0.012;
                    }
                }
                if(y>line.High)
                    foreach(double station in cuts)
                        if(x>=station && x-station<0.022) x=station-0.024;
                // Reserve the shoulder finish shelf on the outboard bearing.
                foreach(var t in layout.plan.targets)
                    if(t.kind=="face" && t.symbol=="Ra" && layout.plan.Outside(t)>0 &&
                       map[letter]=="D"+(t.segment+1))
                        x=layout.plan.Project(view,t).X+0.031;
                if(bore!=null && map[letter]=="D1") x=ClearanceX(view,bore)+0.002;
                Need(dim.SetPosition2(x,y,0),"Cannot place "+map[letter]);
                line=new Vertical(dim);
                double outside=up?line.High+0.009:line.Low-0.009;
                Need(a.SetPosition2(line.X,outside,0),"Cannot place datum "+letter);
                log.WriteLine("POSITION datum {0} dimension {1} target_mm={2}",letter,map[letter],Mm(line.X,outside));
            }
            var sf=obj as ISFSymbol;
            if(sf==null) continue;
            var target=ids[a.GetName()];
            var span=layout.plan.Project(view,target);
            if(target.kind=="face")
            {
                int normal=layout.plan.Outside(target);
                double dx=normal>0?0.009:(target.side>0?-0.017:-0.031);
                double dy=normal>0?0.003:(target.side>0?0.014:-0.009);
                Need(a.SetPosition2(span.X+dx,span.Y+dy,0),"Cannot place shoulder finish.");
                continue;
            }
            if(target.kind!="cylinder") continue;
            var at=(double[])a.GetPosition();
            if(at[0]+0.019>span.Hi+0.004 && at[0]>span.X-0.006)
            {
                at[0]=span.Hi-0.014;
                Need(a.SetPosition2(at[0],at[1],0),"Cannot clear outer witness.");
            }
            foreach(double cut in cuts)
            {
                if(Math.Abs(at[0]-cut)>0.019) continue;
                // The section letters sit to the left of the cut.
                var x=cut+(at[0]<cut-0.012 ? -0.028 : 0.020);
                Need(a.SetPosition2(x,at[1]-0.003,0),"Cannot clear the cutting-plane label.");
                break;
            }
        }
    }

    void Datum(IAnnotation a,IDatumTag tag,IDisplayData data,Dictionary<string,IAnnotation> dims)
    {
        string label=tag.GetTextAtIndex(0);
        Need(seen.Add(label) && datumDims.ContainsKey(label),"Unexpected or duplicate datum "+label);
        string name=datumDims[label];
        var dim=new Vertical(dims[name]);
        Need(data.GetTriangleCount()==1,"Missing native triangle "+label);
        var t=(double[])data.GetTriangleAtIndex(0);
        double x=(t[0]+t[3])/2, y=(t[1]+t[4])/2;
        double dx=Math.Abs(x-dim.X);
        bool up=y>(dim.Low+dim.High)/2;
        double sign=up?1:-1, edge=up?dim.High:dim.Low;
        bool outside=Math.Abs(t[1]-edge)<Eps && Math.Abs(t[4]-edge)<Eps && sign*(t[7]-edge)>Eps;
        bool connector=false;
        for(int i=0;i<data.GetLineCount();i++)
        {
            var l=(double[])data.GetLineAtIndex3(i);
            outside &= sign*(l[5]-edge)>=-Eps && sign*(l[8]-edge)>=-Eps;
            if(Math.Abs(l[4]-x)<Eps && Math.Abs(l[7]-x)<Eps &&
                Math.Min(Math.Abs(l[5]-edge),Math.Abs(l[8]-edge))<Eps &&
                Math.Max(sign*(l[5]-edge),sign*(l[8]-edge))>sign*(t[7]-edge)) connector=true;
        }
        var refs=a.GetAttachedEntities3() as Array;
        bool attached=!a.IsDangling() && refs!=null && refs.Length==1 &&
            (refs.GetValue(0) is ISilhouetteEdge || refs.GetValue(0) is IEdge);
        DiameterText(dims[name],dim,dim.X,shaft,log,true,up);
        Check(dx<=DatumLimit && Math.Abs(t[6]-x)<Eps && attached && outside && connector,
            "DATUM "+label+" "+name+" line_x_mm="+Mm(dim.X)+" base_mm="+Mm(x,y)+" dx_mm="+Mm(dx)+
            " outside="+outside+" connector="+connector+" attached="+attached);
    }

    void Symmetry(IAnnotation a,IDisplayData data,Dictionary<string,IAnnotation> dims)
    {
        string name=null;
        foreach(string key in dims.Keys) if(key.StartsWith("KeyWidth",StringComparison.Ordinal))
        {
            Need(name==null,"Ambiguous slot-width dimension."); name=key;
        }
        Need(name!=null && aligned.Add(name),"Missing width or duplicate symmetry.");
        var dim=new Vertical(dims[name]);
        Need(a.GetLeaderCount()==1 && data.GetArrowHeadCount()==1,"Missing symmetry arrow for "+name);
        var head=(double[])data.GetArrowHeadAtIndex2(0);
        var pts=(double[])a.GetLeaderPointsAtIndex(0);
        Need(pts!=null && pts.Length>=6 && pts.Length%3==0,"Missing leader points for "+name);
        double dx=Math.Abs(head[0]-dim.X);
        bool up=head[1]>(dim.High+dim.Low)/2;
        double edge=up?dim.High:dim.Low, sign=up?1:-1;
        bool external=sign*(head[1]-edge)>=-Eps && sign*(pts[1]-head[1])>Eps;
        for(int i=0;i<pts.Length;i+=3)
        {
            dx=Math.Max(dx,Math.Abs(pts[i]-dim.X));
            external &= sign*(pts[i+1]-edge)>=-Eps;
        }
        bool attached=!a.IsDangling() && a.GetAttachedEntityCount3()>0;
        Check(dx<=SymLimit && Math.Abs(head[1]-edge)<=SymLimit && external && attached,
            "SYMMETRY "+name+" line_x_mm="+Mm(dim.X)+" head_mm="+Mm(head[0],head[1])+
            " elbow_mm="+Mm(pts[0],pts[1])+" max_dx_mm="+Mm(dx)+" attached="+attached);
    }

    sealed class Mark
    {
        public readonly string Name;
        public readonly Box Body;
        public Mark(string name,Box b) { Name=name; Body=b; }
    }
    sealed class Stroke
    {
        public string Name;
        public double X,Y,U,V;
        public Stroke(string name,double x,double y,double u,double v)
        {
            Name=name; X=x; Y=y; U=u; V=v;
        }
        public bool Same(Stroke p)
        {
            return Math.Abs(X-p.X)<Eps && Math.Abs(Y-p.Y)<Eps && Math.Abs(U-p.U)<Eps && Math.Abs(V-p.V)<Eps ||
                Math.Abs(X-p.U)<Eps && Math.Abs(Y-p.V)<Eps && Math.Abs(U-p.X)<Eps && Math.Abs(V-p.Y)<Eps;
        }
        // Intersect the parameter intervals inside both axes, excluding tangency.
        static bool Clip(double p,double delta,double min,double max,ref double lo,ref double hi)
        {
            if(Math.Abs(delta)<1e-12) return p>min && p<max;
            double a=(min-p)/delta, b=(max-p)/delta;
            lo=Math.Max(lo,Math.Min(a,b)); hi=Math.Min(hi,Math.Max(a,b));
            return lo<hi;
        }
        double Side(double x,double y) { return (U-X)*(y-Y)-(V-Y)*(x-X); }
        public bool Crosses(Stroke other)
        {
            return Side(other.X,other.Y)*Side(other.U,other.V)<0 &&
                   other.Side(X,Y)*other.Side(U,V)<0;
        }
        // Paper-space guard for plotted strokes. Allow extra sampling
        // error on chords (section circles are returned as polylines).
        public double PrintMargin { get { return 0.00045+ChordError; } }
        public double ChordError;
        public bool Hits(Box b,double pad=0)
        {
            double lo=0, hi=1;
            return Clip(X,U-X,b.Left+Eps-pad,b.Right-Eps+pad,ref lo,ref hi) &&
                   Clip(Y,V-Y,b.Bottom+Eps-pad,b.Top-Eps+pad,ref lo,ref hi);
        }
    }
    readonly List<Mark> marks=new List<Mark>();
    readonly List<Mark> fixedText=new List<Mark>();
    readonly List<Stroke> lines=new List<Stroke>();
    readonly List<Stroke> leaders=new List<Stroke>();

    void Contour(IView view)
    {
        // Give temporary COM wrappers from the rebuild a chance to drain before
        // marshalling the first view. Never reuse geometry from a previous pass.
        if(view.Name==shaftView)
        {
            log.WriteLine("{0:o} BEFORE contour cleanup",DateTimeOffset.Now);
            GC.Collect();
            GC.WaitForPendingFinalizers();
            log.WriteLine("{0:o} AFTER contour cleanup",DateTimeOffset.Now);
        }
        // Each run has a curve descriptor, six line properties, then N view-local XYZ triples.
        // The COM array can have zero padding. Count runs, not associated entities (detail clips split edges).
        object raw;
        log.WriteLine("{0:o} BEFORE GetPolylines7 {1}",DateTimeOffset.Now,view.Name);
        view.GetPolylines7(1,out raw);
        log.WriteLine("{0:o} AFTER GetPolylines7 {1}",DateTimeOffset.Now,view.Name);
        var points=raw as double[];
        var o=(double[])view.Position;
        double k=view.ScaleDecimal;
        Need(points!=null && k>0,"No visible geometry for "+view.Name);
        int start=lines.Count;
        for(int i=0;i<points.Length;)
        {
            int header=i+8+(i+1<points.Length?(int)points[i+1]:0);
            if(header>=points.Length || points[header]==0)
            {
                for(;i<points.Length;i++) Need(points[i]==0,"Invalid polyline padding in "+view.Name);
                break;
            }
            int count=(int)points[header];
            Need(header>=i+8 && count>0 && header+1+3*count<=points.Length,"Bad contour in "+view.Name);
            i=header+1;
            for(int j=1;j<count;j++)
            {
                int n=i+3*j;
                lines.Add(new Stroke("CONTOUR "+view.Name,o[0]+k*points[n-3],o[1]+k*points[n-2],
                    o[0]+k*points[n],o[1]+k*points[n+1]));
                if(count>=3)
                {
                    int m=j>1?n-6:n+3;
                    double ax=points[n]-points[n-3], ay=points[n+1]-points[n-2];
                    double bx=points[m]-points[n-3], by=points[m+1]-points[n-2];
                    double cross=Math.Abs(ax*by-ay*bx);
                    if(cross>1e-15)
                    {
                        double half2=(ax*ax+ay*ay)/4;
                        double radius=Math.Sqrt(half2*(bx*bx+by*by)*((ax-bx)*(ax-bx)+(ay-by)*(ay-by)))/cross;
                        lines[lines.Count-1].ChordError=k*(radius-Math.Sqrt(Math.Max(0,radius*radius-half2)));
                    }
                }
            }
            i+=3*count;
        }
        Need(lines.Count>start,"No contour segments for "+view.Name);
        log.WriteLine("GEOMETRY CONTOUR {0} segments={1} scale={2}",view.Name,lines.Count-start,k);
    }

    // A shaft frame can be completely inside the projected body without
    // crossing any single edge. Bound the visible main-view geometry in its X span.
    string shaftView;
    readonly List<Stroke> shaft=new List<Stroke>();
    readonly List<Stroke> connectors=new List<Stroke>();
    void FrameClearance(string name,Box b)
    {
        var section=new Box();
        foreach(var s in shaft)
        {
            double left=Math.Max(b.Left,Math.Min(s.X,s.U)), right=Math.Min(b.Right,Math.Max(s.X,s.U));
            if(left>right) continue;
            if(Math.Abs(s.X-s.U)<1e-12) { section.Include(s.X,s.Y); section.Include(s.U,s.V); continue; }
            double slope=(s.V-s.Y)/(s.U-s.X);
            section.Include(left,s.Y+(left-s.X)*slope);
            section.Include(right,s.Y+(right-s.X)*slope);
        }
        if(!Double.IsInfinity(section.Left))
        {
            double gap=Math.Max(section.Bottom-b.Top,b.Bottom-section.Top);
            Check(gap>=0,"SHAFT_CLEARANCE "+name+" gap_mm="+Mm(gap)+" envelope_mm="+section);
        }
    }

    void CutLabels(IView main)
    {
        var cuts=CutStations(main);
        var info=(double[])main.GetSectionLineInfo2();
        var display=(IDisplayData)main.GetDisplayData4();
        log.WriteLine("GEOMETRY CUTS stations_mm="+Mm(cuts.ToArray())+" texts="+display.GetTextCount());
        int n=0;
        for(int i=0;i<display.GetTextCount();i++)
        {
            string text=(display.GetTextAtIndex(i)??"").Trim();
            if(text.Length!=1 || !Char.IsLetter(text[0])) continue;
            var p=(double[])display.GetTextPositionAtIndex(i);
            for(int j=0;j<cuts.Count;j++)
            {
                int offset=34*j;
                if(Math.Abs(p[0]-cuts[j])>0.015 || Math.Min(Math.Abs(p[1]-info[offset+14]),
                    Math.Abs(p[1]-info[offset+23]))>0.006) continue;
                var b=new Box();
                // SW 2023 SP5 crashes inside GetTextInBoxWidthAtIndex on view-level
                // section letters. Use a conservative one-em cell at the native origin.
                double h=info[offset+34];
                Need(h>0,"Missing section text height.");
                b.Include(p[0],p[1]); b.Include(p[0]+h,p[1]+h);
                fixedText.Add(new Mark("CUT "+text,b));
                // GetSectionLineInfo2 gives nominal stations. Use plotted strokes
                // for actual extents including the vertical return at each end.
                int count=0;
                for(int q=0;q<display.GetLineCount();q++)
                {
                    var z=(double[])display.GetLineAtIndex3(q);
                    if(Math.Abs(z[4]-cuts[j])>Eps || Math.Abs(z[5]-p[1])>2*h) continue;
                    var edge=new Stroke("SECTION "+text,z[4],z[5],z[7],z[8]);
                    sectionEdges.Add(edge);
                    count++;
                    log.WriteLine("SECTION "+text+" mm="+Mm(edge.X,edge.Y,edge.U,edge.V));
                }
                Need(count>=2,"Incomplete section strokes "+text);
                // Positive-X cutting direction used by this series. Reserve four em for the arrow.
                for(int r=-1;r<=1;r++)
                    lines.Add(new Stroke("CUT ARROW "+text,cuts[j],p[1]+h*(0.5+r*0.25),
                        cuts[j]+4*h,p[1]+h*(0.5+r*0.25)));
                log.WriteLine("GEOMETRY CUT "+text+" box_mm="+b);
                n++;
            }
        }
        Check(n==2*cuts.Count,"CUT_LETTERS count="+n+" expected="+(2*cuts.Count));
    }

    static string Caption(IDisplayData d)
    {
        var parts=new List<string>();
        for(int i=0;i<d.GetTextCount();i++)
        {
            var part=(d.GetTextAtIndex(i)??"").Trim();
            if(part.Length>0) parts.Add(part);
        }
        var text=String.Join(" ",parts).Replace('\n',' ').Replace('\r',' ');
        return text.Substring(0,Math.Min(text.Length,48));
    }

    Dictionary<string,LeaderPlan.Target> targets;
    readonly LeaderPlan plan;
    readonly string config;
    readonly HashSet<string> measured=new HashSet<string>();
    readonly Dictionary<string,List<double[]>> tips=new Dictionary<string,List<double[]>>();

    // Resolve symbols by view and body position, independently of their leader tips.
    // Never choose the nearest segment to the measured tip (would hide swapped leaders).
    void Landing(IView v,IAnnotation a,IDisplayData data,string caption,Dictionary<string,IAnnotation> dims)
    {
        var view=v.Name;
        bool sym=!targets.ContainsKey(a.GetName());
        var name=view+"/"+a.GetName()+" "+caption;
        if(!tips.ContainsKey(view)) tips[view]=new List<double[]>();
        if(a.GetLeaderCount()!=1 || data.GetArrowHeadCount()!=1)
        {
            Check(false,"LANDING missing arrow "+name);
            return;
        }
        var h=(double[])data.GetArrowHeadAtIndex2(0);
        foreach(var prev in tips[view])
            if(Math.Abs(prev[0]-h[0])<=Eps && Math.Abs(prev[1]-h[1])<=Eps)
                Check(false,"COINCIDENT "+name+" mm="+Mm(h[0],h[1]));
        tips[view].Add(h);
        if(sym) return;
        foreach(var t in plan.targets)
        {
            if(measured.Contains(t.id) || (t.section==null?view!=shaftView:!plan.SectionMatches(view,t.section))) continue;
            if(targets[a.GetName()]!=t) continue;
            if(t.symbol=="Ra")
                Check(caption.Replace(" ","")=="Ra"+t.roughness,"GB_RA "+t.id+" display="+caption+" expected=Ra"+t.roughness);
            measured.Add(t.id);
            var b=plan.Project(v,t);
            if(t.kind=="floor")
            {
                double separation=Math.Abs(h[1]-(b.Lo+b.Hi)/2);
                Check(separation>0.001,"FLOOR_CENTER "+t.id+" distance_mm="+Mm(separation));
            }
            if(t.symbol=="Ra")
            {
                var pts=a.GetLeaderPointsAtIndex(0) as double[];
                Need(pts!=null && pts.Length>=6 && pts.Length%3==0,"Missing finish path "+name);
                int end=pts.Length-3;
                int tip=Math.Abs(pts[0]-h[0])+Math.Abs(pts[1]-h[1])<Eps?0:end;
                int near=tip==0?3:tip-3;
                int axis=b.Vertical?0:1;
                double clearance=(pts[near+axis]-h[axis])*plan.Outside(t);
                Check(Math.Abs(pts[tip]-h[0])+Math.Abs(pts[tip+1]-h[1])<Eps && clearance>Eps,
                    "RA_OUTSIDE "+t.id+" "+name+" signed_mm="+Mm(clearance));
            }
            if(t.symbol=="SRUN" || t.symbol=="CYL")
            {
                var p=a.GetLeaderPointsAtIndex(0) as double[];
                bool normal=false;
                if(p!=null && p.Length>=6)
                {
                    int last=p.Length-3;
                    int j=Math.Abs(p[0]-h[0])+Math.Abs(p[1]-h[1])<Eps?0:last;
                    int k=j==0?3:j-3;
                    int parallel=b.Vertical?1:0;
                    normal=Math.Abs(p[j]-h[0])+Math.Abs(p[j+1]-h[1])<Eps &&
                        Math.Abs(p[k+parallel]-p[j+parallel])<Eps &&
                        Math.Abs(p[k+1-parallel]-p[j+1-parallel])>Eps;
                }
                Check(normal,"GB_NORMAL "+t.id+" "+name);
            }
            if(t.kind=="cylinder")
            {
                var dim=new Vertical(dims["D"+t.segment]);
                Check(Math.Abs(h[0]-dim.X)>Eps,"DIAMETER_TIP "+t.id+" dx_mm="+Mm(h[0]-dim.X));
            }
            bool visible=false;
            foreach(var line in lines)
            {
                if(line.Name!="CONTOUR "+view) continue;
                double x=b.Vertical?line.Y:line.X, y=b.Vertical?line.X:line.Y;
                double u=b.Vertical?line.V:line.U, w=b.Vertical?line.U:line.V;
                double at=b.Vertical?h[1]:h[0];
                if(Math.Abs(y-b.Fixed)<=Eps && Math.Abs(w-b.Fixed)<=Eps && Math.Abs(x-u)>Eps &&
                   at>=Math.Min(x,u)-Eps && at<=Math.Max(x,u)+Eps) { visible=true; break; }
            }
            bool attached=!a.IsDangling() && a.GetAttachedEntityCount3()>0;
            Check(b.Contains(h[0],h[1]) && attached && visible,"LANDING "+t.id+" "+name+
                " tip_mm="+Mm(h[0],h[1])+(b.Vertical?" X_fixed_Y_range=":" Y_fixed_X_range=")+
                Mm(b.Fixed,b.Lo,b.Hi)+" visible="+visible+" attached="+attached);
            return;
        }
        Check(false,"LANDING unmapped "+name);
    }

    ITextFormat standard;
    void Read(IView v,IAnnotation a,Dictionary<string,IAnnotation> dims)
    {
        if(a.OwnerType==(int)swAnnotationOwner_e.swAnnotationOwner_DrawingTemplate) return;
        var obj=a.GetSpecificAnnotation();
        bool dim=obj is IDisplayDimension, note=obj is INote, surface=obj is ISFSymbol;
        var tag=obj as IDatumTag;
        if(!dim && !note && !surface && tag==null && !(obj is IGtol)) return;
        var data=(IDisplayData)a.GetDisplayData();
        Need(data!=null,"No display geometry for "+a.GetName());
        var id=v.Name+"/"+a.GetName();
        if(dim && a.GetName().StartsWith("KeyWidth",StringComparison.Ordinal)) widths.Add(a.GetName());
        if(tag!=null) Datum(a,tag,data,dims);
        string display=Caption(data).Replace(" ","");
        if(dim)
        {
            var fit=System.Text.RegularExpressions.Regex.Match(display,@"[a-zA-Z]\d+(?=\(|$)");
            string required;
            bool expectedFit=fitCodes.TryGetValue(a.GetName(),out required);
            if(expectedFit || fit.Success || ((IDisplayDimension)obj).GetDimension2(0).Tolerance.Type==(int)swTolType_e.swTolFITWITHTOL)
            {
                var dd=(IDisplayDimension)obj;
                var tol=dd.GetDimension2(0).Tolerance;
                string code=(tol.GetHoleFitValue()??"")+(tol.GetShaftFitValue()??"");
                log.WriteLine("FIT DATA "+code+" brackets="+dd.ShowTolParenthesis+"/"+tol.ShowParenthesis);
                int pos=display.IndexOf(code,StringComparison.Ordinal);
                Check(code.Length>0 && (!expectedFit || code==required) && pos>0 && pos+code.Length<display.Length &&
                      dd.ShowTolParenthesis && tol.Type==(int)swTolType_e.swTolFITWITHTOL,
                    "GB_FIT "+a.GetName()+" "+display);
            }
        }
        if(note && display.Length==3 && display[1]=='-')
            Check(!datumDims.ContainsKey(display.Substring(0,1)),"GB_SECTION "+id+" "+display);
        if(note && display.Contains(":") && v.Name.Contains(":"))
            Check(display.StartsWith("\u2160"),"GB_DETAIL "+id+" "+display);
        var label=dim?"DIM "+a.GetName():id+" "+Caption(data);
        if(dim)
        {
            var f=(ITextFormat)a.GetTextFormat(0);
            string sizes=label+" height_mm="+Mm(f.CharHeight)+" width="+f.WidthFactor+" expected="+Mm(standard.CharHeight)+"/"+standard.WidthFactor;
            log.WriteLine("FORMAT "+sizes);
            Check(Math.Abs(f.CharHeight-standard.CharHeight)<1e-8 && Math.Abs(f.WidthFactor-standard.WidthFactor)<1e-6,"DIM_FORMAT "+sizes);
        }
        if(obj is IGtol)
        {
            var xml=LeaderPlan.FrameXml((IGtol)obj);
            string symbol=LeaderPlan.Symbol(xml);
            bool symmetry=symbol=="SYMMETRY";
            if(symmetry) Symmetry(a,data,dims);
            string feature=symmetry?plan.SectionFeature(v):targets[a.GetName()].feature;
            string kind=symmetry?"symmetry":symbol=="CYL"?"cylindricity":
                targets[a.GetName()].kind=="face"?"axial_runout":"circular_runout";
            var specification=DrawingParameterConfig.FindTolerance(config,feature,kind);
            if(symbol=="SRUN")
                Check(!String.IsNullOrEmpty(specification.datum) && display.EndsWith(specification.datum) &&
                      !display.Contains("(") && !display.Contains(")"),"GB_DATUM "+id+" "+display);
            double expected=specification.value;
            double actual=LeaderPlan.Value(xml);
            Check(Math.Abs(actual-expected)<1e-9,"FRAME_VALUE "+feature+" "+kind+" "+actual.ToString("F3",CultureInfo.InvariantCulture));
        }

        if((surface && a.GetLeaderCount()>0) || obj is IGtol) Landing(v,a,data,label.Substring(id.Length+1).Trim(),dims);
        var local=new List<Stroke>();
        if(!dim)
        {
            for(int i=0;i<a.GetLeaderCount();i++)
            {
                var pts=a.GetLeaderPointsAtIndex(i) as double[];
                Need(pts!=null && pts.Length>=6 && pts.Length%3==0,"Cannot measure leader on "+id);
                for(int j=3;j<pts.Length;j+=3)
                    local.Add(new Stroke(label,pts[j-3],pts[j-2],pts[j],pts[j+1]));
            }
        }
        var body=new Box();
        // Measure native spacing from this dimension. A fit can straddle the
        // shaft generator only in its leading space, never in a glyph.
        double space=0;
        if(dim) for(int j=0;j<data.GetTextCount();j++)
        {
            string run=data.GetTextAtIndex(j);
            if(!String.IsNullOrEmpty(run) && String.IsNullOrWhiteSpace(run))
                space=data.GetTextInBoxWidthAtIndex(j)/run.Length;
        }
        for(int i=0;i<data.GetTextCount();i++)
        {
            if(String.IsNullOrWhiteSpace(data.GetTextAtIndex(i))) continue;
            var b=new Box(); DrawingLayout.TextBox(b,data,i);
            if(surface)
            {
                log.WriteLine("FINISH TEXT "+label+" box_mm="+b);
                foreach(var path in local)
                    if(path.Hits(b,path.PrintMargin))
                        Check(false,"FINISH_SELF_TEXT "+label+" box_mm="+b);
            }
            if(dim) {
                string run=data.GetTextAtIndex(i);
                double height=data.GetTextHeightAtIndex(i);
                Check(Math.Abs(height-standard.CharHeight)<1e-8,"DIM_HEIGHT "+label+" part="+run.Trim()+" mm="+Mm(height));
                if(space>0 && Char.IsWhiteSpace(run[0]) && Char.IsLetter(run.Trim()[0]) &&
                    Math.Abs(Math.Sin(data.GetTextAngleAtIndex(i))-1)<Eps && b.Top-b.Bottom>space)
                {
                    b.Bottom+=space;
                    if(Char.IsWhiteSpace(run[run.Length-1]) && b.Top-b.Bottom>space)
                        b.Top-=space;
                }
                fixedText.Add(new Mark(label+" part="+run.Trim(),b));
                log.WriteLine("TEXT "+label+" "+data.GetTextAtIndex(i)+" "+b+" pos="+Mm((double[])a.GetPosition()));
            }
            else { body.Include(b.Left,b.Bottom); body.Include(b.Right,b.Top); }
        }
        for(int i=0;i<data.GetLineCount();i++)
        {
            var p=(double[])data.GetLineAtIndex3(i);
            var stroke=new Stroke(label,p[4],p[5],p[7],p[8]);
            if(dim) { log.WriteLine("LINE "+label+" "+Mm(stroke.X,stroke.Y,stroke.U,stroke.V)); lines.Add(stroke); continue; }
            if(local.Exists(s=>s.Same(stroke))) continue;
            if(tag!=null && Math.Abs(p[4]-p[7])<Eps)
            {
                // IDatumTag does not expose the connector through GetLeaderPointsAtIndex.
                var t=(double[])data.GetTriangleAtIndex(0);
                if(Math.Abs(p[4]-t[6])<Eps) { local.Add(stroke); connectors.Add(stroke); continue; }
            }
            if(!note) { body.Point(p,4); body.Point(p,7); }
        }
        if(dim) return;
        Need(body.Left<body.Right && body.Bottom<body.Top,"Empty symbol or note "+label);
        if(obj is IGtol && v.Name==shaftView) FrameClearance(label,body);
        marks.Add(new Mark(label,body));
        if(surface || obj is IGtol) symbols.Add(new Mark(label,body));
        log.WriteLine("GEOMETRY BODY "+label+" box_mm="+body);
        if(tag!=null)
        {
            var t=(double[])data.GetTriangleAtIndex(0);
            var b=new Box(); b.Point(t,0); b.Point(t,3); b.Point(t,6);
            marks.Add(new Mark(label,b));
        }
        foreach(var lead in local)
        {
            if(obj is IGtol && v.Name==shaftView && lead.Hits(body))
                Check(false,"SELF_FRAME "+label+" segment_mm="+Mm(lead.X,lead.Y,lead.U,lead.V));
            foreach(var previous in leaders)
                if(previous.Name!=label && lead.Crosses(previous))
                {
                    Check(false,"LEADER_CROSS "+label+" WITH "+previous.Name);
                    if(surface && previous.Name.Contains(" Ra "))
                        Check(false,"FINISH_CROSS "+label+" WITH "+previous.Name);
                }
            log.WriteLine("GEOMETRY LEADER "+label+" segment_mm="+Mm(lead.X,lead.Y,lead.U,lead.V));
            leaders.Add(lead);
        }
    }

    static bool Overlap(Box a,Box b)
    {
        return Math.Min(a.Right,b.Right)-Math.Max(a.Left,b.Left)>Eps &&
               Math.Min(a.Top,b.Top)-Math.Max(a.Bottom,b.Bottom)>Eps;
    }

    readonly List<Stroke> sectionEdges=new List<Stroke>();
    readonly List<Mark> symbols=new List<Mark>();
    void Collisions()
    {
        foreach(var edge in sectionEdges)
        {
            foreach(var symbol in symbols)
                if(edge.Hits(symbol.Body,edge.PrintMargin))
                    Check(false,"CUT_CONTACT "+edge.Name+" WITH "+symbol.Name);
            foreach(var text in fixedText)
                if(text.Name.StartsWith("DIM ") && edge.Hits(text.Body,edge.PrintMargin))
                    Check(false,"CUT_CONTACT "+edge.Name+" WITH "+text.Name);
        }
        foreach(var text in fixedText)
            if(text.Name.StartsWith("DIM "))
                foreach(var line in lines)
                    if(line.Name.StartsWith("CONTOUR ") && line.Hits(text.Body,line.PrintMargin))
                        Check(false,"DIM_CONTOUR "+text.Name+" "+text.Body+" WITH "+line.Name+" "+Mm(line.X,line.Y,line.U,line.V));
                    else if(line.Name.StartsWith("DIM ") && line.Hits(text.Body))
                        Check(false,"DIM_TEXT "+text.Name+" "+text.Body+" WITH "+line.Name+" "+Mm(line.X,line.Y,line.U,line.V));
        foreach(var text in fixedText)
            if(text.Name.StartsWith("DIM D"))
                foreach(var stroke in lines)
                    if(!stroke.Name.StartsWith("DIM ") && !stroke.Name.StartsWith("CONTOUR ") && stroke.Hits(text.Body))
                        Check(false,"GB_LINE "+text.Name+" WITH "+stroke.Name);
        var obstacles=new List<Mark>(fixedText);
        foreach(var mark in marks)
        {
            var b=mark.Body;
            foreach(var other in obstacles)
                if(mark.Name!=other.Name && Overlap(b,other.Body))
                    Check(false,"OVERLAP "+mark.Name+" box_mm="+b+" WITH "+other.Name+" box_mm="+other.Body);
            obstacles.Add(mark);
            var hit=new HashSet<string>();
            foreach(var stroke in lines)
                if(stroke.Hits(b) && hit.Add(stroke.Name))
                    Check(false,"ON_LINE "+mark.Name+" box_mm="+b+" WITH "+stroke.Name+" line_mm="+
                        Mm(stroke.X,stroke.Y,stroke.U,stroke.V));
        }
        foreach(var lead in leaders)
        {
            foreach(var mark in marks)
                if(mark.Name!=lead.Name && lead.Hits(mark.Body))
                    Check(false,"LEADER_OVERLAP "+lead.Name+" segment_mm="+Mm(lead.X,lead.Y,lead.U,lead.V)+
                        " WITH "+mark.Name+" box_mm="+mark.Body);
            foreach(var c in connectors)
            {
                if(c.Name==lead.Name) continue;
                // Include collinear strokes. A common endpoint on a feature is not a crossing.
                var corridor=new Box();
                corridor.Include(c.X-2*Eps,Math.Min(c.Y,c.V));
                corridor.Include(c.X+2*Eps,Math.Max(c.Y,c.V));
                if(lead.Hits(corridor)) Check(false,"LEADER_CROSSES_DATUM "+lead.Name+" WITH "+c.Name+
                    " connector_mm="+Mm(c.X,c.Y,c.U,c.V));
            }
            foreach(var text in fixedText)
                if((text.Name.StartsWith("CUT ") || text.Name.StartsWith("DIM D")) && lead.Hits(text.Body))
                    Check(false,"LEADER_OVERLAP "+lead.Name+" WITH "+text.Name+" box_mm="+text.Body);
        }
        log.WriteLine("GEOMETRY CHECKED marks={0} obstacles={1} segments={2} leaders={3}",
            marks.Count,fixedText.Count,lines.Count,leaders.Count);
    }

    static string Compact(string value)
    {
        return System.Text.RegularExpressions.Regex.Replace(value??"", @"\s+", "");
    }

    // The circular local section produced by ReviseFeaturedMain is centred
    // halfway along the drill. Reserve its full projected axial extent.
    static double ClearanceX(IView v,DrawingParameterConfig.Bore b)
    {
        var m=(double[])v.ModelToViewTransform.ArrayData;
        return m[9]+(b.total+b.diameter*0.75)*v.ScaleDecimal/1000;
    }

    void SheetChecks(IView sheet,IView main,IDrawingDoc drawing)
    {
        var bore=DrawingParameterConfig.ReadBore(config,main,log);
        if(bore==null) return;
        var props=(double[])drawing.IGetCurrentSheet().GetProperties2();
        var required=DrawingParameterConfig.TechnicalRequirements(config);
        var expected="技术要求";
        for(int i=0;i<required.Length;i++) expected+=(i+1)+". "+required[i];
        bool tech=false,hole=false;
        double ra=0,basic=0,left=0,right=0;
        var general=DrawingParameterConfig.GeneralRa(config);
        for(var v=sheet;v!=null;v=(IView)v.GetNextView())
        {
            if(v!=sheet)
            {
                log.WriteLine("VIEW QUALITY "+v.Name+" mode="+v.GetDisplayMode2()+" faceted="+v.GetFacettedHlrDisplay());
                Check(!v.GetFacettedHlrDisplay(),"HIGH_QUALITY "+v.Name);
            }
            for(var a=v.GetFirstAnnotation3();a!=null;a=a.GetNext3())
            {
                var obj=a.GetSpecificAnnotation();
                if(!(obj is INote || obj is ISFSymbol)) continue;
                if(a.OwnerType==(int)swAnnotationOwner_e.swAnnotationOwner_DrawingTemplate) continue;
                var pos=(double[])a.GetPosition();
                if(obj is INote)
                {
                    var note=Compact(((INote)obj).GetText());
                    if(note.StartsWith("技术要求")) tech=note==Compact(expected);
                    if(note==Compact(bore.text) && !a.IsDangling() && a.GetAttachedEntityCount3()>0) hole=true;
                    if(note=="(") left=pos[0];
                    if(note==")") right=pos[0];
                    if(note.Contains("深") || note.Contains("技术要求") || note=="(" || note==")")
                        log.WriteLine("SHEET NOTE "+note+" xy="+Mm(pos));
                }
                else if(a.GetLeaderCount()==0)
                {
                    var sf=(ISFSymbol)obj;
                    string caption=Compact(Caption((IDisplayData)a.GetDisplayData()));
                    log.WriteLine("GENERAL SF type="+sf.GetSymbolType()+" value="+caption+" xy="+Mm(pos));
                    if(pos[0]<props[5]-0.19 || pos[1]<0.066 || pos[1]>0.106) continue;
                    if(sf.GetSymbolType()==(int)swSFSymType_e.swSFBasic && caption=="") basic=pos[0];
                    if(caption=="Ra"+general) ra=pos[0];
                }
            }
        }
        Check(tech,"TECH_CONTENT numbered="+required.Length);
        Check(hole,"HOLE_NOTE "+Compact(bore.text)+" cylinder_mm="+bore.actual);
        Check(ra>0 && ra<left && left<basic && basic<right,"GENERAL_FINISH Ra"+general);
        var dim=new Vertical(Dimensions(main)["D1"]);
        var edge=ClearanceX(main,bore);
        Check(dim.X>edge+Eps,"BREAKOUT_DIM D1 line_edge_mm="+Mm(dim.X,edge));
    }

    public static void Validate(IDrawingDoc drawing,string path,TextWriter writer,string phase)
    {
        var check=new AnnotationGeometry(path,writer);
        check.standard=(ITextFormat)((IModelDoc2)drawing).GetUserPreferenceTextFormat((int)swUserPreferenceTextFormat_e.swDetailingDimensionTextFormat);
        writer.WriteLine("GEOMETRY BEGIN "+phase);
        var sheet=(IView)drawing.GetFirstView();
        var main=(IView)sheet.GetNextView();
        check.shaftView=main.Name;
        check.SheetChecks(sheet,main,drawing);
        for(var v=sheet;v!=null;v=(IView)v.GetNextView())
        {
            if(v!=sheet) check.Contour(v);
            if(v==main)
            {

                foreach(var line in check.lines) if(line.Name=="CONTOUR "+main.Name) check.shaft.Add(line);
                check.CutLabels(main);
            }
            check.targets=check.plan.Identify(v,true);
            var dims=Dimensions(v);
            for(var a=v.GetFirstAnnotation3();a!=null;a=a.GetNext3()) check.Read(v,a,dims);
        }
        check.Check(check.seen.SetEquals(check.datumDims.Keys),"DATUM_SET count="+check.seen.Count);
        check.Check(check.widths.Count>0 && check.aligned.SetEquals(check.widths),"SYMMETRY_SET count="+check.aligned.Count);
        foreach(var target in check.plan.targets)
            check.Check(check.measured.Contains(target.id),"LANDING_SET "+target.id);
        check.Collisions();
        writer.WriteLine("GEOMETRY END {0} failures={1}",phase,check.failures);
        if(check.failures!=0) throw new InvalidDataException("Annotation geometry rejected before export.");
    }
}
