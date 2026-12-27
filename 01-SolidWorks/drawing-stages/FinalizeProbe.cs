using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class FinalizeProbe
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
            IView detail=null;
            for (var v=main;v!=null;v=(IView)v.GetNextView()) if(v.Type==3) detail=v;
            Require(detail!=null && drawing.ActivateView(detail.Name),"Missing x=132 detail.");
            var math=(IMathUtility)app.GetMathUtility();
            var center=(IMathPoint)math.CreatePoint(new[]{0.1315,0.0,-0.031435});
            var pos=(double[])((IMathPoint)center.MultiplyTransform(detail.ModelToViewTransform)).ArrayData;
            var cp=(double[])detail.Position;
            doc.ClearSelection2(true);
            bool selected=doc.Extension.SelectByID2("","SILHOUETTE",pos[0],pos[1],0,false,0,null,0)
                || doc.Extension.SelectByID2("","EDGE",pos[0],pos[1],0,false,0,null,0);
            if(!selected)
            {
                foreach(IEdge edge in (Array)detail.GetVisibleEntities2(null,(int)swViewEntityType_e.swViewEntityType_Edge))
                {
                    var curve=(ICurve)edge.GetCurve();
                    if(!curve.IsCircle()) continue;
                    var c=(double[])curve.CircleParams;
                    if(Math.Abs(c[0]-0.132)<1e-7 && Math.Abs(c[6]-0.0325)<1e-7 && detail.SelectEntity(edge,false))
                    {selected=true;break;}
                }
            }
            Require(selected,"Cannot attach detail note to transition geometry.");
            var note=(INote)doc.InsertNote("R1.6");
            var ann=(IAnnotation)note.GetAnnotation();
            Require(ann.SetPosition2(cp[0]+0.020,cp[1]-0.013,0) && ann.GetAttachedEntityCount3()>0 && !ann.IsDangling(),
                "R1.6 note is detached.");
            doc.ClearSelection2(true);
            drawing.ActivateView("");
            var sheetNotes=(Array)sheetView.GetNotes();
            bool removed=false;
            foreach(INote n in sheetNotes)
            {
                if(!n.GetText().Contains("\u4e0d\u7528\u4e8e\u5236\u9020")) continue;
                Require(((IAnnotation)n.GetAnnotation()).Select3(false,null) && doc.Extension.DeleteSelection2(0),
                    "Could not remove outdated verification notice.");
                removed=true;
                break;
            }
            Require(removed,"Verification notice was not found.");
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Final rebuild failed.");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Could not save final drawing copy.");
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



