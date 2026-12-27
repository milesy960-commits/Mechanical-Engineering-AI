using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class GdtProbe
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

    static IDisplayDimension FindDimension(IView v,string name)
    {
        for(var d=v.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
            if(((IAnnotation)d.GetAnnotation()).GetName()==name) return d;
        throw new InvalidOperationException("Cannot find " + name);
    }
    static double[] Position(IDisplayDimension d) { return (double[])((IAnnotation)d.GetAnnotation()).GetPosition(); }
    static void Pick(IModelDoc2 doc,IDisplayDimension d)
    {
        doc.ClearSelection2(true);
        Require(((IAnnotation)d.GetAnnotation()).Select3(false,null),"Cannot select dimension for native annotation.");
    }
    static void Datum(IModelDoc2 doc, IView v, IDisplayDimension d, string label, double x, double y, TextWriter log)
    {
        doc.ClearSelection2(true);
        var refs=(Array)((IAnnotation)d.GetAnnotation()).GetAttachedEntities3();
        Require(refs!=null && refs.Length>0,"No model entity for datum.");
        object edge=refs.GetValue(0);
        var sil=edge as ISilhouetteEdge;
        if(sil!=null)
        {
            var sel=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
            sel.View=(View)v;
            Require(sil.Select2(false,sel),"Could not select cylindrical generator for datum.");
        }
        else Require(v.SelectEntity(edge,false),"Could not select cylindrical surface edge for datum.");
        var datum = Call(log,"InsertDatumTag2 "+label,()=>(IDatumTag)doc.InsertDatumTag2());
        Require(datum!=null,"Could not create datum "+label);
        Require(datum.SetText(0,label),"Could not set datum letter "+label);
        var ann=(IAnnotation)datum.GetAnnotation();
        bool moved=ann.SetPosition2(x,y,0);
        int attached=ann.GetAttachedEntityCount3();
        bool dangling=ann.IsDangling();
        log.WriteLine("Annotation moved="+moved+", attachments="+attached+", dangling="+dangling);
        Require(!dangling && attached>0,
            "Datum is not attached: "+label);
    }
    static string DatumXml(params string[] labels)
    {
        if(labels.Length==0) return "";
        string tags="";
        foreach(string label in labels) tags+="<DatumDetail><DatumLetter>"+label+"</DatumLetter></DatumDetail>";
        if(labels.Length>1) tags="<Datums><SubDatums>"+tags+"</SubDatums></Datums>";
        return "<DatumCompartment>"+tags+"</DatumCompartment>";
    }
    static void Tolerance(IModelDoc2 doc,string symbol,string mm,double x,double y,TextWriter log,params string[] datums)
    {
        var g = Call(log,"InsertGtol "+symbol,()=>(IGtol)doc.InsertGtol());
        Require(g!=null,"Could not create geometric tolerance "+symbol);
        if (g.CanConvertFormat())
        {
            g.SetFrameSymbols2(1,"<IGTOL-"+symbol+">",false,"",false,"","","","");
            g.SetFrameValues2(1,mm,"",datums.Length==0?"":String.Join("-",datums),"","");
            log.WriteLine("ConvertFormat status "+g.ConvertFormat());
        }
        var frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
        if(frame==null)
        {
            Require(g.AddFrame(),"Could not create first tolerance frame.");
            frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
        }
        string xml="<GtolFrame><ToleranceSymbol>IGTOL-"+symbol+"</ToleranceSymbol><ToleranceRangeInfo><PrimaryToleranceValue>"+
            mm+"</PrimaryToleranceValue></ToleranceRangeInfo>"+DatumXml(datums)+"</GtolFrame>";
        Require(frame!=null && Call(log,"SetSymbolXml "+symbol,()=>frame.SetSymbolXml(xml)), "Tolerance frame XML rejected "+symbol);
        var actual=frame.GetSymbolXml();
        Require(actual.Contains("IGTOL-"+symbol) && actual.Contains(mm),"Tolerance frame readback mismatch "+symbol);
        foreach(var datum in datums)
            Require(actual.Contains("<DatumLetter>"+datum+"</DatumLetter>"),"Datum letter readback mismatch "+datum);
        var ann=(IAnnotation)g.GetAnnotation();
        bool moved=ann.SetPosition2(x,y,0);
        int attached=ann.GetAttachedEntityCount3();
        bool dangling=ann.IsDangling();
        log.WriteLine("Annotation moved="+moved+", attachments="+attached+", dangling="+dangling);
        Require(!dangling && attached>0,
            "Tolerance frame is not attached: "+symbol);
        log.WriteLine(actual);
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
            Require(drawing.ActivateView(main.Name),"Cannot activate main view for tolerances.");
            var first=FindDimension(main,"D1");
            var bearingLeft=FindDimension(main,"D3");
            var gear=FindDimension(main,"D4");
            var bearingRight=FindDimension(main,"D7");
            var p=Position(bearingLeft); Datum(doc,main,bearingLeft,"A",p[0]+0.016,p[1]+0.013,log);
            p=Position(bearingRight); Datum(doc,main,bearingRight,"B",p[0]+0.016,p[1]+0.013,log);
            var math=(IMathUtility)app.GetMathUtility();
            var point=(IMathPoint)math.CreatePoint(new[] {0.272,0.0,0.0});
            var station=(double[])((IMathPoint)point.MultiplyTransform(main.ModelToViewTransform)).ArrayData;
            doc.ClearSelection2(true);
            Require(doc.Extension.SelectByID2("","EDGE",station[0],station[1]+0.039,0,false,0,null,0),"Could not attach axial datum to shoulder.");
            var c=(IDatumTag)doc.InsertDatumTag2();
            Require(c!=null && c.SetText(0,"C"),"Cannot label axial datum C.");
            var ca=(IAnnotation)c.GetAnnotation();
            Require(ca.SetPosition2(station[0]+0.013,station[1]+0.050,0) && !ca.IsDangling() && ca.GetAttachedEntityCount3()>0,
                "Axial datum C did not attach.");
            p=Position(first); Datum(doc,main,first,"D",p[0]+0.016,p[1]+0.013,log);
            p=Position(gear); Datum(doc,main,gear,"E",p[0]+0.016,p[1]+0.013,log);
            foreach(var d in new[] {first,gear})
            {
                Pick(doc,d); p=Position(d);
                Tolerance(doc,"SRUN","0.025",p[0]+0.018,p[1]-0.007,log,"A","B");
            }
            foreach(var d in new[] {bearingLeft,bearingRight})
            {
                Pick(doc,d); p=Position(d);
                Tolerance(doc,"CYL","0.005",p[0]+0.018,p[1]-0.007,log);
            }
            for(var v=main;v!=null;v=(IView)v.GetNextView())
            {
                if(!v.Name.EndsWith("A-A") && !v.Name.EndsWith("B-B")) continue;
                bool left=v.Name.EndsWith("A-A");
                Require(drawing.ActivateView(v.Name),"Cannot activate section for symmetry frame.");
                var d=FindDimension(v,left?"KeyWidthA":"KeyWidthB");
                Pick(doc,d); p=Position(d);
                Tolerance(doc,"SYMMETRY",left?"0.012":"0.015",p[0]+0.008,p[1]+0.012,log,left?"D":"E");
            }
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Could not save native GD&T.");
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
