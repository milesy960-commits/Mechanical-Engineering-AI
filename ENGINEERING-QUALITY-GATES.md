# Engineering Quality Gates

These gates apply to every project, not only the A6 reducer.

## Gate 0 — Requirements are controlled
- [ ] Task source and revision recorded.
- [ ] Operating conditions, loads, interfaces and constraints captured.
- [ ] Units, coordinate systems and sign conventions explicit.
- [ ] Missing/ambiguous inputs listed; no critical assumptions hidden.
- [ ] Deliverables and acceptance criteria agreed.

## Gate 1 — Sources are trustworthy
- [ ] Applicable textbook, standard, handbook or catalog identified.
- [ ] Edition, revision, publication date and page/table/figure recorded.
- [ ] OCR/transcription checked against source image for critical equations/tables.
- [ ] Scope, exclusions, footnotes and selection conditions preserved.
- [ ] Conflicts between sources resolved and documented.

## Gate 2 — Calculation is valid
- [ ] Equation ID, variables, units and applicability recorded.
- [ ] Dimensional consistency checked.
- [ ] Input ranges and boundary cases validated.
- [ ] Independent hand calculation or trusted benchmark completed.
- [ ] Unit tests and regression tests pass.
- [ ] Rounding, significant figures and uncertainty are declared.
- [ ] Preliminary estimates are distinguished from approved design values.

## Gate 3 — CAD model is valid
- [ ] Model parameters map to approved calculation/design records.
- [ ] Feature tree rebuilds without errors.
- [ ] Correct units, datums, material and configuration recorded.
- [ ] Solid count, mass properties and key dimensions checked.
- [ ] Assembly mates/constraints and interference checked.
- [ ] Native file and neutral export reopen successfully.

## Gate 4 — Drawing and manufacturing definition are valid
- [ ] Views, sections, dimensions and tolerances are complete.
- [ ] Fits, GD&T, surface texture, material and heat treatment are specified where required.
- [ ] BOM and item balloons reconcile with the assembly.
- [ ] Drawing dimensions agree with released 3D model.
- [ ] Manufacturing and inspection feasibility reviewed.

## Gate 5 — Simulation and physical validation
- [ ] Model assumptions, mesh, boundary conditions and material data reviewed.
- [ ] Mesh/time-step sensitivity considered where applicable.
- [ ] Results checked against analytical estimates or test evidence.
- [ ] Failure modes and margins reviewed.
- [ ] Physical prototype/test evidence attached when required.

## Gate 6 — Engineering release
- [ ] All previous gates passed or deviations formally accepted.
- [ ] Revision, software versions and dependencies recorded.
- [ ] Calculation report, models, drawings, BOM and validation evidence packaged.
- [ ] Qualified human approval recorded for safety-critical or regulated work.
- [ ] Known limitations and maintenance/change instructions documented.

## Status vocabulary
- UNVERIFIED: not checked against an authoritative source or test.
- SOURCE_CHECKED: source location and transcription checked.
- CALC_CHECKED: independent calculation/benchmark completed.
- TESTED: automated tests passed for declared cases.
- PROJECT_VALIDATED: used and reviewed in a real project.
- RELEASED: approved under the project's engineering release process.

A successful script run alone does not make an engineering result PROJECT_VALIDATED or RELEASED.
