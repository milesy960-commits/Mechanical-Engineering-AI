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
            var mainOutline = (double[])main.GetOutline();
            var mainRoughness = new System.Collections.Generic.List<IAnnotation>();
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
                for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    var specific=a.GetSpecificAnnotation();
                    var note=specific as INote;
                    if(note!=null && note.GetText()=="R1.6")
                    {
                        var outline=(double[])view.GetOutline();
                        var old=(double[])a.GetPosition();
                        var x=outline[2]+0.008;
                        var y=(outline[1]+outline[3])/2;
                        log.WriteLine("Radius layout current "+String.Join(",",old)+" target "+x+","+y);
                        Require(a.SetPosition2(x,y,0),"Cannot move the local radius leader.");
                    }
                    if (view == main && specific is ISFSymbol)
                    {
                        mainRoughness.Add(a);
                    }
                }
            }
            // Place main-view roughness symbols relative to the main view's own
            // upper outline instead of hardcoded absolute sheet coordinates or
            // fragile auto-generated annotation IDs.
            mainRoughness.Sort((a, b) =>
                ((double[])a.GetPosition())[0].CompareTo(((double[])b.GetPosition())[0]));
            double minGapX = 0.024;
            double prevX = double.NegativeInfinity;
            double upperBandY = mainOutline[3] + 0.014;
            for (int i = 0; i < mainRoughness.Count; i++)
            {
                var a = mainRoughness[i];
                var oldPos = (double[])a.GetPosition();
                double targetX = oldPos[0];
                double targetY = upperBandY;
                if (targetX - prevX < minGapX)
                {
                    targetX = prevX + minGapX;
                    targetY = upperBandY + ((i % 2 == 0) ? 0.0 : 0.012);
                }
                // Keep symbols strictly inside the right side of the main view's
                // neighborhood without colliding into the end view.
                double maxX = mainOutline[2] + 0.022;
                if (targetX > maxX)
                {
                    targetX = maxX;
                    targetY = upperBandY + 0.014;
                }
                log.WriteLine("Roughness layout " + a.GetName() + " old=" + String.Join(",", oldPos) +
                    " target=" + targetX + "," + targetY);
                Require(a.SetPosition2(targetX, targetY, 0), "Cannot move roughness symbol " + a.GetName());
                prevX = targetX;
            }
            Require(Call(log,"IModelDoc2.ForceRebuild3",()=>doc.ForceRebuild3(false)),"Cannot rebuild corrected layout.");
            Require(Call(log,"IModelDoc2.Save3",()=>doc.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent,
                ref errors,ref warnings)) && errors==0,"Cannot save corrected layout.");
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



