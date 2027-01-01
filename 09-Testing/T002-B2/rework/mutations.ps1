# Apply each omission to the production decision function on both native captures.
$ErrorActionPreference='Stop'
$source=Get-Content 01-SolidWorks/shaft-views/ShaftViews.cs -Encoding UTF8 -Raw
$start=$source.IndexOf('public static List<string> Failures(')
$block=$source.Substring($start,$source.IndexOf('static void Gate(')-$start)
$keys='TITLE','AXIS','LABEL','HLR'
$code='using System.Collections.Generic;public class CheckReplay { '+$block
foreach($key in $keys){
    $line='if(!facts["'+$key+'"])errors.Add("'+$key+'");'
    if(!$block.Contains($line)){throw 'Check selector changed'}
    $code+=$block.Replace($line,'').Replace('Failures(', "Without$key(")
}
Add-Type -TypeDefinition ($code+'}')
foreach($file in Get-ChildItem $PSScriptRoot -Filter '*.json'){
    $text=Get-Content ([IO.Path]::ChangeExtension($file.FullName,'log')) -Encoding UTF8
    $capture=($text|Where-Object {$_ -like 'CHECK *'}).Substring(6)|ConvertFrom-Json
    $facts=[Collections.Generic.Dictionary[string,bool]]::new()
    foreach($key in $keys){$facts.Add($key,$capture.$key)}
    if(([CheckReplay]::Failures($facts) -join ',') -ne ($keys -join ',')){throw 'Missing actual rejection'}
    foreach($key in $keys){
        $method="Without$key"
        $remaining=[CheckReplay]::$method($facts)
        if($remaining.Count -ne 3 -or $remaining.Contains($key)){throw "Mutation survived $key"}
        "$($file.BaseName) omit $key -> required rejection missing, test fails"
    }
}
