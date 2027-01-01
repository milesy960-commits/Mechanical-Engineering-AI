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
    static void Finish(IModelDoc2 doc,string ra,double x,double y,TextWriter log)
    {
        var sf=Call(log,"InsertSurfaceFinishSymbol3 Ra"+ra,()=>(ISFSymbol)doc.Extension.InsertSurfaceFinishSymbol3(
            (int)swSFSymType_e.swSFMachining_Req,(int)swLeaderStyle_e.swBENT,x,y,0,0,
            (int)swArrowStyle_e.swCLOSED_ARROWHEAD,"","","","","Ra "+ra,"",""));
        Require(sf!=null,"Could not create surface symbol Ra"+ra);
        var ann=(IAnnotation)sf.GetAnnotation();
        Require(!ann.IsDangling() && ann.GetAttachedEntityCount3()>0,"Surface symbol lost attachment.");
        int field=(int)swSurfaceFinishSymbolText_e.swSFSymbolRoughnessValue1;
        bool written=sf.SetText(field,"Ra "+ra);
        var content=sf.GetText(field);
        log.WriteLine("SF2002 SetText="+written+" visible field="+content);
        log.WriteLine("Surface roughness readback "+content);
        Require((content??"").Contains(ra),"Wrong surface roughness readback.");
    }
    static void GeneralFinish(IModelDoc2 doc,string config,double width,TextWriter log)
    {
        double x=width-0.082, y=0.078;
        string ra="Ra "+DrawingParameterConfig.GeneralRa(config);
        for(int i=0;i<2;i++)
        {
            doc.ClearSelection2(true);
            int kind=(int)(i==0?swSFSymType_e.swSFMachining_Req:swSFSymType_e.swSFBasic);
            var sf=(ISFSymbol)doc.Extension.InsertSurfaceFinishSymbol3(kind,(int)swLeaderStyle_e.swNO_LEADER,
                x+i*0.031,y,0,0,(int)swArrowStyle_e.swCLOSED_ARROWHEAD,"","","","",i==0?ra:"","","");
            Require(sf!=null,"Cannot place sheet finish "+i);
            if(i==0) sf.SetText((int)swSurfaceFinishSymbolText_e.swSFSymbolRoughnessValue1,ra);
            Require(((IAnnotation)sf.GetAnnotation()).SetPosition2(x+i*0.031,y,0),"Sheet finish position");
            log.WriteLine("GENERAL inserted "+sf.GetSymbolType());
        }
        doc.ClearSelection2(true);
        TechNote(doc,"(",x+0.024,y+0.006);
        doc.ClearSelection2(true);
        TechNote(doc,")",x+0.038,y+0.006);
        doc.ClearSelection2(true);
    }

    static void TechNote(IModelDoc2 doc,string text,double x,double y)
    {
        var note=(INote)doc.InsertNote(text);
        Require(note!=null && ((IAnnotation)note.GetAnnotation()).SetPosition2(x,y,0),"Cannot place technical note.");
    }

    public static void Run(string path, TextWriter log, string parameterJson)
    {
        var app = DrawingLayout.Application();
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
            log.WriteLine("GB SF2002 enabled="+doc.SetUserPreferenceToggle(
                (int)swUserPreferenceToggle_e.swDetailingDisplaySFSymbolsPer2002,true));
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            // In the archived failure the main and aligned end view shifted
            // during this stage. Freeze existing views only while inserting symbols.
            var locked = new System.Collections.Generic.List<IView>();
            for (var v=main;v!=null;v=(IView)v.GetNextView())
            {
                if (v.PositionLocked) continue;
                v.PositionLocked=true;
                Require(v.PositionLocked,"Cannot lock view "+v.Name);
                locked.Add(v);
            }
            var math=(IMathUtility)app.GetMathUtility();
            Require(drawing.ActivateView(main.Name),"Cannot activate main view.");
            var plan=LeaderPlan.Load(parameterJson);
            var axis=P(math,main,0,0,0);
            foreach(var t in plan.targets)
            {
                if(t.section!=null || t.symbol!="Ra") continue;
                var point=plan.Project(main,t);
                plan.Select(doc,main,t,log);
                double x=t.kind=="face"?point.X-0.008:(point.Lo+point.Hi)/2-0.017;
                if(t.fraction>0.5) x=point.X;
                Finish(doc,t.roughness,x,axis[1]+t.side*0.054,log);
            }
            var axial=plan.Find("Axial");
            var face=plan.Project(main,axial);
            plan.Select(doc,main,axial,log);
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
            Require(ga.SetPosition2(face.X+0.020,face.Y-0.015,0) && ga.GetAttachedEntityCount3()>0 && !ga.IsDangling(),
                "Axial runout frame is detached.");
            for(var v=main;v!=null;v=(IView)v.GetNextView())
            {
                if(!v.Name.EndsWith("A-A") && !v.Name.EndsWith("B-B")) continue;
                Require(drawing.ActivateView(v.Name),"Cannot activate section for surface finish.");
                var loc=(double[])v.Position;
                foreach(var t in plan.targets)
                {
                    if(t.section==null || !v.Name.EndsWith(t.section)) continue;
                    plan.Select(doc,v,t,log);
                    bool side=t.kind=="side";
                    Finish(doc,t.roughness,loc[0]+(side?0.031:0.044),loc[1]+(side?0.037:-0.025),log);
                }
            }
            doc.ClearSelection2(true);
            drawing.ActivateView("");
            GeneralFinish(doc,parameterJson,props[5],log);
            var requirements = DrawingParameterConfig.TechnicalRequirements(parameterJson);
            var numbered = new System.Text.StringBuilder("技术要求");
            for (int i = 0; i < requirements.Length; i++) numbered.Append("\n").Append(i + 1).Append(". ").Append(requirements[i]);
            TechNote(doc,numbered.ToString(),0.039,props[6]-0.044);
            foreach(var v in locked)
            {
                v.PositionLocked=false;
                Require(!v.PositionLocked,"Cannot restore view lock "+v.Name);
            }
            DrawingLayout.Compare(drawing, log, baseline, true);
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Could not save finish symbols.");
            DrawingLayout.Compare(drawing, log, baseline, true);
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




