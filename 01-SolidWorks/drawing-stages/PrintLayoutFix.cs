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
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                var bounds=(double[])view.GetOutline();
                for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    if(a.GetType()!=(int)swAnnotationType_e.swGTol) continue;
                    var g=(IGtol)a.GetSpecificAnnotation();
                    var frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
                    var xml=frame.GetSymbolXml();
                    var p=(double[])a.GetPosition();
                    if(xml.Contains("SYMMETRY"))
                    {
                        // GdtProbe attaches this frame to the slot-width
                        // dimension and places it on the same extension line.
                        // Do not move it here, which would sever visual
                        // alignment with the selected width dimension.
                        log.WriteLine("Preserve symmetry frame position attached to slot width dimension.");
                    }
                    else if(xml.Contains("0.015"))
                    {
                        // Axial runout belongs below the right shoulder. Keep
                        // it clear of D7 and the Ra2 leader.
                        Require(a.SetPosition2(0.420,0.205,0),"Cannot move axial runout frame.");
                    }
                    else if(xml.Contains("0.025") && p[0]>0.25)
                        Require(a.SetPosition2(0.282,0.195,0),"Cannot separate gear frame from section arrow.");
                    else if(xml.Contains("0.025"))
                        Require(a.SetPosition2(0.080,0.197,0),"Cannot separate coupling frame from witness line.");
                    Require(!a.IsDangling() && a.GetAttachedEntityCount3()>0,"Layout correction detached a frame.");
                }
            }
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild final correction.");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save final correction.");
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




