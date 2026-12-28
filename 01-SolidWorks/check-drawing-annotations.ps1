[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Drawing,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
$id=(Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
$server=(Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
$root=Split-Path $server
$dlls=@((Join-Path $root 'SolidWorks.Interop.sldworks.dll'),(Join-Path $root 'SolidWorks.Interop.swconst.dll'))
foreach($dll in $dlls){[void][Reflection.Assembly]::LoadFrom($dll)}
Add-Type -ReferencedAssemblies ($dlls+'System.dll') -TypeDefinition @'
using System;
using System.IO;
using System.Collections;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
public static class AnnotationAudit {
  static string Text(IAnnotation a) { try { var n=a.GetSpecificAnnotation() as INote; return n==null ? a.GetName() : n.GetText(); } catch { return a.GetName(); } }
  static string Points(IAnnotation a) {
    int count=a.GetLeaderCount(); if(count<=0) return "none";
    var rows=new System.Text.StringBuilder();
    for(int i=0;i<count;i++){ try { var p=a.GetLeaderPointsAtIndex(i) as Array; if(p==null){rows.Append("unreadable");continue;} rows.Append("["); for(int j=0;j<p.Length;j++){if(j>0)rows.Append(",");rows.Append(Convert.ToString(p.GetValue(j),System.Globalization.CultureInfo.InvariantCulture));} rows.Append("]"); } catch(Exception e){rows.Append("error:"+e.GetType().Name);} }
    return rows.ToString();
  }
  public static int Run(string path,string output) {
    ISldWorks app=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application.31");
    int errors=0,warnings=0; var doc=app.OpenDoc6(path,(int)swDocumentTypes_e.swDocDRAWING,(int)swOpenDocOptions_e.swOpenDocOptions_Silent,"",ref errors,ref warnings);
    if(doc==null || errors!=0) throw new InvalidOperationException("OpenDoc6 failed "+errors);
    int rows=0, failed=0;
    using(var w=new StreamWriter(output,false,new System.Text.UTF8Encoding(false))) {
      w.WriteLine("标注\t应指对象\t实际落点\t通过/失败");
      var d=(IDrawingDoc)doc; for(IView v=(IView)d.GetFirstView();v!=null;v=(IView)v.GetNextView()) {
        for(IAnnotation a=v.GetFirstAnnotation3();a!=null;a=a.GetNext3()) {
          string text=Text(a)??""; string expected="其他";
          if(text.Contains("Ra")) expected="cylindrical_or_end_surface";
          else if(text.Contains("0.015")||text.Contains("0.025")) expected="controlled_cylindrical_surface";
          else if(text=="A"||text=="B"||text=="C"||text=="D") expected="matching_diameter_dimension";
          string p=Points(a); bool ok=p!="none" && !p.StartsWith("error:") && p!="unreadable";
          if(expected!="其他" && !ok) { failed++; }
          rows++; w.WriteLine(text.Replace("\r"," ").Replace("\n"," ")+"\t"+expected+"\t"+p+"\t"+(ok?"通过":"失败"));
        }
      }
      w.WriteLine("总数="+rows+";失败="+failed);
    }
    app.CloseDoc(doc.GetTitle()); return failed==0?0:1;
  }
}
'@
$rc=[AnnotationAudit]::Run((Resolve-Path -LiteralPath $Drawing).Path,(Resolve-Path -LiteralPath (Split-Path -Parent $Output)).Path + '\' + (Split-Path -Leaf $Output))
exit $rc
