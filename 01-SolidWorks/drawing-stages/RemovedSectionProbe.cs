using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class RemovedSectionProbe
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

    public static void Run(string path, string label, double x, double column, TextWriter log)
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
            var point = Call(log, "IMathUtility.CreatePoint", () => (IMathPoint)math.CreatePoint(new[] { x, 0.0, 0.0 }));
            var projected = Call(log, "IMathPoint.MultiplyTransform", () => (double[])((IMathPoint)point.MultiplyTransform(map)).ArrayData);
            var outline = Call(log, "IView.GetOutline", () => (double[])main.GetOutline());
            var mainName = Call(log, "IView.Name", () => main.Name);
            Require(Call(log, "IDrawingDoc.ActivateView", () => drawing.ActivateView(mainName)), "Cannot activate main view.");
            Call(log, "IModelDoc2.ClearSelection2", () => { doc.ClearSelection2(true); return true; });
            var sketch = Call(log, "IView.GetSketch", () => (ISketch)main.GetSketch());
            var transform = Call(log, "ISketch.ModelToSketchTransform", () => sketch.ModelToSketchTransform);
            var low = Call(log, "Transform lower cut point", () => (double[])((IMathPoint)((IMathPoint)math.CreatePoint(
                new[] { projected[0], outline[1] - 0.004, 0.0 })).MultiplyTransform(transform)).ArrayData);
            var high = Call(log, "Transform upper cut point", () => (double[])((IMathPoint)((IMathPoint)math.CreatePoint(
                new[] { projected[0], outline[3] + 0.004, 0.0 })).MultiplyTransform(transform)).ArrayData);
            var sk = Call(log, "IModelDoc2.SketchManager", () => doc.SketchManager);
            bool previous = Call(log, "ISketchManager.AddToDB.get", () => sk.AddToDB);
            ISketchSegment line;
            try
            {
                Call(log, "ISketchManager.AddToDB.set", () => { sk.AddToDB = true; return true; });
                line = Call(log, "ISketchManager.CreateLine", () => sk.CreateLine(low[0], low[1], 0, high[0], high[1], 0));
            }
            finally { Call(log, "Restore AddToDB", () => { sk.AddToDB = previous; return true; }); }
            Require(line != null && Call(log, "ISketchSegment.Select4", () => line.Select4(false, null)), "Cannot select cut line.");
            int options = (int)(swCreateSectionViewAtOptions_e.swCreateSectionView_NotAligned |
                swCreateSectionViewAtOptions_e.swCreateSectionView_DisplaySurfaceCut |
                swCreateSectionViewAtOptions_e.swCreateSectionView_ScaleWithModel);
            var section = Call(log, "IDrawingDoc.CreateSectionViewAt5", () =>
                drawing.CreateSectionViewAt5(props[5] * column, props[6] * 0.25, 0, label, options, null, 0));
            Require(section != null, "Removed section creation returned null.");
            var cut = Call(log, "IView.GetSection", () => section.GetSection());
            Require(cut != null, "The derived view has no association with a section line.");
            var extents = Call(log, "Removed section outline", () => (double[])section.GetOutline());
            log.WriteLine(label + " bounds " + String.Join(",", extents));
            Require(extents[2] - extents[0] > 0.03 && extents[2] - extents[0] < 0.14 &&
                extents[3] - extents[1] > 0.03 && extents[3] - extents[1] < 0.14,
                "Removed section is not a transverse shaft section.");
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




