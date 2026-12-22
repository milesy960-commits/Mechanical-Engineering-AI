# Windows PowerShell 5.1, x64, STA; SolidWorks 2023 installed API interop only.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$modelPath = Join-Path $root "D002-Cylinder-D40-L50-$(Split-Path -Leaf $root).SLDPRT"
$resultPath = Join-Path $root 'readback.json'
$logPath = Join-Path $root 'run.log'
foreach($p in @($modelPath,$resultPath,$logPath)){if(Test-Path -LiteralPath $p){throw "Refusing to overwrite: $p"}}
$utf8 = New-Object System.Text.UTF8Encoding($false)
$log = New-Object IO.StreamWriter([IO.File]::Open($logPath,[IO.FileMode]::CreateNew),$utf8)
$log.AutoFlush = $true
$result = [ordered]@{status='failed'; stage='initialization'; expected_bodies=1; expected_volume_mm3=62831.8530717959; model_path=$modelPath; started=(Get-Date).ToString('o'); body_count=$null; volume_mm3=$null}
$exitCode=1
try {
  $clsid=(Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
  $exe=(Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$clsid\LocalServer32").GetValue('')
  $dll=Join-Path (Split-Path $exe) 'SolidWorks.Interop.sldworks.dll'
  if(-not (Test-Path -LiteralPath $dll)){throw "Missing installed API interop: $dll"}
  $log.WriteLine("Interop: $dll")
  [void][Reflection.Assembly]::LoadFrom($dll)
  $source=@"
using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;

public static class D002CylinderSmoke {
    static void Require(bool condition,string message) {
        if (!condition) throw new InvalidOperationException(message);
    }
    public static object[] Run(string output, TextWriter log) {
        ISldWorks app;
        string connection;
        log.WriteLine("STAGE: COM connect/launch");
        try {
            app=(ISldWorks)Marshal.GetActiveObject("SldWorks.Application.31");
            connection="ROT";
        } catch(COMException ex) {
            if (ex.ErrorCode != unchecked((int)0x800401E3)) throw;
            log.WriteLine("ROT not running: "+ex.ToString());
            var t=Type.GetTypeFromProgID("SldWorks.Application.31",true);
            app=(ISldWorks)Activator.CreateInstance(t);
            connection="COM activation";
        }
        string revision=app.RevisionNumber();
        log.WriteLine("Connected: "+connection+"; revision="+revision);
        Require(revision.Split('.')[0]=="31","Expected SolidWorks 2023 (major revision 31), got "+revision);
        app.Visible=true;
        string template=app.GetUserPreferenceStringValue(8);
        if (String.IsNullOrWhiteSpace(template) || !File.Exists(template)) {
            template=Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.CommonApplicationData),
                                  @"SOLIDWORKS\SOLIDWORKS 2023\templates\gb_part.prtdot");
        }
        Require(File.Exists(template),"Installed part template not found: "+template);
        log.WriteLine("STAGE: new part; template="+template);
        IModelDoc2 doc=(IModelDoc2)app.NewDocument(template,0,0,0);
        Require(doc!=null,"ISldWorks.NewDocument returned null");
        IPartDoc part=(IPartDoc)doc;
        Array initial=part.GetBodies2(0,false) as Array;
        Require(initial==null || initial.Length==0,"Template already contains solid bodies");
        string title=doc.GetTitle();
        log.WriteLine("New part="+title);
        IFeature plane=null;
        for(IFeature f=doc.FirstFeature() as IFeature;f!=null;f=f.GetNextFeature() as IFeature) {
            if(f.GetTypeName2()=="RefPlane"){plane=f;break;}
        }
        Require(plane!=null,"No reference plane found in blank part");
        doc.ClearSelection2(true);
        Require(plane.Select2(false,0),"Could not select reference plane");
        log.WriteLine("STAGE: sketch circle on "+plane.Name);
        ISketchManager sk=doc.SketchManager;
        sk.InsertSketch(true);
        Require(sk.ActiveSketch!=null,"InsertSketch did not activate sketch");
        Require(sk.CreateCircleByRadius(0,0,0,0.020)!=null,"CreateCircleByRadius returned null");
        sk.InsertSketch(true);
        Require(sk.ActiveSketch==null,"Sketch did not close");
        IFeature profile=null;
        for(IFeature f=doc.FirstFeature() as IFeature;f!=null;f=f.GetNextFeature() as IFeature) {
            if(f.GetTypeName2()=="ProfileFeature") profile=f;
        }
        Require(profile!=null,"New sketch feature not found");
        doc.ClearSelection2(true);
        Require(profile.Select2(false,0),"Could not select new sketch");
        log.WriteLine("STAGE: blind extrusion depth 0.050 m");
        IFeature extrusion=doc.FeatureManager.FeatureExtrusion2(true,false,false,0,0,0.050,0.0,
            false,false,false,false,0,0,false,false,false,false,true,true,true,0,0,false);
        Require(extrusion!=null,"FeatureExtrusion2 returned null");
        Require(doc.ForceRebuild3(false),"ForceRebuild3 failed");
        Require(!File.Exists(output),"Refusing to overwrite model");
        log.WriteLine("STAGE: SaveAs "+output);
        int saveErr=0,saveWarn=0;
        bool saved=doc.Extension.SaveAs(output,0,1,null,ref saveErr,ref saveWarn);
        log.WriteLine("SaveAs result="+saved+"; errors="+saveErr+"; warnings="+saveWarn);
        Require(saved && saveErr==0 && File.Exists(output),"SaveAs failed");
        title=doc.GetTitle();
        Require(String.Equals(Path.GetFullPath(doc.GetPathName()),Path.GetFullPath(output),StringComparison.OrdinalIgnoreCase),"Refusing to close a document outside this run");
        log.WriteLine("STAGE: CloseDoc "+title);
        app.CloseDoc(title);
        Require(app.GetOpenDocumentByName(output)==null,"Saved document is still open");
        log.WriteLine("Close verified by GetOpenDocumentByName");
        string modelHash;
        using (var file = File.OpenRead(output))
        using (var sha256 = System.Security.Cryptography.SHA256.Create()) {
            modelHash = BitConverter.ToString(sha256.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
        }
        log.WriteLine("Saved model SHA-256="+modelHash);
        int openErr=0,openWarn=0;
        log.WriteLine("STAGE: OpenDoc6");
        IModelDoc2 reopened=app.OpenDoc6(output,1,1,"",ref openErr,ref openWarn);
        log.WriteLine("OpenDoc6 errors="+openErr+"; warnings="+openWarn);
        Require(reopened!=null && openErr==0,"OpenDoc6 failed");
        Require(String.Equals(Path.GetFullPath(reopened.GetPathName()),Path.GetFullPath(output),StringComparison.OrdinalIgnoreCase),"Reopened wrong file");
        log.WriteLine("STAGE: readback GetBodies2 and CreateMassProperty");
        Array bodies=((IPartDoc)reopened).GetBodies2(0,false) as Array;
        int count=bodies==null?0:bodies.Length;
        IMassProperty mass=reopened.Extension.CreateMassProperty();
        Require(mass!=null,"CreateMassProperty returned null");
        mass.UseSystemUnits=true;
        double volume=mass.Volume*1e9;
        double expected=Math.PI*20*20*50;
        log.WriteLine("Body count="+count+"; volume_mm3="+volume.ToString("R",System.Globalization.CultureInfo.InvariantCulture));
        log.WriteLine("Expected_mm3="+expected.ToString("R",System.Globalization.CultureInfo.InvariantCulture));
        return new object[]{connection,revision,template,count,volume,expected,saveErr,saveWarn,openErr,openWarn,
             count==1 && Math.Abs(volume-expected)<=0.001,reopened.GetPathName(),modelHash};
    }
}
"@
  Add-Type -TypeDefinition $source -ReferencedAssemblies @($dll,'System.dll') -Language CSharp
  $result.stage='COM execution'
  $r=[D002CylinderSmoke]::Run($modelPath,$log)
  $result.connection=$r[0]; $result.solidworks_revision=$r[1]; $result.template=$r[2]
  $result.body_count=$r[3]; $result.volume_mm3=$r[4]; $result.expected_volume_mm3=$r[5]
  $result.volume_delta_mm3=[double]$r[4]-[double]$r[5]; $result.acceptance_tolerance_mm3=0.001
  $result.save_errors=$r[6]; $result.save_warnings=$r[7]; $result.open_errors=$r[8]; $result.open_warnings=$r[9]
  $result.reopened_path=$r[11]; $result.model_sha256=$r[12]
  $result.stage='readback complete'
  if($r[10]){$result.status='passed';$exitCode=0}else{$result.status='failed';$result.error='Readback differs from acceptance target'}
} catch {
  $result.error=$_.Exception.ToString()
  $result.error_record=($_ | Format-List * -Force | Out-String)
  $log.WriteLine($result.error)
  $log.WriteLine($result.error_record)
  [Console]::Error.WriteLine($result.error)
  [Console]::Error.WriteLine($result.error_record)
} finally {
  $result.finished=(Get-Date).ToString('o')
  $json=$result | ConvertTo-Json -Depth 5
  $stream=[IO.File]::Open($resultPath,[IO.FileMode]::CreateNew)
  try { $writer=New-Object IO.StreamWriter($stream,$utf8); $writer.WriteLine($json);$writer.Dispose() } finally {$stream.Dispose()}
  $log.WriteLine($json);$log.Dispose()
  Write-Output $json
}
exit $exitCode