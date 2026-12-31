using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class PrintLayoutFix
{
    private static T Call<T>(TextWriter log, string name, Func<T> invoke)
    {
        log.WriteLine(DateTimeOffset.Now.ToString("o") + " BEFORE " + name);
        log.Flush();
        var result = invoke();
        log.WriteLine(DateTimeOffset.Now.ToString("o") + " AFTER " + name);
        log.Flush();
        return result;
    }

    private static void Require(bool ok, string error)
    {
        if (!ok) throw new InvalidOperationException(error);
    }

    static System.Collections.Generic.IEnumerable<IDisplayDimension> SectionDimensions(IView v)
    {
        for(var d=v.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
        {
            string n=((IAnnotation)d.GetAnnotation()).GetName();
            if(n.StartsWith("KeyWidth") || n.StartsWith("KeyDepth")) yield return d;
        }
    }

    private static void PlaceFrame(IAnnotation a, double[] bounds, double along, double rise, TextWriter log)
    {
        // Fraction of this view's width, plus paper clearance from its bottom edge.
        double x=bounds[0]+along*(bounds[2]-bounds[0]);
        double y=bounds[1]+rise;
        log.WriteLine("Frame layout "+a.GetName()+" target_m="+x+","+y);
        Require(a.SetPosition2(x,y,0) && !a.IsDangling() && a.GetAttachedEntityCount3()>0,
            "Cannot place attached tolerance frame "+a.GetName());
    }

    static void AxisMark(IModelDoc2 doc,IDrawingDoc drawing,IView view, TextWriter log)
    {
        IEdge rim=null;
        double radius=0;
        foreach(object component in view.GetVisibleComponents() as object[] ?? new object[0])
        {
            var edges=view.GetVisibleEntities2((Component2)component,(int)swViewEntityType_e.swViewEntityType_Edge) as object[];
            foreach(IEdge e in edges ?? new object[0])
            {
                var curve=e.GetCurve() as ICurve;
                if(curve==null || !curve.IsCircle())continue;
                var c=(double[])curve.CircleParams;
                if(c[6]<=radius) continue;
                rim=e;radius=c[6];
            }
        }
        doc.ClearSelection2(true);
        bool selected=rim!=null && view.SelectEntity(rim,false);
        var mark=selected?drawing.InsertCenterMark3((int)swCenterMarkStyle_e.swCenterMark_Single,false,false):null;
        doc.ClearSelection2(true);
        if(mark!=null)
        {
            mark.UseDocDisplaySettings=false;
            mark.ShowLines=true;
            mark.CenterLineFont=true;
        }
        log.WriteLine("GB CENTER "+view.Name+" radius_m="+radius+" selected="+selected+" inserted="+(mark!=null)+" count="+view.GetCenterMarkCount());
    }

    public static void Run(string path, TextWriter log, string parameterJson)
    {
        var app = DrawingLayout.Application();
        Require(Call(log, "GetOpenDocumentByName", () => app.GetOpenDocumentByName(path)) == null,
            "The drawing copy is already open.");
        int errors = 0, warnings = 0;
        var doc = Call(log, "ISldWorks.OpenDoc6", () => app.OpenDoc6(path,
            (int)swDocumentTypes_e.swDocDRAWING, (int)swOpenDocOptions_e.swOpenDocOptions_Silent,
            "", ref errors, ref warnings));
        // OpenDoc6 can leave our copy open with a missing referenced model.
        // Only the exact new path may reach the existing guarded CloseDoc block.
        if (doc == null && errors != 0) doc=app.GetOpenDocumentByName(path) as ModelDoc2;
        Require(doc != null, "Cannot open the new drawing copy: " + errors);
        try
        {
            string opened = Call(log, "IModelDoc2.GetPathName", () => doc.GetPathName());
            Require(String.Equals(path, opened, StringComparison.OrdinalIgnoreCase), "Unexpected document path.");
            Require(errors == 0, "Cannot open the new drawing copy: " + errors);
            var drawing = (IDrawingDoc)doc;
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            var plan=LeaderPlan.Load(parameterJson);
            var names=new System.Collections.Generic.Dictionary<IView,string>();
            for(var v=main;v!=null;v=(IView)v.GetNextView()) names.Add(v,v.Name);
            foreach(object circle in (main.GetDetailCircles() as object[] ?? new object[0]))
            {
                var c=(IDetailCircle)circle;
                c.SetLabel("\u2160"); log.WriteLine("GB DETAIL "+c.GetLabel());
            }
            for(var v=main;v!=null;v=(IView)v.GetNextView())
            {
                log.WriteLine("GB VIEW "+v.Name);
                if(v!=main && v==(IView)main.GetNextView())
                {
                    v.SetDisplayTangentEdges2((int)swDisplayTangentEdges_e.swTangentEdgesHidden);
                    log.WriteLine("GB TANGENT "+v.GetDisplayTangentEdges2());
                    AxisMark(doc,drawing,v,log);
                    doc.ClearSelection2(true);
                    if(doc.Extension.SelectByID2(v.Name,"DRAWINGVIEW",0,0,0,false,0,null,0))
                    {
                        doc.SetUserPreferenceToggle((int)swUserPreferenceToggle_e.swDisplayCosmeticThreads,true);
                        var annotations=drawing.InsertModelAnnotations3((int)swImportModelItemsSource_e.swImportModelItemsFromEntireModel,
                            (int)swInsertAnnotation_e.swInsertCThreads,false,false,false,false) as Array;
                        log.WriteLine("GB THREAD imported="+(annotations==null?0:annotations.Length));
                    }
                    doc.ClearSelection2(true);
                }
                for(var dd=v.GetFirstDisplayDimension5();dd!=null;dd=dd.GetNext5())
                {
                    var a=(IAnnotation)dd.GetAnnotation();
                    var f=dd.GetText((int)swDimensionTextParts_e.swDimensionTextSuffix).Trim();
                    if(!System.Text.RegularExpressions.Regex.IsMatch(f,@"^[a-zA-Z]\d+$")) continue;
                    var tol=dd.GetDimension2(0).Tolerance;
                    double l=tol.GetMinValue(),h=tol.GetMaxValue();
                    dd.SetText((int)swDimensionTextParts_e.swDimensionTextSuffix,"");
                    tol.Type=(int)swTolType_e.swTolFITWITHTOL;
                    bool hole=Char.IsUpper(f[0]);
                    bool set=tol.SetFitValues(hole?f:"",hole?"":f);
                    Require(set && Math.Abs(tol.GetMinValue()-l)<1e-9 && Math.Abs(tol.GetMaxValue()-h)<1e-9,
                        "Native fit changed tolerance "+a.GetName());
                    tol.ShowParenthesis=true;
                    dd.ShowTolParenthesis=true;
                    log.WriteLine("GB FIT "+a.GetName()+" "+f+" set="+set+" values="+tol.GetMinValue()+"/"+tol.GetMaxValue()+" expected="+l+"/"+h);
                }
                for(var a=v.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    var g=a.GetSpecificAnnotation() as IGtol;
                    if(g==null)continue;
                    var frame=(IGtolFrame)g.GetFrame(1)??(IGtolFrame)g.GetFrame(0);
                    string xml=frame.GetSymbolXml();
                    if(!xml.Contains("IGTOL-SRUN"))continue;
                    var letters=System.Text.RegularExpressions.Regex.Matches(xml,@"<DatumLetter>([^<]+)</DatumLetter>");
                    if(letters.Count!=2){log.WriteLine("GB DATUM unparsed "+xml);continue;}
                    var pair=letters[0].Groups[1].Value+"-"+letters[1].Groups[1].Value;
                    string updated=System.Text.RegularExpressions.Regex.Replace(xml,"<Datums>.*?</Datums>",
                        "<DatumDetail><DatumLetter>"+pair+"</DatumLetter></DatumDetail>");
                    log.WriteLine("GB SET "+frame.SetSymbolXml(updated));
                    log.WriteLine("GB DATUM "+frame.GetSymbolXml());
                }
                var section=v.GetSection() as IDrSection;
                if(section!=null)
                {
                    AxisMark(doc,drawing,v,log);
                    string before=section.GetLabel();
                    section.SetLabel2(plan.SectionLetter(before+"-"+before));
                    log.WriteLine("GB SECTION "+before+" to "+section.GetLabel());
                    var at=(double[])v.Position;
                    var box=(double[])v.GetOutline();
                    for(var ann=v.GetFirstAnnotation3();ann!=null;ann=ann.GetNext3())
                    {
                        var n=ann.GetSpecificAnnotation() as INote;
                        if(n!=null && ann.GetLeaderCount()==0)
                            log.WriteLine("GB TITLE "+ann.SetPosition2(at[0],box[3]+0.005,0));
                    }
                }
                log.Flush();
            }
            doc.ForceRebuild3(false);
            AnnotationGeometry.PlaceDatumsAndFinish(main,parameterJson,log);
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                var bounds=(double[])view.GetOutline();
                Require(bounds!=null && bounds.Length>=4 && bounds[2]>bounds[0] && bounds[3]>bounds[1],
                    "Invalid outline for "+view.Name);
                var origin=(double[])view.Position;
                if(view!=main && plan.Slots.Length>0)
                {
                    var targets=plan.Identify(view,true);
                    for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                    {
                        if(!targets.ContainsKey(a.GetName())) continue;
                        var finish=targets[a.GetName()];
                        if(finish.kind=="side")
                        {
                            // Approach the wall through the slot opening.
                            var lip=plan.Project(view,finish);
                            Require(a.SetPosition2(lip.Hi+0.026,lip.Y-finish.side*0.005,0),"Cannot place side finish.");
                            continue;
                        }
                        if(finish.kind!="floor") continue;
                        var spot=(double[])a.GetPosition();
                        Require(a.SetPosition2(spot[0]+0.013,spot[1],0),"Cannot clear key width witness.");
                    }
                }
                foreach(var dim in SectionDimensions(view))
                {
                    var ann=(IAnnotation)dim.GetAnnotation();
                    var pos=(double[])ann.GetPosition();
                    if(ann.GetName().StartsWith("KeyDepth"))
                        Require(ann.SetPosition2(origin[0],pos[1]-0.003,0),"Depth text placement failed");
                    else
                    {
                        dim.CenterText=false;
                        Require(ann.SetPosition2(pos[0],origin[1]-0.039,0),"External slot text placement failed");
                    }
                }
                var ids=plan.Identify(view,false);
                var radial=new System.Collections.Generic.List<IAnnotation>();
                for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    if(a.GetType()!=(int)swAnnotationType_e.swGTol) continue;
                    var g=(IGtol)a.GetSpecificAnnotation();
                    var frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
                    var xml=frame.GetSymbolXml();
                    if(xml.Contains("SYMMETRY"))
                    {
                        log.WriteLine("Preserve symmetry frame position attached to slot width dimension.");
                    }
                    else if(xml.Contains("IGTOL-SRUN") && ids[a.GetName()].kind=="face")
                        PlaceFrame(a,bounds,0.91,-0.002,log);
                    else if(xml.Contains("IGTOL-SRUN"))
                        radial.Add(a);
                    else if(xml.Contains("IGTOL-CYL") && ((double[])a.GetPosition())[0]<((double[])view.Position)[0])
                        PlaceFrame(a,bounds,0.44,-0.008,log);
                    Require(!a.IsDangling() && a.GetAttachedEntityCount3()>0,"Layout correction detached a frame.");
                }
                if(radial.Count>0)
                {
                    // The left and right frames retain their order when the view translates.
                    Require(radial.Count==2,"Expected a radial runout pair in "+view.Name);
                    radial.Sort((a,b)=>((double[])a.GetPosition())[0].CompareTo(((double[])b.GetPosition())[0]));
                    PlaceFrame(radial[0],bounds,0.055,0.012,log);
                    PlaceFrame(radial[1],bounds,0.516,0.011,log);
                }
            }
            var frames=plan.Identify(main,false);
            double outerTip=Double.NegativeInfinity;
            for(var a=main.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                if(frames.ContainsKey(a.GetName()) && frames[a.GetName()].symbol=="CYL")
                    outerTip=Math.Max(outerTip,((double[])((IDisplayData)a.GetDisplayData()).GetArrowHeadAtIndex2(0))[0]);
            for(var a=main.GetFirstAnnotation3();a!=null;a=a.GetNext3())
            {
                if(!(a.GetSpecificAnnotation() is IGtol)) continue;
                var data=(IDisplayData)a.GetDisplayData();
                var h=(double[])data.GetArrowHeadAtIndex2(0);
                var p=(double[])a.GetLeaderPointsAtIndex(0);
                var at=(double[])a.GetPosition();
                var target=frames[a.GetName()];
                bool face=target.kind=="face";
                int j=Math.Abs(h[0]-p[0])+Math.Abs(h[1]-p[1])<1e-6?p.Length-3:0;
                int axis=face?1:0;
                at[axis]+=h[axis]-p[j+axis];
                // Route inside the available gap without shortening the arrow or
                // moving either attachment. The rotated frame grows upward from
                // its origin. A perpendicular bend keeps the last leg horizontal.
                if(face && outerTip>h[0] && at[0]>h[0])
                {
                    var g=(IGtol)a.GetSpecificAnnotation();
                    double width=0;
                    for(int n=0;n<data.GetLineCount();n++)
                    {
                        var edge=(double[])data.GetLineAtIndex3(n);
                        width=Math.Max(width,Math.Max(edge[4],edge[7])-at[0]);
                    }
                    Require(width>0,"Missing runout frame width.");
                    g.Angle=Math.PI/2;
                    Require(a.SetLeader3((int)swLeaderStyle_e.swBENT,a.GetLeaderSide(),false,true,false,false)==0,
                        "Cannot bend the face runout leader.");
                    at[0]=h[0]+(outerTip-h[0])*0.4;
                    at[1]=h[1]-width-0.007;
                }
                log.WriteLine("GB NORMAL "+target.id+" "+a.SetPosition2(at[0],at[1],0));
            }
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild final correction.");
            AnnotationGeometry.Validate(drawing, parameterJson, log, "REBUILT");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save final correction.");
            foreach(var item in names)
            {
                if(item.Key.Name==item.Value) continue;
                var position=baseline[item.Value];
                baseline.Remove(item.Value);
                baseline.Add(item.Key.Name,position);
            }
            DrawingLayout.Compare(drawing, log, baseline);
        }
        finally
        {
            string title = Call(log, "IModelDoc2.GetTitle", () => doc.GetTitle());
            var docs = (Array)Call(log, "ISldWorks.GetDocuments", () => app.GetDocuments());
            int matches = 0;
            bool owned = false;
            foreach (IModelDoc2 item in docs)
            {
                if (!String.Equals(title, item.GetTitle(), StringComparison.OrdinalIgnoreCase)) continue;
                matches++;
                owned |= Object.ReferenceEquals(doc, item);
            }
            Require(matches == 1 && owned, "Refusing to close an ambiguously titled document.");
            Call(log, "ISldWorks.CloseDoc", () => { app.CloseDoc(title); return true; });
        }
    }
}




