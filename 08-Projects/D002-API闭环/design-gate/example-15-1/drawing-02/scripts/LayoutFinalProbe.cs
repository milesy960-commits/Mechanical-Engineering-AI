using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class LayoutFinalProbe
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

    private static void PlaceFinish(IAnnotation a, double x, double y, TextWriter log)
    {
        log.WriteLine("Surface layout "+a.GetName()+" target_m="+x+","+y);
        Require(a.SetPosition2(x,y,0) && !a.IsDangling() && a.GetAttachedEntityCount3()>0,
            "Cannot place attached surface symbol "+a.GetName());
    }

    public static void Run(string path, TextWriter log)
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
            var baseline = DrawingLayout.Snapshot(drawing, log, "BEFORE");
            var sheetView = Call(log, "IDrawingDoc.GetFirstView", () => (IView)drawing.GetFirstView());
            var main = Call(log, "IView.GetNextView", () => (IView)sheetView.GetNextView());
            var props = Call(log, "ISheet.GetProperties2", () => (double[])drawing.IGetCurrentSheet().GetProperties2());
            Require(props[4] != 0, "This is not a first-angle sheet.");
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                for(IDisplayDimension d=view.GetFirstDisplayDimension5(); d!=null;d=d.GetNext5())
                {
                    var a=(IAnnotation)d.GetAnnotation();
                    string n=a.GetName();
                    if(n=="D1" || n=="D3" || n=="D4" || n=="D7" || n.StartsWith("KeyWidth",StringComparison.Ordinal))
                    {
                        Require(d.SetPrecision3(0,0,3,3)==0 && d.GetPrimaryTolPrecision2()==3,
                            "Cannot display thousandth-mm tolerance for "+n);
                    }
                    if(n=="KeyDepthA" || n=="KeyDepthB")
                        Require(d.SetPrecision3(n=="KeyDepthB"?1:0,0,1,1)==0,"Cannot set depth tolerance precision.");
                }
                var outline=(double[])view.GetOutline();
                Require(outline!=null && outline.Length>=4 && outline[2]>outline[0] && outline[3]>outline[1],
                    "Invalid outline for "+view.Name);
                IAnnotation rightBearing=null, shoulder=null;
                for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    var specific=a.GetSpecificAnnotation();
                    var note=specific as INote;
                    if(note!=null && note.GetText()=="R1.6")
                    {
                        var old=(double[])a.GetPosition();
                        var x=outline[2]+0.008;
                        var y=(outline[1]+outline[3])/2;
                        log.WriteLine("Radius layout current "+String.Join(",",old)+" target "+x+","+y);
                        Require(a.SetPosition2(x,y,0),"Cannot move the local radius leader.");
                    }
                    // Annotation numbers change on rebuild. Identify the rightmost
                    // bearing and shoulder by their horizontal positions in the main view.
                    var surface=specific as ISFSymbol;
                    if(view!=main || surface==null) continue;
                    double finishX=((double[])a.GetPosition())[0];
                    if(rightBearing==null || finishX>((double[])rightBearing.GetPosition())[0])
                    {
                        shoulder=rightBearing;
                        rightBearing=a;
                    }
                    else if(shoulder==null || finishX>((double[])shoulder.GetPosition())[0]) shoulder=a;
                }
                if(view==main)
                {
                    Require(rightBearing!=null && shoulder!=null,"Missing main-view bearing or shoulder finish.");
                    // Paper clearances relative to this view's upper-right corner (metres).
                    PlaceFinish(rightBearing,outline[2]-0.016,outline[3]+0.003,log);
                    PlaceFinish(shoulder,outline[2]-0.0365,outline[3]-0.010,log);
                }
            }
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild corrected layout.");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save corrected layout.");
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



