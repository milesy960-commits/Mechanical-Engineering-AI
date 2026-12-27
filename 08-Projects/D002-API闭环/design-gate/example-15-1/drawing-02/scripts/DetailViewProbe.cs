using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class DetailViewProbe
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
            var math = Call(log, "ISldWorks.GetMathUtility", () => (IMathUtility)app.GetMathUtility());
            var map = Call(log, "IView.ModelToViewTransform", () => main.ModelToViewTransform);
            var point = Call(log, "IMathUtility.CreatePoint", () => (IMathPoint)math.CreatePoint(new[] { 0.132, 0.0, -0.031 }));
            var projected = Call(log, "IMathPoint.MultiplyTransform", () => (double[])((IMathPoint)point.MultiplyTransform(map)).ArrayData);
            var mainName = Call(log, "IView.Name", () => main.Name);
            Require(Call(log, "IDrawingDoc.ActivateView", () => drawing.ActivateView(mainName)), "Cannot activate main view.");
            Call(log, "IModelDoc2.ClearSelection2", () => { doc.ClearSelection2(true); return true; });
            var sketch = Call(log, "IView.GetSketch", () => (ISketch)main.GetSketch());
            var transform = Call(log, "ISketch.ModelToSketchTransform", () => sketch.ModelToSketchTransform);
            var local = Call(log, "Convert detail center to view sketch", () => (double[])((IMathPoint)((IMathPoint)math.CreatePoint(
                new[] { projected[0], projected[1], 0.0 })).MultiplyTransform(transform)).ArrayData);
            var sk = Call(log, "IModelDoc2.SketchManager", () => doc.SketchManager);
            bool old = Call(log, "ISketchManager.AddToDB.get", () => sk.AddToDB);
            ISketchSegment circle;
            try
            {
                Call(log, "ISketchManager.AddToDB.set", () => { sk.AddToDB = true; return true; });
                circle = Call(log, "ISketchManager.CreateCircleByRadius", () => sk.CreateCircleByRadius(local[0], local[1], 0, 0.009));
            }
            finally { Call(log, "Restore AddToDB", () => { sk.AddToDB = old; return true; }); }
            Require(circle != null && Call(log, "ISketchSegment.Select4", () => circle.Select4(false, null)), "Cannot select detail circle.");
            var detail = Call(log, "IDrawingDoc.CreateDetailViewAt3", () =>
                (IView)drawing.CreateDetailViewAt3(props[5] * 0.67, props[6] * 0.30, 0, 0, 2, 1, "C", 1, false));
            Require(detail != null, "Could not create the x=132 detail.");
            var detailScale = Call(log, "IView.ScaleDecimal", () => detail.ScaleDecimal);
            Require(Math.Abs(detailScale - 2) < 0.001, "Unexpected detail scale.");
            Call(log, "IDrawingDoc.ActivateView sheet", () => drawing.ActivateView(""));
            Call(log, "IModelDoc2.ViewZoomtofit2", () => { doc.ViewZoomtofit2(); return true; });
            Call(log, "IModelDoc2.GraphicsRedraw2", () => { doc.GraphicsRedraw2(); return true; });
            var preview = Path.Combine(Path.GetDirectoryName(path), "auxiliary-layout-probe.bmp");
            Require(Call(log, "IModelDoc2.SaveBMP", () => doc.SaveBMP(preview, 1800, 1300)), "Could not capture auxiliary layout.");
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



