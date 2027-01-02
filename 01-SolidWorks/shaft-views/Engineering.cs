using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

// Isolated native drafting adapter. Geometry selection follows the proven
// SteppedShaftDrawing, RemovedSectionProbe and AnnotationProbe operations.
public static partial class ShaftViews
{
    static void Bilateral(IDisplayDimension d, string fit, double low, double high)
    {
        var t = d.GetDimension2(0).Tolerance;
        t.Type = (int)swTolType_e.swTolBILAT;
        Require(t.SetValues(low, high), "Cannot set tolerance " + fit);
        if (!String.IsNullOrEmpty(fit))
        {
            t.Type=(int)swTolType_e.swTolFITWITHTOL;
            bool hole=Char.IsUpper(fit[0]);
            Require(t.SetFitValues(hole?fit:"",hole?"":fit),"Fit "+fit);
            t.ShowParenthesis=true;
            d.ShowTolParenthesis=true;
        }
        Require(Math.Abs(t.GetMinValue() - low) < 1e-7 && Math.Abs(t.GetMaxValue() - high) < 1e-7,
            "Tolerance limits did not read back for " + fit);
    }
    static void Datum(IModelDoc2 doc, IView v, IDisplayDimension d, string label, double x, double y, TextWriter log)
    {
        doc.ClearSelection2(true);
        var refs=(Array)((IAnnotation)d.GetAnnotation()).GetAttachedEntities3();
        Require(refs!=null && refs.Length==2,"No model entity for datum.");
        // B2 selects the upper generator then the lower. Use the lower
        // diameter witness, never a model face index. Verify the triangle on reopen.
        object edge=refs.GetValue(refs.GetUpperBound(0));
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
        Require(actual.Contains("IGTOL-"+symbol) && actual.Contains(mm),"Tolerance frame readback mismatch "+symbol);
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

    static void Finish(IModelDoc2 doc,string ra,double x,double y,TextWriter log)
    {
        var sf=Call(log,"InsertSurfaceFinishSymbol3 Ra"+ra,()=>(ISFSymbol)doc.Extension.InsertSurfaceFinishSymbol3(
            (int)swSFSymType_e.swSFMachining_Req,(int)swLeaderStyle_e.swBENT,x,y,0,0,
            (int)swArrowStyle_e.swCLOSED_ARROWHEAD,"","","","","Ra "+ra,"",""));
        Require(sf!=null,"Could not create surface symbol Ra"+ra);
        var ann=(IAnnotation)sf.GetAnnotation();
        Require(!ann.IsDangling() && ann.GetAttachedEntityCount3()>0,"Surface symbol lost attachment.");
        int field=(int)swSurfaceFinishSymbolText_e.swSFSymbolRoughnessValue1;
        bool written=sf.SetText(field,"Ra "+ra);
        var content=sf.GetText(field);
        log.WriteLine("SF2002 SetText="+written+" visible field="+content);
        log.WriteLine("Surface roughness readback "+content);
        Require((content??"").Contains(ra),"Wrong surface roughness readback.");
    }
    static void GeneralFinish(IModelDoc2 doc,string config,double width,TextWriter log)
    {
        double x=width-0.082, y=0.078;
        string ra="Ra "+config;
        for(int i=0;i<2;i++)
        {
            doc.ClearSelection2(true);
            int kind=(int)(i==0?swSFSymType_e.swSFMachining_Req:swSFSymType_e.swSFBasic);
            var sf=(ISFSymbol)doc.Extension.InsertSurfaceFinishSymbol3(kind,(int)swLeaderStyle_e.swNO_LEADER,
                x+i*0.031,y,0,0,(int)swArrowStyle_e.swCLOSED_ARROWHEAD,"","","","",i==0?ra:"","","");
            Require(sf!=null,"Cannot place sheet finish "+i);
            if(i==0) sf.SetText((int)swSurfaceFinishSymbolText_e.swSFSymbolRoughnessValue1,ra);
            Require(((IAnnotation)sf.GetAnnotation()).SetPosition2(x+i*0.031,y,0),"Sheet finish position");
            log.WriteLine("GENERAL inserted "+sf.GetSymbolType());
        }
        doc.ClearSelection2(true);
        TechNote(doc,"(",x+0.024,y+0.006);
        doc.ClearSelection2(true);
        TechNote(doc,")",x+0.038,y+0.006);
        doc.ClearSelection2(true);
    }

    static void TechNote(IModelDoc2 doc,string text,double x,double y)
    {
        var note=(INote)doc.InsertNote(text);
        Require(note!=null && ((IAnnotation)note.GetAnnotation()).SetPosition2(x,y,0),"Cannot place technical note.");
    }

    public class Limit { public string dimension,fit; public double lower,upper; }
    public class Frame { public string kind,target,datum; public double mm; }
    public class Specs : Plan {
        public bool complete;
        public Bore[] bores;
        public Enlargement[] details;
        public Dictionary<string,string> ids,datums;
        public Dictionary<string,double> roughness_um;
        public Frame[] gtol;
        public Limit[] limits;
        public string[] technical;
    }
    static string Num(double x) { return x.ToString("0.###",System.Globalization.CultureInfo.InvariantCulture); }
    static void Point(IModelDoc2 doc,IView v,double x,double y) {
        doc.ClearSelection2(true);
        var o=(double[])v.Position;
        var m=doc.SketchManager;
        bool old=m.AddToDB;
        try {
            m.AddToDB=true;
            var p=m.CreatePoint(x-o[0],y-o[1],0);
            var sel=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
            sel.View=(View)v;
            Require(p!=null && p.Select4(false,sel),"Cannot anchor leader");
        } finally {m.AddToDB=old;}
    }
    static Dictionary<string,IDisplayDimension> Dimensions(IView sheet) {
        var dims=new Dictionary<string,IDisplayDimension>();
        for(var v=(IView)sheet.GetNextView();v!=null;v=(IView)v.GetNextView())
            for(var d=v.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
                dims.Add(((IAnnotation)d.GetAnnotation()).GetName(),d);
        return dims;
    }
    static void Apply(IModelDoc2 doc,Specs cfg,TextWriter log) {
        var draw=(IDrawingDoc)doc;
        var sheet=(IView)draw.GetFirstView();
        var main=(IView)sheet.GetNextView();
        var dims=Dimensions(sheet);
        var sections=new Dictionary<string,IView>();
        int n=0;
        for(var v=main;v!=null;v=(IView)v.GetNextView()){
            v.PositionLocked=true;
            if(n>=2)sections.Add(cfg.cuts[n-2].id,v);
            n++;
        }
        doc.SetUserPreferenceToggle((int)swUserPreferenceToggle_e.swDetailingDisplaySFSymbolsPer2002,true);
        foreach(var l in cfg.limits) {
            var dim=dims[l.dimension];
            Bilateral(dim,l.fit,l.lower/1000,l.upper/1000);
            int precision=new[]{l.lower,l.upper}.Max(x=>Num(x).Contains(".")?Num(x).Split('.')[1].Length:0);
            string number=Num(cfg.expected[l.dimension]);
            int nominal=number.Contains(".")?number.Split('.')[1].Length:0;
            Require(dim.SetPrecision3(nominal,0,precision,precision)==0,l.dimension);
        }
        foreach(var key in dims.Keys.Where(k=>k.EndsWith(".width"))) {
            var dim=dims[key];
            if(sections.ContainsKey(key.Split('.')[0])) {
                var m=(double[])sections[key.Split('.')[0]].ModelToViewTransform.ArrayData;
                ((IAnnotation)dim.GetAnnotation()).SetPosition2(PositionOf(dim)[0]+.012,m[10]+.033,0);
            }
        }
        Require(draw.ActivateView(main.Name),"main");
        var axis=(double[])main.ModelToViewTransform.ArrayData;
        double ox=axis[9],oy=axis[10],r=cfg.segments.Max(s=>s[2])/2;
        foreach(var pair in dims.Where(p=>p.Key.EndsWith(".length") || p.Key.EndsWith(".gap_to_end") || p.Key.EndsWith(".start_from_segment"))) {
            var pos=PositionOf(pair.Value);
            ((IAnnotation)pair.Value.GetAnnotation()).SetPosition2(pos[0],pos[1]+.014,0);
        }
        foreach(var item in cfg.datums) {
            var id=cfg.ids[item.Value.Split('.')[0]];
            var dim=dims[id];
            var ann=(IAnnotation)dim.GetAnnotation();
            int idx=int.Parse(id.Substring(1))-1;
            var seg=cfg.segments[idx];
            double dx=idx==cfg.segments.Length-1 && idx>0 && cfg.segments[idx-1][2]>seg[2]?ox+seg[0]+.74*(seg[1]-seg[0]):PositionOf(dim)[0];
            ann.SetPosition2(dx,oy+r+.024,0);
            Datum(doc,main,dim,item.Key,PositionOf(dim)[0],oy-seg[2]/2-.009,log);
        }
        foreach(var entry in cfg.roughness_um.Where(x=>x.Key!="remaining")
                .Concat(cfg.gtol.Select(g=>new KeyValuePair<string,double>(g.target,0)))) {
            string key=entry.Key,id=key.Split('.')[0];
            bool ra=entry.Value>0;
            var g=ra?null:cfg.gtol.Single(z=>z.target==key);
            double x=0,y=0,tx,ty;
            log.WriteLine("TARGET "+key);
            if(cfg.ids.ContainsKey(id)) {
                Require(draw.ActivateView(main.Name),key);
                int i=int.Parse(cfg.ids[id].Substring(1))-1;
                var s=cfg.segments[i];
                if(key.EndsWith(".end")) {
                    var other=cfg.segments[i+1];
                    int side=other[2]>s[2]?-1:1;
                    x=ox+s[1];
                    y=oy+(ra?1:-1)*(Math.Max(s[2],other[2])/2-.0006);
                    tx=x+side*(ra?(side>0?.009:.020):.004);ty=oy+(ra?1:-1)*(r+(ra?(side>0?.001:.018):.010));
                } else {
                    Require(key.EndsWith(".cylinder"),key);
                    double length=s[1]-s[0];
                    bool outboard=i==cfg.segments.Length-1 && i>0 && cfg.segments[i-1][2]>s[2];
                    // Use the open side of the diameter lane, reserving the cut station.
                    double fraction=outboard?.91:s[3]<0?(ra?.68:.63):ra?.20:.34;
                    x=ox+s[0]+length*fraction;
                    y=oy+(ra?1:-1)*s[2]/2;
                    if(outboard)tx=x+.010;
                    else if(ra)tx=x-.008;
                    else if(s[3]<0)tx=x+.003;
                    else tx=ox+s[0]+.002;
                    double offset=s[3]<0?(ra?-.003:.002):.004;
                    ty=oy+(ra?1:-1)*(r+offset);
                }
                Point(doc,main,x,y);
            } else {
                var view=sections[id];
                Require(draw.ActivateView(view.Name),key);
                var slot=cfg.cuts.Single(c=>c.id==id);
                var m=(double[])view.ModelToViewTransform.ArrayData;
                double floor=m[9]+slot.diameter/2-slot.depth;
                if(!ra) {
                    var width=dims[id+".width"];
                    x=PositionOf(width)[0];y=m[10]-slot.width/2;
                    Point(doc,view,x,y);
                    tx=PositionOf(width)[0];ty=m[10]-.032;
                } else {
                    bool bottom=key.EndsWith(".floor");
                    Require(bottom || key.EndsWith(".sides"),key);
                    x=bottom?floor:(floor+m[9]+Math.Sqrt((slot.diameter*slot.diameter-slot.width*slot.width)/4))/2;
                    double rim=m[9]+slot.diameter/2;
                    if(bottom) {
                        // Reserve the full 19 mm GB symbol body and clear the
                        // lower witness by one extra millimetre (10 mm glyph).
                        y=m[10]+.20*slot.width;
                        tx=PositionOf(dims[id+".width"])[0]-.018;
                        ty=m[10]-slot.width/2-.011;
                        Require(tx-.00635>rim,"No floor leader lane "+key);
                    } else {
                        // Approach the upper inner wall from the slot opening.
                        // The GB mark rises 10 mm above its horizontal shelf.
                        y=m[10]+slot.width/2;
                        tx=rim+.010;
                        ty=y-.011;
                    }
                    Point(doc,view,x,y);
                }
            }
            log.WriteLine("AIM {0} {1} {2} {3} {4}",key,x,y,tx,ty);
            if(ra)Finish(doc,Num(entry.Value),tx,ty,log);
            else Tolerance(doc,g.kind=="symmetry"?"SYMMETRY":g.kind=="cylindricity"?"CYL":"SRUN",
                Num(g.mm),tx,ty,log,g.datum==null?new string[0]:new[]{g.datum});
        }
        doc.ClearSelection2(true);
        Require(draw.ActivateView(""),"sheet");
        GeneralFinish(doc,Num(cfg.roughness_um["remaining"]),.594,log);
        TechNote(doc,"技术要求\n"+String.Join("\n",cfg.technical.Select((t,i)=>(i+1)+". "+t)),.378,.396);
        doc.ClearSelection2(true);
        doc.ForceRebuild3(false);
        foreach(var cut in cfg.cuts) {
            var v=sections[cut.id];
            var p=(double[])v.Position;
            var title=SectionTitle(v);
            ((INote)title.GetSpecificAnnotation()).LockPosition=false;
            Require(title.SetPosition2(p[0],p[1]+cut.diameter/2+.011,0),cut.id);
        }
        doc.ForceRebuild3(false);
    }
    static double[] PositionOf(IDisplayDimension dim) {return (double[])((IAnnotation)dim.GetAnnotation()).GetPosition();}
    public static void Annotate(string folder,string model,string checker,TextWriter log) {
        var app=(ISldWorks)AppDomain.CurrentDomain.GetData("DrawingOwnedSolidWorks");
        var cfg=new JavaScriptSerializer().Deserialize<Specs>(File.ReadAllText(Path.Combine(folder,"plan.json")));
        string source=Path.GetFullPath(Path.Combine(folder,"../views/views.SLDDRW"));
        string path=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N")+".SLDDRW");
        File.Copy(source,path);
        int err=0,warn=0;
        IModelDoc2 doc=null;
        try {
            for(int i=0;i<2;i++) {
                doc=(IModelDoc2)app.OpenDoc6(path,3,1,"",ref err,ref warn);
                Require(doc!=null && err==0,"Open "+path);
                if(i==0) {
                    PrintStyles(doc);
                    Inspect(doc,cfg,log);
                    Apply(doc,cfg,log);
                    if(cfg.complete)CompleteDrawing(app,doc,cfg,log);
                    Require(doc.Save3(1,ref err,ref warn),"save");
                }
                Audit(doc,cfg,log,folder,i,model);
                if(i==1) {
                    var start=new System.Diagnostics.ProcessStartInfo("python","-B -X utf8 \""+checker+"\" \""+folder+"\"");
                    start.UseShellExecute=false;
                    using(var proc=System.Diagnostics.Process.Start(start)) {
                        proc.WaitForExit();
                        Require(proc.ExitCode==0,"Annotation gate: see rejection log");
                    }
                }
                if(i==1) {
                    string pdf=Path.Combine(folder,"annotations.pdf");
                    string scratch=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N")+".pdf");
                    Save(doc,scratch,null,log);
                    string weights=Path.Combine(Path.GetDirectoryName(checker),"pdf_weights.py");
                    var test=new System.Diagnostics.ProcessStartInfo("python","-B -X utf8 \""+weights+"\" \""+folder+"\" \""+scratch+"\"");
                    test.UseShellExecute=false;
                    using(var proc=System.Diagnostics.Process.Start(test)) {
                        proc.WaitForExit();
                        Require(proc.ExitCode==0,"PDF stroke widths rejected: "+scratch);
                    }
                    if(cfg.complete)Save(doc,Path.Combine(folder,"annotations.dwg"),null,log);
                    File.Move(scratch,pdf);
                }
                app.CloseDoc(doc.GetTitle()); doc=null;
            }
            File.Move(path,Path.Combine(folder,"annotations.SLDDRW"));
        } finally {
            if(doc!=null)app.CloseDoc(doc.GetTitle());
            if(File.Exists(path))log.WriteLine("Rejected scratch copy "+path);
        }
    }
    static void Audit(IModelDoc2 doc,Specs cfg,TextWriter log,string folder,int pass,string model) {
        var rows=new List<object>();
        var views=new List<double[]>();
        var sheet=(IView)((IDrawingDoc)doc).GetFirstView();
        var main=(IView)sheet.GetNextView();
        var enlarged=new List<double[]>();
        var mouths=new Dictionary<string,double[]>();
        var info=(double[])main.GetSectionLineInfo2();
        if(cfg.complete)Require(main.GetBreakOutSectionCount()==cfg.bores.Count(h=>h.cut),"Breakout count");
        var field=(IDisplayData)main.GetDisplayData4();
        var cuts=new List<double[]>();
        for(int i=0;i<field.GetTextCount();i++) {
            string letter=(field.GetTextAtIndex(i)??"").Trim();
            if(letter.Length!=1 || !Char.IsLetter(letter[0]))continue;
            var pos=(double[])field.GetTextPositionAtIndex(i);
            for(int j=0;j<cfg.cuts.Length;j++) {
                int off=34*j;
                if(Math.Abs(pos[0]-info[off+13])>.015 || Math.Min(Math.Abs(pos[1]-info[off+14]),Math.Abs(pos[1]-info[off+23]))>.006)continue;
                // Do not request view-level text widths on SW 2023 SP5.
                cuts.Add(new[]{pos[0],pos[1],info[off+34],info[off+13]});
            }
        }
        for(var v=sheet;v!=null;v=(IView)v.GetNextView()) {
            if(v!=sheet) {
                Require(String.Equals(((IModelDoc2)v.ReferencedDocument).GetPathName(),model,StringComparison.OrdinalIgnoreCase),"Stale model "+v.Name);
                var m=(double[])v.ModelToViewTransform.ArrayData;
                if(Detail(v)) {
                    var label=((IDetailCircle)v.GetDetail()).GetLabel();
                    var spec=cfg.details.Single(z=>z.label==label);
                    Require(Math.Abs(v.ScaleDecimal-spec.scale)<Epsilon,"Detail scale "+label);
                    var pos=new[]{m[9]+spec.station*v.ScaleDecimal,m[10]+spec.level*v.ScaleDecimal};
                    enlarged.Add(new[]{pos[0],pos[1],spec.radius_mm*v.ScaleDecimal/1000});
                    log.WriteLine("DETAIL "+label+" "+v.ScaleDecimal);
                } else if(cfg.complete && (views.Count==1 || views.Count>=2+cfg.cuts.Length)) {
                    var side=m[2]<0?"left":"right";
                    double length=cfg.segments.Last()[1];
                    foreach(var h in cfg.bores.Where(x=>x.end==side)) {
                        Mouth(v,h,length);
                        mouths.Add(h.id,new[]{m[9]+h.y*m[3]+h.z*m[6],m[10]+h.y*m[4]+h.z*m[7],h.dia/2});
                    }
                }
                views.Add(new[]{m[9],m[10]});
            }
            for(var a=v.GetFirstAnnotation3();a!=null;a=a.GetNext3()) {
                if(a.OwnerType==(int)swAnnotationOwner_e.swAnnotationOwner_DrawingTemplate)continue;
                var obj=a.GetSpecificAnnotation();
                var dim=obj as IDisplayDimension;
                var sf=obj as ISFSymbol;
                var gt=obj as IGtol;
                var tag=obj as IDatumTag;
                var note=obj as INote;
                if(dim==null && sf==null && gt==null && tag==null && note==null)continue;
                var data=(IDisplayData)a.GetDisplayData();
                string name=a.GetName(),kind="",value="";
                double[] tip=null,leader=null,limits=null;
                if(dim!=null) {
                    kind="dim";
                    var tol=dim.GetDimension2(0).Tolerance;
                    if(tol.Type==(int)swTolType_e.swTolFITWITHTOL || tol.Type==(int)swTolType_e.swTolBILAT) {
                        limits=new[]{tol.GetMinValue()*1000,tol.GetMaxValue()*1000};
                        if(tol.Type==(int)swTolType_e.swTolFITWITHTOL) {
                            value=(tol.GetHoleFitValue()??"")+(tol.GetShaftFitValue()??"");
                            Require(dim.ShowTolParenthesis,name+" fit parentheses");
                        }
                    }
                } else if(note!=null) {kind="note";value=note.GetText();}
                else if(tag!=null) {kind="datum";value=tag.GetTextAtIndex(0);tip=(double[])data.GetTriangleAtIndex(0);}
                else if(gt!=null) {
                    kind="frame";
                    value=((IGtolFrame)gt.GetFrame(1)??(IGtolFrame)gt.GetFrame(0)).GetSymbolXml();
                } else {kind="ra";value=sf.GetText((int)swSurfaceFinishSymbolText_e.swSFSymbolRoughnessValue1);}
                if((gt!=null || sf!=null || (cfg.complete && note!=null)) && a.GetLeaderCount()>0) {
                    leader=(double[])a.GetLeaderPointsAtIndex(0);
                    tip=(double[])data.GetArrowHeadAtIndex2(0);
                }
                var lines=new List<double[]>();
                var text=new List<double[]>();
                if(note!=null && leader==null) {
                    var b=(double[])note.GetExtent();
                    text.Add(new[]{b[0],b[1],b[3],b[4]});
                } else {
                    for(int j=0;j<data.GetLineCount();j++) {
                        var l=(double[])data.GetLineAtIndex3(j);
                        if(note==null)lines.Add(new[]{l[4],l[5],l[7],l[8]});
                    }
                    for(int j=0;j<data.GetTextCount();j++) {
                        if(String.IsNullOrWhiteSpace(data.GetTextAtIndex(j)))continue;
                        var p=(double[])data.GetTextPositionAtIndex(j);
                        double w=data.GetTextInBoxWidthAtIndex(j),h=data.GetTextHeightAtIndex(j),ang=data.GetTextAngleAtIndex(j);
                        text.Add(new[]{p[0],p[1],p[0]+w*Math.Cos(ang)-h*Math.Sin(ang),p[1]+w*Math.Sin(ang)+h*Math.Cos(ang)});
                    }
                }
                rows.Add(new {view=views.Count,name,kind,value,tip,leader,lines,text,limits,refs=a.GetAttachedEntityCount3(),dangling=a.IsDangling()});
            }
        }
        if(cfg.complete) {
            Require(enlarged.Count==cfg.details.Length && mouths.Count==cfg.bores.Length,"Incomplete details/holes");
            Require(main.GetBreakOutSectionCount()==cfg.bores.Count(h=>h.cut),"Breakout count");
            log.WriteLine("BREAKOUT count="+main.GetBreakOutSectionCount());
        }
        string dimensions=Inspect(doc,cfg,log);
        File.WriteAllText(Path.Combine(folder,pass==0?"saved.json":"reopened.json"),
            new JavaScriptSerializer().Serialize(new {views,cuts,rows,dimensions,enlarged,mouths}));
    }
}
