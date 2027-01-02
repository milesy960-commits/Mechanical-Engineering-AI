using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static partial class ShaftViews
{
    public class Bore {
        public string id,end,text,reference;
        public double dia,depth,y,z,offset;
        public bool cut;
    }
    public class Enlargement {
        public string target,label,callout;
        public double fillet,direction;
        public double station,level,scale,radius_mm;
    }
    static IEdge Mouth(IView v,Bore h,double length) {
        foreach(IEdge e in (Array)v.GetVisibleEntities2(null,(int)swViewEntityType_e.swViewEntityType_Edge)) {
            var curve=(ICurve)e.GetCurve();
            if(!curve.IsCircle()) continue;
            var c=(double[])curve.CircleParams;
            if(Math.Abs(c[0]-(h.end=="left"?0:length))<Epsilon && Math.Abs(c[1]-h.y)<Epsilon &&
                Math.Abs(c[2]-h.z)<Epsilon && Math.Abs(2*c[6]-h.dia)<Epsilon)return e;
        }
        throw new InvalidDataException("Missing end circle "+h.id);
    }
    static void Circle(IModelDoc2 doc,IView v,IMathUtility math,double x,double y,double radius) {
        doc.ClearSelection2(true);
        Require(((IDrawingDoc)doc).ActivateView(v.Name),"Activate "+v.Name);
        var m=doc.SketchManager;
        var local=ViewSketchPoint(math,v,Pt(math,v,x,0,y));
        bool old=m.AddToDB;
        ISketchSegment circle;
        try {
            m.AddToDB=true;
            circle=m.CreateCircleByRadius(local[0],local[1],0,radius);
        } finally { m.AddToDB=old; }
        Require(circle!=null && circle.Select4(false,null),"Circle on "+v.Name);
    }
    static void CompleteDrawing(ISldWorks app,IModelDoc2 doc,Specs cfg,TextWriter log) {
        var draw=(IDrawingDoc)doc;
        var sheet=(IView)draw.GetFirstView();
        var main=(IView)sheet.GetNextView();
        var end=(IView)main.GetNextView();
        var math=(IMathUtility)app.GetMathUtility();
        double length=cfg.segments.Last()[1],radius=cfg.segments.Max(s=>s[2])/2;
        foreach(var h in cfg.bores.Where(h=>h.cut)) {
            Trace(log,"Breakout "+h.id);
            Circle(doc,main,math,h.end=="left"?h.depth/2:length-h.depth/2,0,h.depth/2+h.dia*.75);
            Require(draw.CreateBreakOutSection(radius+.001),"Breakout "+h.id);
            doc.ForceRebuild3(false);
        }
        int index=0;
        var sections=(IView)end.GetNextView();
        var page=(double[])draw.IGetCurrentSheet().GetProperties2();
        double last=sections==null?page[5]-.01:((double[])sections.GetOutline())[0];
        double first=.025;
        foreach(var spec in cfg.details) {
            Trace(log,"Detail "+spec.target);
            double r=spec.radius_mm/1000;
            double lane=(last-first)/cfg.details.Length;
            Require(lane>2*r*spec.scale+.012,"Detail clearance "+spec.target);
            Circle(doc,main,math,spec.station,-spec.level,r);
            var detail=(IView)draw.CreateDetailViewAt3(first+lane*(index++ +.5),page[6]*.29,0,0,spec.scale,1,spec.label,1,false);
            Require(detail!=null,"Detail "+spec.target);
            var dc=(IDetailCircle)detail.GetDetail();
            if(dc.GetLabel()!=spec.label)dc.SetLabel(spec.label);
            detail.PositionLocked=true;
            Require(draw.ActivateView(detail.Name),"Activate "+spec.target);
            doc.ClearSelection2(true);
            double delta=spec.fillet*(1-1/Math.Sqrt(2));
            var aim=Pt(math,detail,spec.station-spec.direction*delta,0,-spec.level-delta);
            Require(doc.Extension.SelectByID2("","SILHOUETTE",aim[0],aim[1],0,false,0,null,0)
                || doc.Extension.SelectByID2("","EDGE",aim[0],aim[1],0,false,0,null,0),"Fillet "+spec.target);
            var radiusNote=(INote)doc.InsertNote(spec.callout);
            var anchor=(IAnnotation)radiusNote.GetAnnotation();
            Require(anchor.SetPosition2(aim[0]+r*spec.scale+.016,aim[1]-.012,0)
                && anchor.GetAttachedEntityCount3()>0 && !anchor.IsDangling(),"Radius "+spec.target);
            doc.ClearSelection2(true);
            doc.ForceRebuild3(false);
            for(var a=detail.GetFirstAnnotation3();a!=null;a=a.GetNext3()) {
                var label=a.GetSpecificAnnotation() as INote;
                if(label==null || !label.GetText().Contains("VLLABEL"))continue;
                var p=(double[])a.GetPosition();
                var box=(double[])label.GetExtent();
                var transform=(double[])detail.ModelToViewTransform.ArrayData;
                double bottom=transform[10]+(spec.level+r)*spec.scale+.004;
                Require(a.SetPosition2(p[0],p[1]+bottom-box[1],0),"Detail title "+spec.label);
            }
        }
        doc.ClearSelection2(true);
        doc.ForceRebuild3(false);
        int opt=(int)swUserPreferenceToggle_e.swInputDimValOnCreate;
        bool old=app.GetUserPreferenceToggle(opt);
        try {
            app.SetUserPreferenceToggle(opt,false);
            var ends=new Dictionary<string,IView>{{cfg.endSide,end}};
            foreach(var side in cfg.bores.Select(h=>h.end).Distinct()) {
                if(!ends.ContainsKey(side)) {
                    var box=(double[])main.GetOutline();
                    double cx=side=="right" ? (box[0]+.025)/2 : (box[2]+page[5]-.010)/2;
                    Require((side=="right"?cx-.025:page[5]-.010-cx)>radius+.008,"No second projection lane");
                    Require(doc.Extension.SelectByID2(main.Name,"DRAWINGVIEW",0,0,0,false,0,null,0),"Main selection");
                    var extra=(IView)draw.CreateUnfoldedViewAt3(cx,((double[])main.Position)[1],0,false);
                    Require(extra!=null,"Second end projection");
                    extra.SetDisplayMode3(false,(int)swDisplayMode_e.swHIDDEN,false,false);
                    Axis(doc,draw,math,extra,true,2*radius);
                    extra.PositionLocked=true;
                    ends.Add(side,extra);
                }
                var v=ends[side];
                Require(draw.ActivateView(v.Name),"End "+side);
                var p=(double[])v.Position;
                int n=0;
                foreach(var h in cfg.bores.Where(h=>h.end==side)) {
                    Trace(log,"End note "+h.id);
                    doc.ClearSelection2(true);
                    var edge=Mouth(v,h,length);
                    var pick=Pt(math,v,side=="left"?0:length,h.y,h.z);
                    double step=h.dia/Math.Sqrt(8)*(h.reference==null?1:-1);
                    Require(doc.Extension.SelectByID2("","EDGE",pick[0]+step,pick[1]+step,0,false,0,null,0),"Attach "+h.id);
                    var note=(INote)doc.InsertNote(h.text);
                    Require(note!=null,"Note "+h.id);
                    var ann=(IAnnotation)note.GetAnnotation();
                    bool top=h.reference==null;
                    double x=top?p[0]+.006:p[0]-.062;
                    double y=top?p[1]+radius+.023:p[1]-radius-.035-.012*n;
                    Require(ann.SetPosition2(x,y,0) && !ann.IsDangling() && ann.GetAttachedEntityCount3()>0,"Note attachment "+h.id);
                    doc.ClearSelection2(true);
                    if(h.reference==null)continue;
                    var other=cfg.bores.Single(z=>z.id==h.reference);
                    var from=Pt(math,v,side=="left"?0:length,other.y,other.z);
                    var to=Pt(math,v,side=="left"?0:length,h.y,h.z);
                    Require(v.SelectEntity(edge,false) && v.SelectEntity(Mouth(v,other,length),true),"Select offset "+h.id);
                    double lane=radius+.016+.012*n++;
                    var dim=(IDisplayDimension)(Math.Abs(from[0]-to[0])>Epsilon ?
                        doc.AddHorizontalDimension2((from[0]+to[0])/2,p[1]-lane,0):
                        doc.AddVerticalDimension2(p[0]+lane,(from[1]+to[1])/2,0));
                    string name=h.id+".offset";
                    Require(dim!=null && ((IAnnotation)dim.GetAnnotation()).SetName(name),"Offset "+name);
                    cfg.expected.Add(name,h.offset);
                    doc.ClearSelection2(true);
                }
            }
        } finally { app.SetUserPreferenceToggle(opt,old); }
        draw.ActivateView("");
        doc.ForceRebuild3(false);
        doc.GraphicsRedraw2();
    }
}
