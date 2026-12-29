using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class AnnotationProbe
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

    static double[] Pt(IMathUtility math, IView view, double x, double y, double z)
    {
        var p = (IMathPoint)math.CreatePoint(new[] { x, y, z });
        return (double[])((IMathPoint)p.MultiplyTransform(view.ModelToViewTransform)).ArrayData;
    }
    static void Bilateral(IDisplayDimension d, string fit, double low, double high)
    {
        var t = d.GetDimension2(0).Tolerance;
        t.Type = (int)swTolType_e.swTolBILAT;
        Require(t.SetValues(low, high), "Cannot set tolerance " + fit);
        if (!String.IsNullOrEmpty(fit))
            d.SetText((int)swDimensionTextParts_e.swDimensionTextSuffix, " " + fit);
        Require(Math.Abs(t.GetMinValue() - low) < 1e-7 && Math.Abs(t.GetMaxValue() - high) < 1e-7,
            "Tolerance limits did not read back for " + fit);
    }
    static void Check(IDisplayDimension d, string name, double expected)
    {
        Require(d != null, "No dimension generated for " + name);
        var a = (IAnnotation)d.GetAnnotation();
        double v = d.GetDimension2(0).SystemValue;
        Require(Math.Abs(v - expected) < 1e-7 && !a.IsDangling() && !d.GetOverride(),
            "Wrong or nonassociative result for " + name + ": " + v);
        Require(a.SetName(name), "Cannot identify " + name);
    }
    static void SectionDimensions(IModelDoc2 doc, IDrawingDoc drawing, IMathUtility math, IView view,
        string label, double x, double nominalDiameter, double width, double depth, double n9, TextWriter log)
    {
        var edges = view.GetVisibleEntities2(null, (int)swViewEntityType_e.swViewEntityType_Edge) as Array;
        Require(edges != null, "No section edges.");
        IEdge floor = null, plus = null, minus = null, outline = null;
        foreach (IEdge e in edges)
        {
            var c = (ICurve)e.GetCurve();
            if (c.IsCircle() && Math.Abs(((double[])c.CircleParams)[6] * 2 - nominalDiameter) < 1e-7)
            { outline = e; continue; }
            if (!c.IsLine()) continue;
            var a = (double[])((IVertex)e.GetStartVertex()).GetPoint();
            var b = (double[])((IVertex)e.GetEndVertex()).GetPoint();
            if (Math.Abs(a[1] - b[1]) < 1e-7 && Math.Abs(a[2] - b[2]) > 1e-7) floor = e;
            if (Math.Abs(a[2] - b[2]) < 1e-7 && Math.Abs(Math.Abs(a[2]) - width / 2) < 1e-7)
            { if (a[2] > 0) plus = e; else minus = e; }
        }
        Require(floor != null && plus != null && minus != null && outline != null, "Incomplete section geometry " + label);
        Require(drawing.ActivateView(view.Name), "Could not activate section " + label);
        var position = Pt(math, view, x, 0, 0);
        doc.ClearSelection2(true);
        Require(view.SelectEntity(plus, false) && view.SelectEntity(minus, true), "Cannot select keyway sides.");
        var w = (IDisplayDimension)doc.AddVerticalDimension2(position[0] + nominalDiameter * 0.88, position[1], 0);
        Check(w, "KeyWidth" + label, width);
        Bilateral(w, "N9", n9, 0);
        doc.ClearSelection2(true);
        Require(view.SelectEntity(floor, false) && view.SelectEntity(outline, true), "Cannot select keyway floor and outer circle.");
        var d = (IDisplayDimension)doc.AddHorizontalDimension2(position[0], position[1] - nominalDiameter * 0.72, 0);
        Require(d != null, "Cannot dimension keyway depth.");
        var value = d.GetDimension2(0);
        for (int i = 1; i <= 2 && Math.Abs(value.SystemValue - (nominalDiameter-depth)) > 1e-7; i++)
            value.SetArcEndCondition(i, (int)swArcEndCondition_e.swArcEndConditionMax);
        Check(d, "KeyDepth" + label, nominalDiameter - depth);
        Bilateral(d, "", -0.0002, 0);
        log.WriteLine("Section " + label + " verified widths and d-t depths.");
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
            int toggle = (int)swUserPreferenceToggle_e.swInputDimValOnCreate;
            bool prior = app.GetUserPreferenceToggle(toggle);
            app.SetUserPreferenceToggle(toggle,false);
            try
            {
                for (var v=main; v!=null; v=(IView)v.GetNextView())
                {
                    if(v.Name.EndsWith("A-A")) SectionDimensions(doc,drawing,math,v,"A",0.04,0.055,0.016,0.006,-0.000043,log);
                    if(v.Name.EndsWith("B-B")) SectionDimensions(doc,drawing,math,v,"B",0.234,0.070,0.020,0.0075,-0.000052,log);
                }
                for (var dim=main.GetFirstDisplayDimension5();dim!=null;dim=dim.GetNext5())
                {
                    var name=((IAnnotation)dim.GetAnnotation()).GetName();
                    switch(name)
                    {
                        case "D1": Bilateral(dim,"k6",0.000002,0.000021);break;
                        case "D3":
                        case "D7": Bilateral(dim,"m6",0.000011,0.000030);break;
                        case "D4": Bilateral(dim,"n6",0.000020,0.000039);break;
                    }
                }
                Require(Call(log, "IModelDoc2.Save3", () => doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                    ref errors, ref warnings)) && errors==0, "Could not save annotation probe.");
            }
            finally {app.SetUserPreferenceToggle(toggle,prior);}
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



