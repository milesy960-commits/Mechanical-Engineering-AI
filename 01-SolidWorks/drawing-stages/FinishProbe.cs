using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class FinishProbe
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

    static double[] P(IMathUtility math,IView v,double x,double y,double z)
    {
        var p=(IMathPoint)math.CreatePoint(new[]{x,y,z});
        return (double[])((IMathPoint)p.MultiplyTransform(v.ModelToViewTransform)).ArrayData;
    }
    static IDisplayDimension Dim(IView v,string name)
    {
        for(var d=v.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
            if(((IAnnotation)d.GetAnnotation()).GetName()==name) return d;
        throw new InvalidOperationException("Missing dimension "+name);
    }
    static void SelectDimensionEdge(IModelDoc2 doc,IView v,string dimension)
    {
        doc.ClearSelection2(true);
        var entities=(Array)((IAnnotation)Dim(v,dimension).GetAnnotation()).GetAttachedEntities3();
        Require(entities!=null && entities.Length==2,"Expected 2 model edges for "+dimension);
        var edge=entities.GetValue(0);
        var sil=edge as ISilhouetteEdge;
        if(sil!=null)
        {
            var selection=((ISelectionMgr)doc.SelectionManager).CreateSelectData();
            selection.View=(View)v;
            Require(sil.Select2(false,selection),"Cannot select generator for "+dimension);
        }
        else Require(v.SelectEntity(edge,false),"Cannot select line for "+dimension);
    }
    static Array VisibleSilhouettes(IView v)
    {
        Array entities=null;
        var components=(Array)v.GetVisibleComponents();
        if(components!=null) foreach(Component2 component in components)
        {
            var visible=(Array)v.GetVisibleEntities2(component,(int)swViewEntityType_e.swViewEntityType_SilhouetteEdge);
            if(visible!=null && visible.Length>0) { entities=visible; break; }
        }
        if(entities==null) entities=(Array)v.GetVisibleEntities2(null,(int)swViewEntityType_e.swViewEntityType_SilhouetteEdge);
        return entities;
    }
    sealed class CachedCylinderSilhouette
    {
        public ISilhouetteEdge Edge;
        public double[] Start;
        public double[] End;
    }

    static System.Collections.Generic.List<CachedCylinderSilhouette> CacheCylinderSilhouettes(IView v, TextWriter log)
    {
        var result = new System.Collections.Generic.List<CachedCylinderSilhouette>();
        Array entities = VisibleSilhouettes(v);
        log.WriteLine("Cached cylinder silhouettes=" + (entities == null ? 0 : entities.Length));
        if (entities == null) return result;
        foreach (ISilhouetteEdge edge in entities)
        {
            var face = edge.GetFace();
            if (face == null || !((ISurface)face.GetSurface()).IsCylinder()) continue;
            var a = (double[])edge.GetStartPoint().ArrayData;
            var b = (double[])edge.GetEndPoint().ArrayData;
            log.WriteLine("Cylinder silhouette " + String.Join(",", a) + " -> " + String.Join(",", b));
            result.Add(new CachedCylinderSilhouette { Edge = edge, Start = a, End = b });
        }
        return result;
    }

    static bool SelectCylinderMidpoint(IModelDoc2 doc, IView v,
        System.Collections.Generic.List<CachedCylinderSilhouette> cylinders, double station, TextWriter log)
    {
        if (cylinders == null || cylinders.Count == 0) return false;
        CachedCylinderSilhouette candidate = null;
        foreach (var item in cylinders)
        {
            var a = item.Start;
            var b = item.End;
            double left = Math.Min(a[0], b[0]), right = Math.Max(a[0], b[0]);
            if (station <= left + 1e-5 || station >= right - 1e-5) continue;
            // The shaft axis is X and this top generator is the positive
            // radial Z silhouette.  Y is the axial-view depth coordinate.
            if (Math.Abs(a[1]) > 1e-7 || Math.Abs(b[1]) > 1e-7) continue;
            if (Math.Abs(a[2]) > 1e-7 && Math.Abs(b[2]) > 1e-7) { candidate = item; break; }
        }
        if (candidate == null) return false;
        var sel = ((ISelectionMgr)doc.SelectionManager).CreateSelectData();
        sel.View = (View)v;
        var ca = candidate.Start;
        var cb = candidate.End;
        sel.X = (ca[0] + cb[0]) / 2.0;
        sel.Y = (ca[1] + cb[1]) / 2.0;
        sel.Z = (ca[2] + cb[2]) / 2.0;
        log.WriteLine("Cylinder midpoint SelectData X=" + sel.X + " Y=" + sel.Y + " Z=" + sel.Z);
        bool ok = candidate.Edge.Select2(false, sel);
        log.WriteLine("Cylinder midpoint station=" + station + " selected=" + ok);
        return ok;
    }
    static bool SelectEndFaceMidpoint(IModelDoc2 doc,IView v,double station,TextWriter log)
    {
        var entities=(Array)v.GetVisibleEntities2(null,(int)swViewEntityType_e.swViewEntityType_Edge);
        if(entities!=null) foreach(IEdge edge in entities)
        {
            var curve=(ICurve)edge.GetCurve();
            if(!curve.IsLine()) continue;
            var a=(double[])((IVertex)edge.GetStartVertex()).GetPoint();
            var b=(double[])((IVertex)edge.GetEndVertex()).GetPoint();
            if(Math.Abs(a[0]-station)>1e-5 || Math.Abs(b[0]-station)>1e-5) continue;
            if(Math.Abs(a[2]-b[2])<0.01 || Math.Abs(a[1])>1e-7 || Math.Abs(b[1])>1e-7) continue;
            if(v.SelectEntity(edge,false)) { log.WriteLine("End-face midpoint station="+station+" selected=true"); return true; }
        }
        return false;
    }
    static bool SelectCylinderOrDimension(IModelDoc2 doc,IView v,
        System.Collections.Generic.List<CachedCylinderSilhouette> cylinders,double station,string dimension,TextWriter log)
    {
        if(SelectCylinderMidpoint(doc,v,cylinders,station,log)) return true;
        SelectDimensionEdge(doc,v,dimension);
        log.WriteLine("Cylinder midpoint fallback to associative dimension "+dimension);
        return true;
    }
    static void Finish(IModelDoc2 doc,string ra,double x,double y,TextWriter log)
    {
        var sf=Call(log,"InsertSurfaceFinishSymbol3 Ra"+ra,()=>(ISFSymbol)doc.Extension.InsertSurfaceFinishSymbol3(
            (int)swSFSymType_e.swSFMachining_Req,(int)swLeaderStyle_e.swBENT,x,y,0,0,
            (int)swArrowStyle_e.swCLOSED_ARROWHEAD,"","","","","Ra "+ra,"",""));
        Require(sf!=null,"Could not create surface symbol Ra"+ra);
        var ann=(IAnnotation)sf.GetAnnotation();
        Require(!ann.IsDangling() && ann.GetAttachedEntityCount3()>0,"Surface symbol lost attachment.");
        var content=sf.GetText((int)swSurfaceFinishSymbolText_e.swSFSymbolMaximumRoughness);
        log.WriteLine("Surface roughness readback "+content);
        Require((content??"").Contains(ra),"Wrong surface roughness readback.");
    }
    static void TechNote(IModelDoc2 doc,string text,double x,double y)
    {
        var note=(INote)doc.InsertNote(text);
        Require(note!=null && ((IAnnotation)note.GetAnnotation()).SetPosition2(x,y,0),"Cannot place technical note.");
    }

    public static void Run(string path, TextWriter log, string parameterJson)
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
            var math=(IMathUtility)app.GetMathUtility();
            Require(drawing.ActivateView(main.Name),"Cannot activate main view.");
            var finishes=new[]{"1.6","1.6","1","1.6","1"};
            var diameterNames=new[]{"D1","D2","D3","D4","D7"};
            var stations=new[]{0.050,0.107,0.164,0.234,0.384};
            var cachedSilhouettes = CacheCylinderSilhouettes(main, log);
            for(int i=0;i<finishes.Length;i++)
            {
                doc.ClearSelection2(true);
                Require(SelectCylinderOrDimension(doc,main,cachedSilhouettes,stations[i],diameterNames[i],log),
                    "Cannot select cylinder midpoint for Ra"+finishes[i]);
                var at=P(math,main,stations[i]-0.017,0,0);
                Finish(doc,finishes[i],at[0],at[1]+0.054,log);
            }
            var shoulder=P(math,main,0.366,0,-0.020);
            doc.ClearSelection2(true);
            Require(SelectEndFaceMidpoint(doc,main,0.366,log) ||
                doc.Extension.SelectByID2("","EDGE",shoulder[0],shoulder[1],0,false,0,null,0),
                "Cannot attach surface symbol to the right bearing shoulder.");
            Finish(doc,"2",shoulder[0]-0.008,shoulder[1]+0.018,log);
            doc.ClearSelection2(true);
            Require(SelectEndFaceMidpoint(doc,main,0.366,log) ||
                doc.Extension.SelectByID2("","EDGE",shoulder[0],shoulder[1],0,false,0,null,0),
                "Cannot select right shoulder for axial runout.");
            var gt=(IGtol)doc.InsertGtol();
            Require(gt!=null,"Could not create axial runout frame.");
            gt.SetFrameSymbols2(1,"<IGTOL-SRUN>",false,"",false,"","","","");
            var axialSpec = DrawingParameterConfig.FindTolerance(parameterJson,"shoulder_x366","axial_runout");
            gt.SetFrameValues2(1,axialSpec.value.ToString("0.###"),"",axialSpec.datum,"","");
            Require(gt.CanConvertFormat() && gt.ConvertFormat()==0,"Cannot convert axial runout frame.");
            var frame=(IGtolFrame)gt.GetFrame(1) ?? (IGtolFrame)gt.GetFrame(0);
            string xml="<GtolFrame><ToleranceSymbol>IGTOL-SRUN</ToleranceSymbol><ToleranceRangeInfo>"+
                "<PrimaryToleranceValue>"+axialSpec.value.ToString("0.###")+"</PrimaryToleranceValue></ToleranceRangeInfo>"+
                "<DatumCompartment><Datums><SubDatums>"+
                "<DatumDetail><DatumLetter>"+axialSpec.datum.Split('-')[0]+"</DatumLetter></DatumDetail>"+
                "<DatumDetail><DatumLetter>"+axialSpec.datum.Split('-')[1]+"</DatumLetter></DatumDetail>"+
                "</SubDatums></Datums></DatumCompartment></GtolFrame>";
            Require(frame!=null && frame.SetSymbolXml(xml),"Cannot set axial runout.");
            var ga=(IAnnotation)gt.GetAnnotation();
            Require(ga.SetPosition2(shoulder[0]+0.020,shoulder[1]+0.026,0) && ga.GetAttachedEntityCount3()>0 && !ga.IsDangling(),
                "Axial runout frame is detached.");
            for(var v=main;v!=null;v=(IView)v.GetNextView())
            {
                if(!v.Name.EndsWith("A-A") && !v.Name.EndsWith("B-B")) continue;
                bool left=v.Name.EndsWith("A-A");
                Require(drawing.ActivateView(v.Name),"Cannot activate section for surface finish.");
                var loc=(double[])v.Position;
                SelectDimensionEdge(doc,v,left?"KeyWidthA":"KeyWidthB");
                Finish(doc,"3.2",loc[0]+0.031,loc[1]+0.037,log);
                doc.ClearSelection2(true);
                var edges=(Array)v.GetVisibleEntities2(null,(int)swViewEntityType_e.swViewEntityType_Edge);
                IEdge floor=null;
                foreach(IEdge e in edges)
                {
                    if(!((ICurve)e.GetCurve()).IsLine()) continue;
                    var a=(double[])((IVertex)e.GetStartVertex()).GetPoint();
                    var b=(double[])((IVertex)e.GetEndVertex()).GetPoint();
                    if(Math.Abs(a[1]-b[1])<1e-7 && Math.Abs(a[2]-b[2])>0.01) floor=e;
                }
                Require(floor!=null && v.SelectEntity(floor,false),"Cannot select keyway floor for Ra6.3.");
                Finish(doc,"6.3",loc[0]+0.044,loc[1]-0.025,log);
            }
            doc.ClearSelection2(true);
            drawing.ActivateView("");
            var requirements = DrawingParameterConfig.TechnicalRequirements(parameterJson);
            var numbered = new System.Text.StringBuilder("技术要求");
            for (int i = 0; i < requirements.Length; i++) numbered.Append("\n").Append(i + 1).Append(". ").Append(requirements[i]);
            TechNote(doc,numbered.ToString(),0.039,props[6]-0.044);
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Could not save finish symbols.");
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




