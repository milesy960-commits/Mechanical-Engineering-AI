using System;
using System.IO;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public static class ExportFinalProbe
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

    private static bool BoxesIntersect(double aMinX, double aMinY, double aMaxX, double aMaxY,
        double bMinX, double bMinY, double bMaxX, double bMaxY)
    {
        return aMinX < bMaxX && aMaxX > bMinX && aMinY < bMaxY && aMaxY > bMinY;
    }

    private static string JsonEscape(string value)
    {
        if (value == null) return "";
        return value.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "\\r").Replace("\n", "\\n");
    }

    private static string Fmt(double v)
    {
        return v.ToString("0.######", System.Globalization.CultureInfo.InvariantCulture);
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
            double sheetW = props[5];
            double sheetH = props[6];
            // GB/T 14689 drawing border (25 mm left binding margin, 10 mm other sides)
            // with 2 mm tolerance for SolidWorks view bounding-box padding.
            double borderMinX = 0.022;
            double borderMinY = 0.008;
            double borderMaxX = sheetW - 0.008;
            double borderMaxY = sheetH - 0.008;
            // GB/T 10609.1 standard title block (180 mm x 56 mm at bottom-right inside border).
            double tbMinX = sheetW - 0.010 - 0.180;
            double tbMaxX = sheetW - 0.010;
            double tbMinY = 0.010;
            double tbMaxY = 0.010 + 0.056;
            log.WriteLine("Sheet size=" + Fmt(sheetW) + "x" + Fmt(sheetH) +
                " border=[" + Fmt(borderMinX) + "," + Fmt(borderMinY) + "," + Fmt(borderMaxX) + "," + Fmt(borderMaxY) + "]" +
                " titleBlock=[" + Fmt(tbMinX) + "," + Fmt(tbMinY) + "," + Fmt(tbMaxX) + "," + Fmt(tbMaxY) + "]");
            var viewNames = new List<string>();
            var viewOutlines = new List<double[]>();
            var layoutViolations = new List<string>();
            var datumLetters=new HashSet<string>();
            var frames=new List<string>();
            int roughness=0;
            var count=0;
            var sectionCount=0;
            var seen=new HashSet<string>();
            var values=new Dictionary<string,double> {
                {"D1",55},{"D2",62},{"D3",65},{"D4",70},{"D5",82},{"D6",77},{"D7",65},
                {"A1",76},{"A2",140},{"A3",82},{"A4",12},{"A5",94},{"A6",36},{"A7",402},{"A8",50},
                {"K1",80},{"K2",70},{"K3",3},{"KeyWidthA",16},{"KeyWidthB",20},
                {"KeyDepthA",49},{"KeyDepthB",62.5},{"PinOffset",16}
            };
            var tolerances=new Dictionary<string,double[]>{
                {"D1",new[]{0.002,0.021}},{"D3",new[]{0.011,0.030}},{"D4",new[]{0.020,0.039}},
                {"D7",new[]{0.011,0.030}},{"KeyWidthA",new[]{-0.043,0.0}},{"KeyWidthB",new[]{-0.052,0.0}},
                {"KeyDepthA",new[]{-0.2,0.0}},{"KeyDepthB",new[]{-0.2,0.0}}};
            for(var view=main;view!=null;view=(IView)view.GetNextView())
            {
                count++;
                if(view.Type==2) sectionCount++;
                var outline = (double[])view.GetOutline();
                viewNames.Add(view.Name);
                viewOutlines.Add(outline);
                log.WriteLine("View "+view.Name+" "+view.Type+" outline="+Fmt(outline[0])+","+Fmt(outline[1])+","+Fmt(outline[2])+","+Fmt(outline[3]));
                if (outline[0] < borderMinX || outline[1] < borderMinY ||
                    outline[2] > borderMaxX || outline[3] > borderMaxY)
                {
                    layoutViolations.Add("View '" + view.Name + "' extends outside sheet border: [" +
                        Fmt(outline[0]) + "," + Fmt(outline[1]) + "," + Fmt(outline[2]) + "," + Fmt(outline[3]) + "]");
                }
                if (BoxesIntersect(outline[0], outline[1], outline[2], outline[3], tbMinX, tbMinY, tbMaxX, tbMaxY))
                {
                    layoutViolations.Add("View '" + view.Name + "' intersects title block: [" +
                        Fmt(outline[0]) + "," + Fmt(outline[1]) + "," + Fmt(outline[2]) + "," + Fmt(outline[3]) + "]");
                }
                for(var dim=view.GetFirstDisplayDimension5();dim!=null;dim=dim.GetNext5())
                {
                    var a=(IAnnotation)dim.GetAnnotation();
                    var name=a.GetName();
                    var definition=dim.GetDimension2(0);
                    double actual=definition.SystemValue*1000, expected;
                    Require(values.TryGetValue(name,out expected) && seen.Add(name) && Math.Abs(actual-expected)<0.001 &&
                        !dim.GetOverride() && dim.ShowDimensionValue && !a.IsDangling() && a.GetAttachedEntityCount3()>0,
                        "Invalid reopened dimension "+name+": "+actual);
                    double[] limits;
                    if(tolerances.TryGetValue(name,out limits))
                        Require(Math.Abs(definition.Tolerance.GetMinValue()*1000-limits[0])<0.001 &&
                            Math.Abs(definition.Tolerance.GetMaxValue()*1000-limits[1])<0.001, "Tolerance mismatch "+name);
                    log.WriteLine("Dimension "+name+"="+actual+" mm");
                }
                for(var a=view.GetFirstAnnotation3();a!=null;a=a.GetNext3())
                {
                    Require(!a.IsDangling(),"Dangling annotation "+a.GetName());
                    int aType = a.GetType();
                    log.WriteLine("Annotation "+a.GetName()+" "+aType);
                    if (aType == (int)swAnnotationType_e.swDisplayDimension ||
                        aType == (int)swAnnotationType_e.swDatumTag ||
                        aType == (int)swAnnotationType_e.swGTol ||
                        aType == (int)swAnnotationType_e.swSFSymbol ||
                        aType == (int)swAnnotationType_e.swNote)
                    {
                        var ap = (double[])a.GetPosition();
                        if (ap != null && ap.Length >= 2)
                        {
                            if (ap[0] < borderMinX || ap[1] < borderMinY ||
                                ap[0] > borderMaxX || ap[1] > borderMaxY)
                            {
                                layoutViolations.Add("Annotation '" + a.GetName() + "' (type " + aType + ") on view '" +
                                    view.Name + "' outside sheet border at (" + Fmt(ap[0]) + "," + Fmt(ap[1]) + ")");
                            }
                            if (ap[0] >= tbMinX && ap[0] <= tbMaxX && ap[1] >= tbMinY && ap[1] <= tbMaxY)
                            {
                                layoutViolations.Add("Annotation '" + a.GetName() + "' (type " + aType + ") on view '" +
                                    view.Name + "' inside title block at (" + Fmt(ap[0]) + "," + Fmt(ap[1]) + ")");
                            }
                        }
                    }
                    var specific=a.GetSpecificAnnotation();
                    var datum=specific as IDatumTag;
                    if(datum!=null)
                    {
                        var letter=datum.GetTextAtIndex(0);
                        Require(a.GetAttachedEntityCount3()==1 && datumLetters.Add(letter),
                            "Missing or duplicate attached datum "+letter);
                        var attachment=((Array)a.GetAttachedEntities3()).GetValue(0);
                        var silhouette=attachment as ISilhouetteEdge;
                        var edge=attachment as IEdge;
                        log.WriteLine("Datum "+letter+" drawn at "+String.Join(",",(double[])a.GetPosition()));
                        if(silhouette!=null)
                        {
                            var source=(double[])silhouette.GetStartPoint().ArrayData;
                            var radius=((double[])((ISurface)silhouette.GetFace().GetSurface()).CylinderParams)[6];
                            var starts=new Dictionary<string,double[]>{
                                {"A",new[]{0.132,0.196,0.0325}},{"B",new[]{0.366,0.402,0.0325}},
                                {"C",new[]{0.0,0.082,0.0275}},{"D",new[]{0.196,0.272,0.035}}};
                            double[] target;
                            Require(starts.TryGetValue(letter,out target) && source[0]>=target[0]-1e-7 &&
                                source[0]<=target[1]+1e-7 && Math.Abs(radius-target[2])<1e-7,
                                "Datum letter applied to wrong shaft segment: "+letter);
                            log.WriteLine("Datum "+letter+" source at "+String.Join(",",source));
                        }
                        if(edge!=null)
                        {
                            var curve=(ICurve)edge.GetCurve();
                            Require(curve.IsCircle(),"Expected circular source for datum "+letter);
                            var c=(double[])curve.CircleParams;
                            var expectedStation = letter=="C" ? 0.0 : letter=="D" ? 0.196 : -1.0;
                            Require(expectedStation >= 0 && Math.Abs(c[0]-expectedStation)<1e-7,"Wrong axial datum source: "+letter);
                            log.WriteLine("Datum "+letter+" circular source "+String.Join(",",c));
                        }
                    }
                    var gtol=specific as IGtol;
                    if(gtol!=null)
                    {
                        var frame=(IGtolFrame)gtol.GetFrame(1) ?? (IGtolFrame)gtol.GetFrame(0);
                        Require(frame!=null && a.GetAttachedEntityCount3()>0,"Missing attached geometric tolerance.");
                        frames.Add(frame.GetSymbolXml());
                        log.WriteLine("Frame "+frames[frames.Count-1]);
                    }
                    var surface=specific as ISFSymbol;
                    if(surface!=null)
                    {
                        Require(a.GetAttachedEntityCount3()>0,"Missing surface symbol attachment.");
                        roughness++;
                        log.WriteLine("Surface "+surface.GetText((int)swSurfaceFinishSymbolText_e.swSFSymbolMaximumRoughness));
                    }
                }
            }
            for (int i = 0; i < viewOutlines.Count; i++)
            {
                for (int j = i + 1; j < viewOutlines.Count; j++)
                {
                    var a = viewOutlines[i];
                    var b = viewOutlines[j];
                    if (BoxesIntersect(a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3]))
                    {
                        layoutViolations.Add("Views '" + viewNames[i] + "' and '" + viewNames[j] + "' overlap.");
                    }
                }
            }
            // Persist machine-readable layout-gate.json before asserting so failed
            // runs also leave auditable geometric evidence.
            var sb = new System.Text.StringBuilder();
            sb.AppendLine("{");
            sb.AppendLine("  \"status\": \"" + (layoutViolations.Count == 0 ? "passed" : "failed") + "\",");
            sb.AppendLine("  \"sheet_m\": [" + Fmt(sheetW) + ", " + Fmt(sheetH) + "],");
            sb.AppendLine("  \"border_m\": [" + Fmt(borderMinX) + ", " + Fmt(borderMinY) + ", " + Fmt(borderMaxX) + ", " + Fmt(borderMaxY) + "],");
            sb.AppendLine("  \"title_block_m\": [" + Fmt(tbMinX) + ", " + Fmt(tbMinY) + ", " + Fmt(tbMaxX) + ", " + Fmt(tbMaxY) + "],");
            sb.AppendLine("  \"views\": [");
            for (int i = 0; i < viewNames.Count; i++)
            {
                var o = viewOutlines[i];
                sb.Append("    {\"name\": \"" + JsonEscape(viewNames[i]) + "\", \"outline_m\": [" +
                    Fmt(o[0]) + ", " + Fmt(o[1]) + ", " + Fmt(o[2]) + ", " + Fmt(o[3]) + "]}");
                sb.AppendLine(i + 1 < viewNames.Count ? "," : "");
            }
            sb.AppendLine("  ],");
            sb.AppendLine("  \"violations\": [");
            for (int i = 0; i < layoutViolations.Count; i++)
            {
                sb.Append("    \"" + JsonEscape(layoutViolations[i]) + "\"");
                sb.AppendLine(i + 1 < layoutViolations.Count ? "," : "");
            }
            sb.AppendLine("  ]");
            sb.AppendLine("}");
            File.WriteAllText(Path.Combine(Path.GetDirectoryName(path), "layout-gate.json"),
                sb.ToString(), new System.Text.UTF8Encoding(false));
            foreach (var v in layoutViolations) log.WriteLine("LAYOUT VIOLATION: " + v);
            Require(layoutViolations.Count == 0,
                "Sheet layout gate failed (" + layoutViolations.Count + " violation(s)): " + String.Join("; ", layoutViolations));
            Require(count==5 && sectionCount==2 && seen.Count==values.Count,"Missing views or dimensions.");
            Require(datumLetters.SetEquals(new[]{"A","B","C","D"}) && frames.Count==7 && roughness==10,
                "Wrong count of attached datum letters, tolerance frames or surface symbols.");
            var pdf=(IExportPdfData)app.GetExportFileData((int)swExportDataFileType_e.swExportPdfData);
            pdf.ViewPdfAfterSaving=false;
            foreach(string suffix in new[]{".pdf",".dwg"})
            {
                string output=Path.ChangeExtension(path,suffix);
                Require(!File.Exists(output),"Refusing to overwrite "+output);
                Require(Call(log,"SaveAs "+suffix,()=>doc.Extension.SaveAs(output,(int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                    (int)swSaveAsOptions_e.swSaveAsOptions_Silent,suffix==".pdf"?(object)pdf:null,ref errors,ref warnings))
                    && errors==0 && File.Exists(output),"Could not export "+suffix);
            }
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
