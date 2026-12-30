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

    static System.Collections.Generic.IEnumerable<IDisplayDimension> SectionDimensions(IView v)
    {
        for(var d=v.GetFirstDisplayDimension5();d!=null;d=d.GetNext5())
        {
            string n=((IAnnotation)d.GetAnnotation()).GetName();
            if(n.StartsWith("KeyWidth") || n.StartsWith("KeyDepth")) yield return d;
        }
    }

    private static void PlaceFrame(IAnnotation a, double[] bounds, double along, double rise, TextWriter log)
    {
        // Fraction of this view's width, plus paper clearance from its bottom edge.
        double x=bounds[0]+along*(bounds[2]-bounds[0]);
        double y=bounds[1]+rise;
        log.WriteLine("Frame layout "+a.GetName()+" target_m="+x+","+y);
        Require(a.SetPosition2(x,y,0) && !a.IsDangling() && a.GetAttachedEntityCount3()>0,
            "Cannot place attached tolerance frame "+a.GetName());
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
        // OpenDoc6 can leave our copy open with a missing referenced model.
        // Only the exact new path may reach the existing guarded CloseDoc block.
        if (doc == null && errors != 0) doc=app.GetOpenDocumentByName(path) as ModelDoc2;
        Require(doc != null, "Cannot open the new drawing copy: " + errors);
        try
        {
            string opened = Call(log, "IModelDoc2.GetPathName", () => doc.GetPathName());
            Require(String.Equals(path, opened, StringComparison.OrdinalIgnoreCase), "Unexpected document path.");
            Require(errors == 0, "Cannot open the new drawing copy: " + errors);
            var drawing = (IDrawingDoc)doc;
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            var plan=LeaderPlan.Load(parameterJson);
            AnnotationGeometry.PlaceDatumsAndFinish(main,parameterJson,log);
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                var bounds=(double[])view.GetOutline();
                Require(bounds!=null && bounds.Length>=4 && bounds[2]>bounds[0] && bounds[3]>bounds[1],
                    "Invalid outline for "+view.Name);
                var origin=(double[])view.Position;
                foreach(var dim in SectionDimensions(view))
                {
                    var ann=(IAnnotation)dim.GetAnnotation();
                    var pos=(double[])ann.GetPosition();
                    if(ann.GetName().StartsWith("KeyDepth"))
                        Require(ann.SetPosition2(origin[0],pos[1]-0.003,0),"Depth text placement failed");
                    else
                    {
                        var format=(ITextFormat)ann.GetTextFormat(0);
                        format.CharHeight=0.0025;
                        format.WidthFactor=0.88;
                        Require(ann.SetTextFormat(0,false,format),"Slot text format failed");
                    }
                }
                var ids=plan.Identify(view,false);
                var radial=new System.Collections.Generic.List<IAnnotation>();
                for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    if(a.GetType()!=(int)swAnnotationType_e.swGTol) continue;
                    var g=(IGtol)a.GetSpecificAnnotation();
                    var frame=(IGtolFrame)g.GetFrame(1) ?? (IGtolFrame)g.GetFrame(0);
                    var xml=frame.GetSymbolXml();
                    if(xml.Contains("SYMMETRY"))
                    {
                        log.WriteLine("Preserve symmetry frame position attached to slot width dimension.");
                    }
                    else if(xml.Contains("IGTOL-SRUN") && ids[a.GetName()].kind=="face")
                        PlaceFrame(a,bounds,0.91,-0.002,log);
                    else if(xml.Contains("IGTOL-SRUN"))
                        radial.Add(a);
                    else if(xml.Contains("IGTOL-CYL") && ((double[])a.GetPosition())[0]<((double[])view.Position)[0])
                        PlaceFrame(a,bounds,0.44,-0.008,log);
                    Require(!a.IsDangling() && a.GetAttachedEntityCount3()>0,"Layout correction detached a frame.");
                }
                if(radial.Count>0)
                {
                    // The left and right frames retain their order when the view translates.
                    Require(radial.Count==2,"Expected a radial runout pair in "+view.Name);
                    radial.Sort((a,b)=>((double[])a.GetPosition())[0].CompareTo(((double[])b.GetPosition())[0]));
                    PlaceFrame(radial[0],bounds,0.055,0.012,log);
                    PlaceFrame(radial[1],bounds,0.596,0.009,log);
                }
            }
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild final correction.");
            AnnotationGeometry.Validate(drawing, parameterJson, log, "REBUILT");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save final correction.");
            DrawingLayout.Compare(drawing, log, baseline);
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




