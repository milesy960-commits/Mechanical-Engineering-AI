using System;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class DwgLayoutProbe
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

    static void Recreate(IModelDoc2 doc,IView view,IAnnotation previous,object entity,string xml,
        string symbol,string value,double x,double y,TextWriter log)
    {
        doc.ClearSelection2(true);
        var silhouette=entity as ISilhouetteEdge;
        var anchor=entity as ISketchPoint;
        if(anchor!=null)
        {
            var sel=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
            sel.View=(View)view;
            Require(anchor.Select4(false,sel),"Cannot select slot-width anchor.");
        }
        else if(silhouette!=null)
        {
            var sel=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
            sel.View=(View)view;
            Require(silhouette.Select2(false,sel),"Cannot select actual silhouette for "+symbol);
        }
        else Require(view.SelectEntity(entity,false),"Cannot select actual model edge for "+symbol);
        var native=Call(log,"InsertGtol "+symbol,()=>(IGtol)doc.InsertGtol());
        Require(native!=null,"Could not recreate "+symbol);
        if(native.CanConvertFormat())
        {
            native.SetFrameSymbols2(1,"<IGTOL-"+symbol+">",false,"",false,"","","","");
            native.SetFrameValues2(1,value,"","","","");
            Require(native.ConvertFormat()==0,"Could not convert tolerance frame.");
        }
        var f=(IGtolFrame)native.GetFrame(1) ?? (IGtolFrame)native.GetFrame(0);
        Require(f!=null && f.SetSymbolXml(xml),"Could not preserve frame values.");
        var ann=(IAnnotation)native.GetAnnotation();
        Require(ann.SetPosition2(x,y,0) && !ann.IsDangling() && ann.GetAttachedEntityCount3()>0,"New frame is not attached.");
        doc.ClearSelection2(true);
        Require(previous.Select3(false,null) && doc.Extension.DeleteSelection2(0),"Could not remove original frame.");
    }

    public static void Run(string path, TextWriter log,string parameterJson)
    {
        var app = DrawingLayout.Application();
        Require(Call(log, "GetOpenDocumentByName", () => app.GetOpenDocumentByName(path)) == null,
            "The drawing copy is already open.");
        int errors = 0, warnings = 0;
        var doc = Call(log, "ISldWorks.OpenDoc6", () => app.OpenDoc6(path,
            (int)swDocumentTypes_e.swDocDRAWING, (int)swOpenDocOptions_e.swOpenDocOptions_Silent,
            "", ref errors, ref warnings));
        Require(doc != null && errors == 0, "Cannot open the new drawing copy: " + errors);
        try
        {
            string opened = Call(log, "IModelDoc2.GetPathName", () => doc.GetPathName());
            Require(String.Equals(path, opened, StringComparison.OrdinalIgnoreCase), "Unexpected document path.");
            var drawing = (IDrawingDoc)doc;
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            var plan=LeaderPlan.Load(parameterJson);
            string[] tolDimensions={"D1","D4","D3","D7"};
            double[] frameX={0.143,0.326,0.224,0.463};
            int count=0;
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                drawing.ActivateView(view.Name);
                var frames=new List<IAnnotation>();
                for(var item=view.GetFirstAnnotation3();item!=null;item=item.GetNext3())
                    if(item.GetType()==(int)swAnnotationType_e.swGTol) frames.Add(item);
                var ids=plan.Identify(view,false);
                foreach(var a in frames)
                {
                    if(a.GetType()!=(int)swAnnotationType_e.swGTol) continue;
                    var g=(IGtol)a.GetSpecificAnnotation();
                    var f=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
                    string data=f.GetSymbolXml();
                    bool sym=data.Contains("SYMMETRY");
                    var t=sym?null:ids[a.GetName()];
                    if(!sym && t.kind=="face") continue;
                    int mi=sym?-1:Array.IndexOf(tolDimensions,"D"+t.segment);
                    string value=LeaderPlan.Value(data).ToString("0.000",System.Globalization.CultureInfo.InvariantCulture);
                    string dimName=sym?(view.Name.EndsWith("A-A")?"KeyWidthA":"KeyWidthB"):tolDimensions[mi];
                    IDisplayDimension match=null;
                    for(var d=view.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
                        if(((IAnnotation)d.GetAnnotation()).GetName()==dimName){match=d;break;}
                    Require(match!=null,"Missing source dimension " + dimName);
                    var parents=(Array)((IAnnotation)match.GetAnnotation()).GetAttachedEntities3();
                    Require(parents!=null && parents.Length==2,"No valid model geometry for "+dimName);
                    if(sym)
                    {
                        // A free leader attachment snaps back to the model edge on rebuild.
                        // Keep the anchor in the section view, exactly on the width arrow.
                        var data2=(IDisplayData)((IAnnotation)match.GetAnnotation()).GetDisplayData();
                        Require(data2.GetArrowHeadCount()==2,"Missing width arrows for "+dimName);
                        var lo=(double[])data2.GetArrowHeadAtIndex2(0);
                        var hi=(double[])data2.GetArrowHeadAtIndex2(1);
                        Require(Math.Abs(lo[0]-hi[0])<1e-6,"Expected vertical slot width.");
                        double x=hi[0], y=Math.Max(lo[1],hi[1]);
                        var origin=(double[])view.Position;
                        var scale=view.ScaleDecimal;
                        Require(scale>0 && drawing.ActivateView(view.Name),"Cannot activate section view.");
                        doc.ClearSelection2(true);
                        var manager=doc.SketchManager;
                        var old=manager.AddToDB;
                        ISketchPoint anchor;
                        try
                        {
                            manager.AddToDB=true; // do not snap to the closest model vertex
                            anchor=manager.CreatePoint((x-origin[0])/scale,(y-origin[1])/scale,0);
                        }
                        finally { manager.AddToDB=old; }
                        Require(anchor!=null,"Cannot create the width reference in "+view.Name);
                        log.WriteLine("Symmetry view point {0} mm={1:F4},{2:F4}",dimName,x*1000,y*1000);
                        Recreate(doc,view,a,anchor,data,"SYMMETRY",value,
                            x,y+0.024,log);
                    }
                    else
                    {
                        bool runout=t.symbol=="SRUN";
                        var target=plan.Anchor(doc,view,t,log);
                        Recreate(doc,view,a,target,data,runout?"SRUN":"CYL",value,
                            frameX[mi],mi==1?0.183:0.191,log);
                        count++;
                    }
                    log.WriteLine("Separated frame "+dimName);
                }
            }
            Require(count==4,"Unexpected frame count.");
            drawing.ActivateView("");
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild corrected layout.");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save corrected layout.");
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




