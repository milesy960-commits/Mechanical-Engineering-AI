$ErrorActionPreference='Stop'
$id=(Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
$exe=(Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
$dlls=@('sldworks','swconst'|ForEach-Object {$dll=Join-Path (Split-Path $exe) "SolidWorks.Interop.$_.dll";[void][Reflection.Assembly]::LoadFrom($dll);$dll})
$src=Get-ChildItem 01-SolidWorks/drawing-stages -Filter '*.cs'|Where-Object BaseName -in 'LeaderPlan','AnnotationGeometry','DrawingParameterConfig','DrawingLayout','GdtProbe','DwgLayoutProbe','FinishProbe','PrintLayoutFix','LayoutFinalProbe','ExportFinalProbe'
Add-Type -Path $src.FullName -ReferencedAssemblies ($dlls+'System.dll'+'System.Web.Extensions.dll')
$src.Name
