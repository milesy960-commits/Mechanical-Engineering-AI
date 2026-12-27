using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class HoleAnnotationProbe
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

    static void AddHoleNote(IModelDoc2 doc,IView view,IEdge edge,string text,double x,double y)
    {
        doc.ClearSelection2(true);
        Require(view.SelectEntity(edge,false),"Cannot attach hole note to its true edge.");
        var note=(INote)doc.InsertNote(text);
        Require(note!=null,"Failed to create hole specification note.");
        var ann=(IAnnotation)note.GetAnnotation();
        Require(ann.SetPosition2(x,y,0) && !ann.IsDangling() && ann.GetAttachedEntityCount3()>0,
            "Hole specification lost its model-edge attachment.");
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
            var math = Call(log, "ISldWorks.GetMathUtility", () => (IMathUtility)app.GetMathUtility());
            var end = (IView)main.GetNextView();
            Require(drawing.ActivateView(end.Name), "Cannot activate left-end view.");
            var pos = (double[])end.Position;
            var edges = (Array)end.GetVisibleEntities2(null, (int)swViewEntityType_e.swViewEntityType_Edge);
            IEdge pin = null, tap = null;
            foreach(IEdge e in edges)
            {
                var curve = (ICurve)e.GetCurve();
                if (!curve.IsCircle()) continue;
                var c = (double[])curve.CircleParams;
                if (Math.Abs(c[0]) > 1e-7 || Math.Abs(c[2]) > 1e-7) continue;
                if (Math.Abs(c[1] + 0.016) < 1e-7 && Math.Abs(c[6] - 0.002) < 1e-7) pin=e;
                if (Math.Abs(c[1]) < 1e-7 && Math.Abs(c[6] - 0.0034) < 1e-7) tap=e;
            }
            Require(pin != null && tap != null, "Could not match both actual hole edges.");
            AddHoleNote(doc,end,tap,"M8  \u6709\u6548\u6df1 18\n\u03a66.8 \u5e95\u5b54\u603b\u6df1 23",pos[0]+0.012,pos[1]+0.060);
            AddHoleNote(doc,end,pin,"\u03a64 H7 (+0.012/0)  \u6df1 10",pos[0]-0.037,pos[1]-0.056);
            doc.ClearSelection2(true);
            Require(end.SelectEntity(pin,false) && end.SelectEntity(tap,true),"Cannot select hole centers.");
            int opt=(int)swUserPreferenceToggle_e.swInputDimValOnCreate;
            bool old=app.GetUserPreferenceToggle(opt);
            try
            {
                app.SetUserPreferenceToggle(opt,false);
                var d=(IDisplayDimension)doc.AddHorizontalDimension2(pos[0]-0.008,pos[1]-0.069,0);
                Require(d != null && Math.Abs(d.GetDimension2(0).SystemValue - 0.016) < 1e-7 && !d.GetOverride(),
                    "The pin offset must read 16 mm.");
                Require(((IAnnotation)d.GetAnnotation()).SetName("PinOffset"), "Cannot identify pin offset.");
            }
            finally { app.SetUserPreferenceToggle(opt,old); }
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Could not save the hole annotations.");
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



