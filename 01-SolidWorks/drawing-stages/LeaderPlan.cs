using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using SolidWorks.Interop.sldworks;

// Input lengths in model mm. Ranges and anchor points in sheet metres.
public sealed class LeaderPlan
{
    public sealed class Segment { public int index; public double start_x_mm,end_x_mm,length_mm,diameter_mm; }
    public sealed class Shaft { public string units,axis; public Segment[] segments; }
    public sealed class Key { public int segment; public double width_mm,depth_mm,start_x_mm,end_x_mm; }
    public sealed class Fillet { public double x_mm,radius_mm; }
    public sealed class Chamfer { public string end; public double distance_mm; }
    public sealed class Features { public Key[] keyways; public Fillet[] shoulder_fillets; public Chamfer[] end_chamfers; public double[] keyway_radial_direction_yz; }
    public sealed class Target
    {
        public string id,section,kind,symbol,feature,roughness;
        public int segment,side;
        public double fraction=0.5;
    }
    public sealed class Range
    {
        public bool Vertical;
        public double Fixed,Lo,Hi,X,Y;
        public bool Contains(double x,double y)
        {
            double t=Vertical?y:x;
            return Math.Abs((Vertical?x:y)-Fixed)<=1e-6 && t>=Lo-1e-10 && t<=Hi+1e-10;
        }
    }
    public bool SectionMatches(string name,string section)
    {
        if(name.EndsWith(section))return true;
        string letter=SectionLetter(section);
        return name.EndsWith(letter+"-"+letter);
    }
    public string SectionLetter(string section)
    {
        string label;
        if(section_labels!=null && section_labels.TryGetValue(section,out label)) return label;
        return section.Split('-')[0];
    }
    public Dictionary<string,string> section_labels;
    public string shaft,features;
    public Target[] targets;
    Shaft part;
    Features cuts;
    public Key[] Slots { get { return cuts.keyways; } }
    public static LeaderPlan Load(string path)
    {
        var dir=Path.GetDirectoryName(path);
        var json=new JavaScriptSerializer();
        var p=json.Deserialize<LeaderPlan>(File.ReadAllText(Path.Combine(dir,"leader-plan.json")));
        p.part=json.Deserialize<Shaft>(File.ReadAllText(Path.Combine(dir,p.shaft)));
        p.cuts=json.Deserialize<Features>(File.ReadAllText(Path.Combine(dir,p.features)));
        var dirYZ=p.cuts.keyway_radial_direction_yz;
        if(p.part.units!="mm" || p.part.axis!="X" || dirYZ[0]!=1 || dirYZ[1]!=0 ||
           p.targets.Select(t=>t.id).Distinct().Count()!=p.targets.Length)
            throw new InvalidDataException("Unsupported axis, units, slot direction or duplicate leader ID.");
        var root=(Dictionary<string,object>)json.DeserializeObject(File.ReadAllText(path));
        foreach(var t in p.targets.Where(z=>z.symbol=="Ra" && z.feature!=null))
        {
            var row=((object[])root["surface_roughness"]).Cast<Dictionary<string,object>>()
                .Single(r=>(string)r["feature"]==t.feature);
            var culture=System.Globalization.CultureInfo.InvariantCulture;
            if(t.kind=="face" && t.feature!="shoulder_x"+p.part.segments.Single(s=>s.index==t.segment).end_x_mm.ToString(culture))
                throw new InvalidDataException("Wrong shoulder station "+t.id);
            t.roughness=Convert.ToDouble(row["value"],culture).ToString("0.###",culture);
        }
        return p;
    }
    public static string Symbol(string xml)
    {
        return System.Text.RegularExpressions.Regex.Match(xml,@"<ToleranceSymbol>IGTOL-([A-Z]+)</ToleranceSymbol>").Groups[1].Value;
    }
    public static string FrameXml(IGtol g)
    {
        return ((IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0)).GetSymbolXml();
    }
    public static double Value(string xml)
    {
        return double.Parse(System.Text.RegularExpressions.Regex.Match(xml,@"<PrimaryToleranceValue>([^<]+)</PrimaryToleranceValue>").Groups[1].Value,System.Globalization.CultureInfo.InvariantCulture);
    }
    // Sort frame bodies, not tips. A misplaced arrow cannot choose its own target.
    public Dictionary<string,Target> Identify(IView view,bool includeFinish)
    {
        var result=new Dictionary<string,Target>();
        var heights=new Dictionary<string,double>();
        var groups=new Dictionary<string,List<Tuple<double,string>>>();
        for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
        {
            var obj=a.GetSpecificAnnotation();
            var g=obj as IGtol;
            string symbol=g!=null?Symbol(FrameXml(g)):includeFinish && obj is ISFSymbol && a.GetLeaderCount()>0?"Ra":"";
            if(symbol=="" || symbol=="SYMMETRY") continue;
            var pos=(double[])a.GetPosition();
            heights[a.GetName()]=pos[1];
            if(!groups.ContainsKey(symbol)) groups[symbol]=new List<Tuple<double,string>>();
            bool slot=targets.Any(t=>t.section!=null && SectionMatches(view.Name,t.section));
            groups[symbol].Add(Tuple.Create(slot?-pos[1]:pos[0],a.GetName()));
        }
        foreach(var pair in groups)
        {
            var list=pair.Value.OrderBy(x=>x.Item1).ToArray();
            bool multiFace=pair.Key=="Ra" && list.Length>2 && targets.Count(t=>t.symbol=="Ra" && t.kind=="face")>1;
            if(multiFace)
            {
                double axis=((double[])view.ModelToViewTransform.ArrayData)[10];
                list=list.OrderBy(z=>heights[z.Item2]<axis?0:1).ThenBy(z=>z.Item1).ToArray();
            }
            else if(pair.Key=="Ra" && list.Length>2)
            {
                var face=list.OrderBy(z=>heights[z.Item2]).First();
                list=list.Where(z=>z!=face).Concat(new[]{face}).ToArray();
            }
            var expected=targets.Where(t=>t.symbol==pair.Key && (t.section==null?
                !targets.Any(u=>u.section!=null && SectionMatches(view.Name,u.section)):SectionMatches(view.Name,t.section)))
                .OrderBy(t=>multiFace?t.side:0)
                .ThenBy(t=>!multiFace && t.kind=="face" && t.symbol=="Ra"?int.MaxValue:t.segment)
                .ThenBy(t=>t.kind=="face"?1:0).ThenBy(t=>t.kind=="floor"?1:0).ToArray();
            if(list.Length!=expected.Length) throw new InvalidDataException("Unmatched targets "+pair.Key);
            for(int i=0;i<list.Length;i++) result.Add(list[i].Item2,expected[i]);
        }
        return result;
    }
    public string SectionFeature(IView v)
    {
        return "keyway_"+targets.Single(t=>t.kind=="side" && SectionMatches(v.Name,t.section)).segment;
    }
    public Target Find(string id) { return targets.Single(t=>t.id==id); }
    double Trim(double x)
    {
        var f=cuts.shoulder_fillets.SingleOrDefault(v=>v.x_mm==x);
        if(f!=null) return f.radius_mm;
        string end=x==part.segments.First().start_x_mm?"left":x==part.segments.Last().end_x_mm?"right":null;
        var c=cuts.end_chamfers.SingleOrDefault(v=>v.end==end);
        return c==null?0:c.distance_mm;
    }
    // Signed normal toward free space in the supported main and keyway views.
    public int Outside(Target t)
    {
        if(t.kind=="cylinder") return t.side;
        if(t.kind=="side") return -t.side;
        if(t.kind=="floor") return 1;
        var s=part.segments.Single(v=>v.index==t.segment);
        var next=part.segments.Single(v=>v.start_x_mm==s.end_x_mm);
        return Math.Sign(s.diameter_mm-next.diameter_mm);
    }
    public Range Project(IView view,Target t)
    {
        var s=part.segments.Single(v=>v.index==t.segment);
        var m=(double[])view.ModelToViewTransform.ArrayData;
        double k=view.ScaleDecimal/1000, x=m[9], y=m[10], r=s.diameter_mm/2;
        if(k<=0 || Math.Abs(m[12]-k*1000)>1e-8 || Math.Abs(s.end_x_mm-s.start_x_mm-s.length_mm)>1e-6 ||
           Math.Abs(t.side)!=1 || (t.section==null ? m[0]<0.999999 : m[3]<0.999999 || !SectionMatches(view.Name,t.section)))
            throw new InvalidDataException("Unexpected projection or dimensions "+t.id);
        var b=new Range();
        if(t.kind=="cylinder")
        {
            double margin=s.length_mm*0.15;
            b.Fixed=y+t.side*r*k;
            b.Lo=x+k*(s.start_x_mm+Math.Max(margin,Trim(s.start_x_mm)+0.01));
            b.Hi=x+k*(s.end_x_mm-Math.Max(margin,Trim(s.end_x_mm)+0.01));
        }
        else if(t.kind=="face")
        {
            var next=part.segments.Single(v=>v.start_x_mm==s.end_x_mm);
            double low=Math.Min(r,next.diameter_mm/2)+Trim(s.end_x_mm)+0.01;
            double high=Math.Max(r,next.diameter_mm/2)-0.01;
            b.Vertical=true;
            b.Fixed=x+s.end_x_mm*k;
            b.Lo=y+(t.side>0?low:-high)*k;
            b.Hi=y+(t.side>0?high:-low)*k;
        }
        else
        {
            var slot=Slots.Single(v=>v.segment==s.index);
            double half=slot.width_mm/2, floor=r-slot.depth_mm;
            if(t.kind=="side")
            {
                b.Fixed=y+t.side*half*k;
                b.Lo=x+(floor+0.01)*k;
                b.Hi=x+(Math.Sqrt(r*r-half*half)-0.01)*k;
            }
            else if(t.kind=="floor")
            {
                b.Vertical=true;
                b.Fixed=x+floor*k;
                b.Lo=y-(half-0.01)*k;
                b.Hi=y+(half-0.01)*k;
            }
            else throw new InvalidDataException("Unknown leader "+t.id);
        }
        if(!(b.Hi>b.Lo && t.fraction>0 && t.fraction<1))
            throw new InvalidDataException("No usable straight interval after margins/fillet/chamfer: "+t.id);
        double at=b.Lo+t.fraction*(b.Hi-b.Lo);
        b.X=b.Vertical?b.Fixed:at;
        b.Y=b.Vertical?at:b.Fixed;
        return b;
    }
    public ISketchPoint Anchor(IModelDoc2 doc,IView view,Target t,TextWriter log)
    {
        var b=Project(view,t);
        var o=(double[])view.Position;
        double scale=view.ScaleDecimal;
        doc.ClearSelection2(true);
        var manager=doc.SketchManager;
        bool old=manager.AddToDB;
        try
        {
            manager.AddToDB=true;
            log.WriteLine("LEADER anchor {0} mm={1:F4},{2:F4}",t.id,b.X*1000,b.Y*1000);
            var p=manager.CreatePoint((b.X-o[0])/scale,(b.Y-o[1])/scale,0);
            if(p==null) throw new InvalidDataException("Cannot create view point "+t.id);
            return p;
        }
        finally { manager.AddToDB=old; }
    }
    public void Select(IModelDoc2 doc,IView view,Target t,TextWriter log)
    {
        var p=Anchor(doc,view,t,log);
        var sel=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
        sel.View=(View)view;
        if(!p.Select4(false,sel)) throw new InvalidDataException("Cannot select "+t.id);
    }
}
