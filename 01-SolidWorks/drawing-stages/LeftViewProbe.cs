using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class LeftViewProbe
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
            var mainPosition = Call(log, "IView.Position.get", () => (double[])main.Position);
            Call(log, "IView.Position.set", () => { main.Position = new[] { mainPosition[0] - 0.024, mainPosition[1] }; return true; });
            var outline = Call(log, "IView.GetOutline", () => (double[])main.GetOutline());
            var extension = Call(log, "IModelDoc2.Extension", () => doc.Extension);
            string mainName = Call(log, "IView.Name", () => main.Name);
            Require(Call(log, "SelectByID2 DRAWINGVIEW", () => extension.SelectByID2(
                mainName, "DRAWINGVIEW", 0, 0, 0, false, 0, null, 0)), "Cannot select main view.");
            var end = Call(log, "IDrawingDoc.CreateUnfoldedViewAt3", () =>
                drawing.CreateUnfoldedViewAt3(outline[2] + 0.052, mainPosition[1], 0, false)) as IView;
            Require(end != null, "Projected view creation returned null.");
            var t = Call(log, "IView.ModelToViewTransform", () => (double[])end.ModelToViewTransform.ArrayData);
            var p = Call(log, "End view position", () => (double[])end.Position);
            var extents = Call(log, "End view bounds", () => (double[])end.GetOutline());
            log.WriteLine("End view transform " + String.Join(",", t) + "; position " + String.Join(",", p));
            Require(t[2] < -0.99999 && p[0] > outline[2] && Math.Abs(p[1] - mainPosition[1]) < 0.0001 &&
                extents[2] < props[5] - 0.01, "Left-end orientation, alignment, or sheet placement failed.");
            Require(Call(log, "IModelDoc2.Save3", () => doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors, ref warnings)) && errors == 0, "Cannot save the diagnostic drawing.");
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


