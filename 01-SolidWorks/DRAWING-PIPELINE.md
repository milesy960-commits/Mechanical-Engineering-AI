# Shared SolidWorks drawing pipeline

目标是让 Codex 依托本仓库成为 AI 机械工程师。只要求 Codex 实现和验收。能力必须进入共享目录，记录环境、输入、命令、预期结果和证据，使 Codex 新会话可按文档复现。仅留在本地或专属目录不算完成。

`generate-engineering-drawing.ps1` is the shared command-line entry point for a model-driven drawing. It accepts a part, the validated shaft payload, the feature JSON, a drawing-parameter JSON file, a GB template directory, and a new output directory. It creates the base view and dimensions, runs the featured-main revision, then runs the view, section, annotation, datum, tolerance, roughness, layout, export, and reopen checks in order.

The stage sources live in `drawing-stages/` and are copied into the D002 project only as the project record. The reusable implementation is the copy under `01-SolidWorks`.

The drawing parameter JSON contains title fields, feature selectors for A/B/C/D, geometric tolerances, surface roughness, fits, and technical requirements. The parameter gate rejects missing fields, unknown datum references, empty roughness values, and any datum set other than A/B/C/D before SolidWorks is called. Geometry references are selected from associative drawing entities and model features. Placement values belong to stage configuration, not to the design parameter payload.

Example invocation from Windows PowerShell 5.1 x64 STA:

```powershell
& .\01-SolidWorks\generate-engineering-drawing.ps1 `
  -Part 'D:\path\model-02-reviewed.SLDPRT' `
  -ExpectedJson '.\08-Projects\D002-API闭环\design-gate\example-15-1\model-02-input.json' `
  -FeatureJson '.\08-Projects\D002-API闭环\design-gate\example-15-1\model-02-input.json' `
  -ParameterJson '.\08-Projects\D002-API闭环\design-gate\example-15-1\drawing-02\drawing-parameters.json' `
  -TemplateDirectory 'D:\path\templates' `
  -OutputDirectory 'D:\path\new-output' `
  -AxialChainJson '.\08-Projects\D002-API闭环\design-gate\example-15-1\drawing-02\axial-dimensions.json'
```

Run the same command under the external watchdog when a hard API timeout is required:

```powershell
& .\01-SolidWorks\run-engineering-drawing-watchdog.ps1 `
  -WorkerScript '.\01-SolidWorks\generate-engineering-drawing.ps1' `
  -OutputDirectory 'D:\path\new-output' `
  -TimeoutSeconds 300 `
  -WorkerArguments @('-Part','D:\path\model-02-reviewed.SLDPRT','-ExpectedJson','.\shaft.json','-FeatureJson','.\model-02-input.json','-ParameterJson','.\drawing-parameters.json','-TemplateDirectory','C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2023\templates','-OutputDirectory','D:\path\new-output')
```

The command refuses an existing output directory and writes intermediate stage evidence below `stages/`. It does not modify the source part or an already-open document.

Parameter-driven GD&T: cylindricity, symmetry, circular runout, axial runout values and datum references are read from drawing-parameters.json. Remaining legacy fixed items are roughness placement values, fit annotations, datum attachment selectors, section cut stations, and view placement. These are outside this revision.
