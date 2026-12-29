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
        if(silhouette!=null)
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

    public static void Run(string path, TextWriter log)
    {
        ISldWorks app;
        try { app = Call(log, "Marshal.GetActiveObject", () => (ISldWorks)Marshal.GetActiveObject("SldWorks.Application.31")); }
        catch (COMException e)
        {
            if (e.ErrorCode != unchecked((int)0x800401E3)) throw;
            log.WriteLine(DateTimeOffset.Now.ToString("o") + " GetActiveObject returned MK_E_UNAVAILABLE");
            app = Call(log, "Activator.CreateInstance", () =>
                (ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID("SldWorks.Application.31", true)));
        }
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
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            string[] tolDimensions={"D1","D4","D3","D7"};
            var mainOutline = (double[])main.GetOutline();
            var math = (IMathUtility)app.GetMathUtility();
            int mi=0;
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                drawing.ActivateView(view.Name);
                var frames=new List<IAnnotation>();
                for(var item=view.GetFirstAnnotation3();item!=null;item=item.GetNext3())
                    if(item.GetType()==(int)swAnnotationType_e.swGTol) frames.Add(item);
                foreach(var a in frames)
                {
                    if(a.GetType()!=(int)swAnnotationType_e.swGTol) continue;
                    var g=(IGtol)a.GetSpecificAnnotation();
                    var f=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
                    string data=f.GetSymbolXml();
                    bool sym=data.Contains("SYMMETRY");
                    if(!sym && data.Contains("0.015")) continue;
                    string dimName=sym?(view.Name.EndsWith("A-A")?"KeyWidthA":"KeyWidthB"):tolDimensions[mi];
                    IDisplayDimension match=null;
                    for(var d=view.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
                        if(((IAnnotation)d.GetAnnotation()).GetName()==dimName){match=d;break;}
                    Require(match!=null,"Missing source dimension " + dimName);
                    var parents=(Array)((IAnnotation)match.GetAnnotation()).GetAttachedEntities3();
                    Require(parents!=null && parents.Length==2,"No valid model geometry for "+dimName);
                    if(sym)
                    {
                        var target=parents.GetValue(0);
                        var o=(double[])view.GetOutline();
                        Recreate(doc,view,a,target,data,"SYMMETRY",dimName=="KeyWidthA"?"0.012":"0.015",
                            o[2]+0.012,o[3]-0.022,log);
                    }
                    else
                    {
                        object target=parents.GetValue(0);
                        ISilhouetteEdge chosenSil=null;
                        for(int i=0;i<parents.Length;i++)
                        {
                            var sil=parents.GetValue(i) as ISilhouetteEdge;
                            if(sil!=null && ((double[])sil.GetStartPoint().ArrayData)[2]>0) { target=sil; chosenSil=sil; }
                        }
                        // Compute frame position relative to the attached cylinder
                        // segment's projected X and the main view's lower outline.
                        double anchorX;
                        if (chosenSil != null)
                        {
                            var s0 = (double[])chosenSil.GetStartPoint().ArrayData;
                            var s1 = (double[])chosenSil.GetEndPoint().ArrayData;
                            var mid = (IMathPoint)math.CreatePoint(new[] { (s0[0]+s1[0])/2.0, (s0[1]+s1[1])/2.0, (s0[2]+s1[2])/2.0 });
                            var proj = (double[])((IMathPoint)mid.MultiplyTransform(view.ModelToViewTransform)).ArrayData;
                            anchorX = proj[0];
                        }
                        else
                        {
                            anchorX = ((double[])((IAnnotation)match.GetAnnotation()).GetPosition())[0];
                        }
                        double frameY = mainOutline[1] - (mi == 1 ? 0.024 : (mi == 3 ? 0.028 : 0.014));
                        double frameX = (mi == 3) ? anchorX + 0.014 : anchorX;
                        bool runout=mi<2;
                        log.WriteLine("Relative frame " + dimName + " pos=" + frameX + "," + frameY +
                            " mainOutline=" + String.Join(",", mainOutline));
                        Recreate(doc,view,a,target,data,runout?"SRUN":"CYL",runout?"0.025":"0.005",
                            frameX,frameY,log);
                        mi++;
                    }
                    log.WriteLine("Separated frame "+dimName);
                }
            }
            Require(mi==4,"Unexpected frame count.");
            drawing.ActivateView("");
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild corrected layout.");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save corrected layout.");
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




