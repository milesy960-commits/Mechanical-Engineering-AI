param([string[]]$Names=@('variant','run-A','run-B'))
$ErrorActionPreference='Stop'
$d='08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
foreach($name in $Names){
 $out="$d/review-10/$name"
 $paramFile=if($name -eq 'variant'){"$d/evidence/closeout/params/drawing-parameters.json"}else{"$d/drawing-parameters.json"}
 $worker='01-SolidWorks/generate-engineering-drawing.ps1'
 $arguments=@('-Part',"$d/review-07/run-A/stages/00-base/SteppedShaft-00-base.SLDPRT",'-ExpectedJson',"$d/../shaft.json",'-FeatureJson',"$d/../model-02-input.json",'-ParameterJson',$paramFile,'-TemplateDirectory','C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2023\templates','-AxialChainJson',"$d/axial-dimensions.json",'-OutputDirectory',$out)
 & ./01-SolidWorks/run-engineering-drawing-watchdog.ps1 -WorkerScript $worker -OutputDirectory $out -WorkerArguments $arguments
 if(!(Test-Path "$out/D002-15-1.png") -or (Get-Process SLDWORKS -ErrorAction SilentlyContinue)){throw "Incomplete $name"}
}
