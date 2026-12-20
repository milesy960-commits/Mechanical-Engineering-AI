# AI Mechanical Engineer — Project Roadmap

版本：1.0
定位：面向长期机械工程工作，不以某一门课程设计或单一机械产品为终点。

## Phase 0 — Development foundation
- [x] Install/configure Git and connect GitHub.
- [x] Create private repository and local project workspace.
- [x] Establish initial module directories.
- [x] Publish system architecture, domain map and engineering quality gates.
- [ ] Verify local Python interpreter, package manager and virtual-environment workflow.
- [ ] Add repository contribution, branching, issue and release conventions.

## Phase 1 — Traceable engineering knowledge
- [x] Register the three specified textbook PDF sources and page counts.
- [x] Create initial chapter cards, formula register and variable dictionary.
- [x] Extract and image-check a first set of gear formulas and selected tables.
- [ ] Complete searchable chapter-level indexing for all three books.
- [x] Image-check and structure shaft Table 15-1 allowable/fatigue material data and Table 15-4 section modulus formulas; implement solid/hollow circular, single-keyway, opposed-double-keyway, transverse-hole and spline-shaft forms.
- [ ] Add source/revision metadata for relevant national/international standards and manufacturer catalogs.
- [ ] Build retrieval that returns the source page/table/figure and confidence/verification status.
- [ ] Add a review workflow for OCR corrections and knowledge updates.

## Phase 2 — Reusable calculation engine
- [x] Establish initial reusable Python package layout and unit-explicit calculation interfaces.
- [x] Implement work-machine power/speed/torque, shaft power-speed-torque conversion, single-stage and multi-stage transmission, two-stage ratio split prototypes.
- [x] Calculate per-stage and total power losses; return all intermediate shaft states.
- [x] Add seven unit tests; all seven passed in an isolated Python runtime.
- [x] Establish initial shared explicit-unit quantity, formula/source provenance and calculation-result envelope types (migration of all calculators remains pending).
- [x] Implement A6 work-machine baseline calculations in the reusable package using the task-book F/v/D/eta_w inputs, with exact drum-speed arithmetic.
- [x] Implement ordinary V-belt geometry, corrected power capacity, belt-count, initial-tension and shaft-load calculations from Chapter 8; add textbook Example 8-3 regression.
- [x] Structure Table 8-2 standard belt lengths/KL and Tables 8-3 through 8-9 V-belt data; Table 8-4 P0 and Table 8-5 ΔP0 support textbook-example-validated speed interpolation.
- [x] Implement component-efficiency product calculation with work-machine efficiency kept separate from transmission efficiency.
- [x] Implement motor/V-belt/two-stage-gear ratio candidate evaluation and working-shaft speed-deviation check against the A6 ±5% requirement.
- [ ] Complete the A6 design workflow after verifying the designated course-design textbook's efficiency, motor catalogue and ratio recommendations.
- [x] Structure Table 8-5 ΔP0 correction data for Z/A/B/C/D belts; use textbook-example-supported linear interpolation between adjacent speed columns, while preserving ratio bands and blank cells.
- [ ] Automate Figure 8-11 belt-section selection and complete A6 V-belt design after motor selection.
- [ ] Validate current prototypes against textbook examples and independent hand calculations.
- [x] Add a preliminary standard spur-gear mesh force calculator (Ft, Fr, Fn; Fa=0 under spur-gear assumptions).
- [x] Map spur-gear radial/tangential force magnitudes into shaft y-z coordinates using explicit designer-supplied orientation and direction signs.
- [x] Add an integration test proving mapped gear loads can feed the shaft statics solver.
- [x] Implement Chapter 10 straight spur-gear bending/contact stress and inverse sizing equations (10-4)/(10-7)/(10-10)/(10-11), plus Table 10-5 YFa/YSa interpolation.
- [ ] Structure gear material allowable-stress tables and complete all load factors KA/KV/KFα/KFβ/KHα/KHβ with source/applicability checks.
- [x] Independently visually verify the Figure 10-18 KFN and Figure 10-19 KHN curve-group leader labels against the original printed captions; keep all numeric traces estimate-only and engineering approval pending. (KA, Table 10-3 Kα, and Table 10-4 KHβ now have source-backed implementations. Figure 10-8 KV now has 49 visual estimates across C=6–12, source-overlay review and no-extrapolation PCHIP interpolation (estimate-only); independent engineering approval remains pending. Fig.10-13 v2 quarantined; v3 full-resolution corrected estimate still needs independent engineering bounds/review.)
- [x] Add signed, piecewise-constant shaft torque distribution with equilibrium checks.
- [x] Add nominal elastic stress calculation for solid circular shaft sections under axial force, bending and torsion (not a design acceptance check).
- [x] Implement textbook 《机械设计》第十一版 Eq. (15-4)/(15-5) shaft bending/torsion equivalent stress with explicit torque-cycle classification.
- [x] Add exact Table 15-1 allowable bending stress lookup using material, heat treatment and blank diameter; add Eq. (15-5) allowable-stress comparison without interpolation.
- [x] Structure Table 15-1 bending/shear fatigue limits and expose provenance-backed material lookup for fatigue calculations.
- [x] Implement textbook shaft fatigue safety-factor equations (15-6)–(15-8) with explicit stress cycles and concentration/sensitivity inputs.
- [x] Structure Table 15-3 allowable torsional shear-stress ranges and implement preliminary solid/hollow shaft sizing per Eqs. (15-1)–(15-3), including explicit keyway diameter allowances.
- [x] Add source-backed exact-grid theoretical stress-concentration lookups for shaft shoulder fillets and transverse holes (Appendix Tables 3-2/3-3).
- [x] Add source-backed effective stress-concentration lookups for shaft keyways and external splines (Appendix Tables 3-4/3-5).
- [x] Structure and query surface-strengthening factor ranges for high-frequency quenching, nitriding, carburizing, cyaniding, roller burnishing and shot peening (Appendix Tables 3-9/3-11).
- [x] Add a preliminary, explicitly approximate digitization of steel notch-sensitivity qσ/qτ curves from Appendix Figure 3-1; manual review is mandatory and the data are not design-release quality.
- [x] Add preliminary, explicitly approximate digitizations of shaft size/shape factors εσ/ετ (Appendix Figures 3-2/3-3) and surface-quality factor βσ (Appendix Figure 3-4), with no extrapolation and mandatory manual review.
- [x] Implement combined shaft fatigue influence factors Kσ/Kτ from textbook Eqs. (3-12)/(3-16), preserving the distinction between local k and combined K.
- [x] Implement material mean-stress constants phi_sigma/phi_tau from Eqs. (3-6)/(3-15), with an explicit opt-in for the textbook phi_tau≈0.5*phi_sigma approximation.
- [x] Build an end-to-end shaft fatigue pipeline connecting Table 15-1 material limits, K_sigma/K_tau, phi_sigma/phi_tau and Chapter 15 S_sigma/S_tau/S_ca; separate numerical pass from human-reviewed release eligibility.
- [x] Add an independent Table 15-1-backed regression test for the textbook Figure 15-26 section-IV fatigue safety factors.
- [x] Implement Chapter 13 rolling-bearing dynamic equivalent load, rating life, temperature factor, deep-groove ball bearing X/Y/e selection and static capacity checks.
- [x] Extend Table 13-5 X/Y/e selection to angular-contact ball bearings; add explicit catalogue-input paths for tapered-roller and self-aligning bearing families.
- [x] Implement Chapter 6 standard parallel-key size/length selection and working-face pressure checks from Tables 6-1/6-2; optional shear check requires separate allowable input.
- [x] Implement Chapter 14 coupling service factor lookup, design torque and catalogue-based torque/speed/bore/shaft-extension checks.
- [x] Create an A6-specific project input profile and calculate the belt-conveyor working point from task-book data; keep transmission efficiencies and motor power unresolved until the designated course-design book is verified.
- [x] Add an A6 kinematic motor-speed/V-belt/two-stage gear ratio candidate evaluation and verify predicted working-speed deviation against the taskbook ±5% requirement; no motor model or A9 efficiency values are imported.
- [x] Implement Chapter 8 ordinary V-belt service-factor lookup, pulley diameter series, geometry, corrected per-belt power, belt count, initial tension and shaft load.
- [x] Digitize Table 8-2 standard belt lengths/KL and Table 8-4 basic per-belt power P0; exact-grid lookups reject missing cells and out-of-grid inputs.
- [x] Digitize Table 8-5 per-belt power increment ΔP0 and connect P0/ΔP0/Kalpha/KL into a single corrected per-belt power and belt-count calculation.
- [x] Add a chapter 15 Figure 15-26 worked-example regression benchmark for combined bending/torsion stress and fatigue safety factors.
- [x] Add stepped-shaft geometry segments, local diameter lookup and left/right shoulder boundary handling; connect to section analysis.
- [x] Map spur-gear radial/tangential force magnitudes into shaft y-z coordinates using explicit designer-supplied orientation and direction signs.
- [x] Add an integration test proving mapped gear loads can feed the shaft statics solver.
- [x] Add signed, piecewise-constant shaft torque distribution with equilibrium checks.
- [x] Add nominal elastic stress calculation for solid circular shaft sections under axial force, bending and torsion (not a design acceptance check).
- [x] Add Markdown report generation for multi-stage transmission shaft states and stage losses.
- [x] Run complete committed Python unit suite in GitHub Actions (24 passed on Python 3.11/Linux).
- [ ] Run the current complete suite in the user's Windows environment (GitHub Actions: 518 tests passed on Python 3.11/Linux in run 50601397638; Windows full-suite run still pending; earlier user evidence: 234 tests).
- [ ] Build and verify core machine-element calculators: shafts, gears, bearings, keys, fasteners, springs, couplings and seals.
- [ ] Expand beyond basic powertrain into gear geometry, mechanisms and system-level calculations.
- [ ] Add material selection, fatigue, stiffness, buckling and reliability checks.
- [ ] Validate every implemented formula against textbook examples and independent benchmarks.
- [ ] Maintain unit, boundary, regression and property-based tests.

## Phase 3 — CAD and drawing automation
- [x] Define a model-neutral, unit-explicit stepped-shaft calculation-to-CAD payload with revolve profile, independent theoretical volume and envelope check values.
- [x] Add an experimental SolidWorks 2023 VBA macro generator with payload validation and code-generation tests; this is not yet a verified runtime adapter.
- [ ] Execute the generated macro in the user's SolidWorks 2023 environment; save/reopen the SLDPRT and independently compare body count, envelope and volume.
- [ ] Verify SolidWorks 2023 API/MCP connection and supported operations.
- [ ] Build parametric part creation and model inspection workflows.
- [ ] Build assembly, mate, interference and mass-property checks.
- [ ] Build drawing generation and drawing/model consistency checks.
- [ ] Integrate CAXA for 2D drafting and drawing output.
- [ ] Add neutral-format export/reopen validation.

## Phase 4 — CAE and engineering verification
- [ ] Inventory available simulation software and licensing.
- [ ] Establish simulation input conventions and material/boundary-condition provenance.
- [ ] Build appropriate static, modal, thermal, fatigue, motion and fluid-analysis workflows.
- [ ] Compare simulation results with analytical estimates and physical tests where required.
- [ ] Record mesh/time-step sensitivity and limitations.

## Phase 5 — Skills and engineering agents
- [ ] Build reusable skills for requirements intake, source retrieval, calculation, CAD, drawings and review.
- [ ] Build task planner and engineering workflow state model.
- [ ] Add tool permissions, human approval checkpoints and recovery behavior.
- [ ] Build a critic/reviewer agent that checks assumptions, equations, units, geometry and evidence.
- [ ] Ensure agents cannot silently promote unverified results to released engineering data.

## Phase 6 — Project portfolio and lifecycle
- [x] Retain the A6 coursework project as a historical calculation regression sample only; it is not the long-term system target.
- [ ] Complete a first non-reducer engineering project through requirements, calculations, CAD, drawings, assembly and report.
- [ ] Build independent projects for shafts, mechanisms, fixtures, automation equipment and other real engineering tasks; reuse common capabilities across domains.
- [ ] Reuse common knowledge/calculation/CAD workflows across projects.
- [ ] Capture field feedback, defects, revisions and lessons learned.

## Release maturity
Each capability is tracked from M0 to M5 as defined in ENGINEERING-DOMAIN-MAP.md:
- M0 Not covered
- M1 Source-indexed
- M2 Structured knowledge
- M3 Calculable and tested
- M4 Tool-integrated
- M5 Project-validated

A phase is not complete merely because files or prompts exist. Completion requires evidence at the appropriate maturity level.

## Immediate next execution sequence

1. [x] Complete second-pass visual review of Fig.10-8 KV (printed p.207/PDF p.210), add bounded estimate-only interpolation and tests. C remains an explicit caller-selected gear-transmission precision coefficient; straight spur gears use the medium-level precision curve and pitch-line speed at the face-width midpoint. The helper is permanently marked non-release because source samples remain approximate.
2. [ ] Complete engineering closeout of Fig.10-13 (printed p.210/PDF p.213). 2026-12-20: the v2 53-point Hough trace was quarantined because its claimed 600-dpi coordinate system and x-axis tick locations did not match the canonical full-size raster. v3 directly measures 67 strip-center estimates on the verified 1800×2100 crop, with axis calibration and local reading halfwidth. A separate structural review now confirms all five curves are strictly monotonic, their ordering is preserved at 12 common KFβ samples, and all 67 pixel coordinates reproduce the stored values. This is internal consistency only, not independent source truth; scan distortion/line-width system error and human visual approval remain pending. Added seven regression tests; GitHub Actions run 50588579110 passed all 462 tests on Python 3.11/Linux. All old residual claims for v2 are withdrawn. KFβ must never be copied from KHβ.
   Reusable chart calibration and shape-preserving MonotoneCurveTrace interpolation utilities remain trace-support only; no extrapolation by default.
   2026-12-20 v1.99: re-rendered Fig.10-13 at 300/600 dpi; 67/67 source-curve ink locations reproduce within 0.5 px at both resolutions. Grid-line skew quantified (300-dpi full-span drift: horizontal ~3.1 px, vertical ~4.5 px); conservative full-span bounds (10 px KFβ x, 7 px KHβ y at 600 dpi) are now linearly propagated into v4 per-point halfwidths, while v3 raw data remain unchanged. Code CI run 50600811307 passed 518/518. Curve/material review and engineering approval remain open.
3. [x] Audit Table 10-3 KHα/KFα applicability for the implemented external straight-spur rows; preserve the lower-bound status and reject unsupported helical-gear inputs. Table 10-4: the original scan is readable from the uploaded first-four-parts textbook PDF and confirms the three transcribed values 1.690, 1.639 and 1.469 are printed as shown. No publisher erratum or reliable alternate edition is available; retain all three default blocks. Do not treat GitHub's LFS pointer response as the source PDF itself.
4. [ ] Complete source-backed allowable contact/bending fatigue stress selection. 2026-12-20: Fig.10-18/19 group 1/2 labels corrected from original leader lines, and Fig.10-19 groups 3/4 share Nc. Six legacy endpoint/segment/trace CSVs quarantined; v2 16 source-read endpoint estimates preserve crop hashes and printed/PDF pages. **New v3 Fig.10-19 KHN source-image centerline trace:** 156 raw points across four caption-mapped groups; source crop matched to the 250-dpi PDF p.222 raster (NCC 0.9999927), exact crop rectangle and file/pixel hashes recorded; log-N and piecewise KHN axis anchors and local pixel uncertainty are retained. All four traces have strictly increasing N and non-increasing KHN; dashed group 1 gaps are not interpolated. Recalibrated N0/Nc estimates differ by about 4–7% from v2 endpoints, so v2 is retained as historical evidence and not treated as ground truth. v3 remains estimate-only; N>Nc cross-hatched empirical area excluded and not released. Fig.10-18 v3 trace is complete as an estimate-only source-image trace; independent review and approval remain open. Fig.10-21(a) now has six material/quality centerline traces with 228 points; the original 28 local candidate points are cross-checked against the new traces (median nearest distance 2.24 px, max 3.61 px). Fig.10-21(c) has 34 right-side plus 27 left-side candidate points (61 total). The panel registry's four legend-family names were reconciled with the mapping CSV and method JSON, and the style-to-legend dictionary was visually checked against the original source raster; the v2 source-image branch crosswalk maps all five right-hand branches and three left-side fragments to material-family candidates; two left solid fragments remain ambiguous between tempered alloy steel and tempered carbon steel. Left/right fragments are not geometrically joined. GitHub Actions run 50589571828 passed all 464 tests on Python 3.11/Linux. GitHub serves the textbook PDF as an LFS pointer; the original uploaded textbook PDF was available in this session for page-level raster review. Future work still requires the local source PDF or the LFS object; do not mistake the pointer for the PDF bytes. Added a cross-file regression test; GitHub Actions run 50589007494 passed all 463 tests on Python 3.11/Linux. Fig.10-21(d) now has 27 candidate points across six branches: 18 thin-solid surface-hardened steel/cast-steel points plus 9 sparse thick-solid carburized-steel points (3 per ME/MQ/ML branch); the latter remain ambiguous against grid/annotation overlap and require independent review. A new audit confirms each carburized branch is retained as exactly three sparse, near-horizontal candidates (no interpolation/extrapolation); two regression tests protect this gate. These candidates remain not design-release. GitHub Actions run 50590149113 passed all 466 tests on Python 3.11/Linux. Fig.10-20(a/b) source legend crosswalk and source-overlay checks are complete; Fig.10-20(e) line-style mapping is verified; Fig.10-21(b) source line mapping/overlay is complete. Independent numerical/material applicability review and engineering approval for these panels remain open. 2026-12-20: Fig.10-20(d/e) line-style/material-family crosswalk is now visually verified against the original 600-dpi legend; numerical/material engineering review and release remain open. Fig.10-20(d) now has a 51-point six-branch HRC/HV centerline estimate; Fig.10-21(e) has a 75-point six-branch HRC/HV estimate. Both remain estimate-only and require independent engineering review. Eq.(10-14) rejects known-book wrong page pairs and non-finite/negative uncertainty; real candidate/legacy status rejection tested. Existing material/treatment/quality/hardness/axis and extrapolation approval gates remain. Table 10-1 static strength is not a fatigue limit. Table 10-3 16 exact and 4 lower-bound cells retained; Fig.10-8 and Table 10-4 limits unchanged.
  - [x] Reconcile Example 10-1 material states, KFN/KHN group-1 applicability and textbook-stated fatigue factors with original printed pages; retain the unspecified ME/MQ/ML branch as unresolved.
5. [x] Add independent Example 10-1 arithmetic regression (printed pp.222–226/PDF pp.225–229). Source correction: printed p.218/PDF p.221 specifies general bending SF=1.25–1.5 and SF≥1.5 specifically for straight bevel gears. Example 10-1 SF=1.4 is not a textbook contradiction. Retain the existing conservative project SF≥1.5 spur-gear policy without claiming it is a textbook requirement. Baseline CI run 50524726199: 410 tests passed. Current reconstructed Linux workspace and GitHub Actions run 50578564422 both passed 417 tests (head b1bd890a). Windows full-suite testing still pending.
- [x] Complete source-legend material crosswalk and source-overlay review for Fig.10-20(a/b): panel a five traces/30 points, all 30 within 5 px; panel b four traces/28 points, all 28 within 2 px; preserve estimate-only gate (2026-12-20; existing regressions included in 518-test CI run 50601397638).
- [x] Independently visually verify Fig.10-20(d/e) material-family line styles against the 600-dpi original legend; refine condition-gate status to distinguish source mapping from engineering approval; correct the Fig.10-20(e) audit PDF hash typo (2026-12-20; CI run 50601397638, 518/518).
- [x] Propagate conservative full-span scan/grid-skew bounds into a new Fig.10-13 v4 uncertainty dataset and inverse-calculation payload; preserve v3 raw coordinates/values, use linear worst-case halfwidth addition, retain estimate-only gate (2026-12-20; CI run 50600811307, 518/518).
- [x] Correct Example 10-1 fatigue-cycle regression to include two shifts/day and the final 77/24 tooth ratio; add a regression confirming both gear cycle counts lie beyond every registered Nc endpoint for Fig.10-18/19 (2026-12-20; CI run 50600457783, 517/517).
- [x] Correct Chapter 10 source interpretation and quarantine known incorrect trace data; verify corrected source references, candidate status and Eq.(10-14) rejection with regressions (2026-12-20, v1.71).
- [x] Add a non-release inverse Figure 10-13 interface: estimate KFβ from supplied KHβ and b/h using the 67 v3 source-image estimates, piecewise-linear inverse interpolation, propagated reading uncertainty and strict no-extrapolation; preserve estimate-only status (2026-12-20, v1.93; five regression tests; GitHub Actions run 50597390062 passed all 506 tests on Python 3.11/Linux).
- [x] Connect exact-grid Table 10-4 KHβ selection to Figure 10-13 inverse KFβ estimation; retain source-anomaly blocking, no extrapolation, full provenance and non-release state (2026-12-20, v1.94; four regression tests; GitHub Actions run 50597622365 passed all 510 tests on Python 3.11/Linux after correcting one test's expected validation message).
- [x] Assemble straight-spur-gear load factors from Table 10-2 KA, Figure 10-8 KV, Table 10-3 KFα/KHα, Table 10-4 KHβ and Figure 10-13 KFβ; preserve explicit curve-C choice, KA lower-bound ambiguity, source-anomaly blocks, no extrapolation and estimate-only result gate (2026-12-20, v1.95; five regression tests; GitHub Actions run 50597819678 passed all 515 tests on Python 3.11/Linux).
- [x] Reconcile the ten Fig.10-20/10-21 material-panel applicability rows with current trace inventory and source-review status; preserve historical endpoint datasets separately and retain unresolved branches/no-design-release gates (2026-12-20, v1.96; regression update; latest code CI 516/516 passed in run 50599703723).
- [x] Produce a reproducible, estimate-only source-image centerline trace for Fig.10-19 KHN (156 points, four groups; printed p.219/PDF p.222); retain axis anchors, crop/page hashes, per-point uncertainty and no-release status (2026-12-20, v1.72; five regression tests; CI success).
- [x] Produce a reproducible, estimate-only source-image centerline trace for Fig.10-18 KFN (269 points, four groups; printed p.218/PDF p.221); correct the legacy axis-anchor coordinate mismatch, retain hashes and per-point uncertainty (2026-12-20, v1.73; five regression tests; CI success).
- [x] Extend Fig.10-20(c) from five right-hand labelled curves/30 points to five additional left-side local branches/27 points; retain quality labels, observed line style, source hashes, axis provenance and unresolved material-family crosswalk (2026-12-20, v1.74; five regression tests; CI success).
- [x] Cross-check all ten Fig.10-20(c) branches against the original 600-dpi legend: map five right-hand solid branches by thick/thin stroke weight and two left dashed branches by dash-dot/dashed pattern; keep three ambiguous left solid fragments as dual candidates, no geometry auto-joining, no design release (2026-12-20, v1.87; five regression tests; GitHub Actions run 50593076635 passed all 486 tests on Python 3.11/Linux).
- [x] Cross-check Fig.10-21(c) right five branches and left five fragments against the 600-dpi source legend: map all five right branches and three left dashed/dash-dot fragments; keep two left solid fragments as dual candidates; preserve 61 estimate-only points and no-design-release gate (2026-12-20, v1.88; regression updates; GitHub Actions run 50593876401 passed all 486 tests on Python 3.11/Linux).
- [x] Structure Fig.10-20(d/e) into six material/treatment applicability branches, separate core-hardness/J=12 mm gates and HRC/HV axis rules; preserve not-digitized/not-release status (2026-12-20, v1.75; CI success, 438 tests).
- [x] Digitize Fig.10-20(d/e) on the 600-dpi source raster: d has six branches/51 points; e has eight branches/69 points; calibrate HRC/HV axes independently, preserve no-extrapolation and treatment/condition gates; all 120 points remain estimate-only/not-design-release (2026-12-20, v1.92; cross-file regression; GitHub Actions run 50597148431 passed all 501 tests on Python 3.11/Linux).
- [x] Upgrade Fig.10-21(a) from 28 local candidate points to six source-image centerline traces/228 points; map three cast-iron families and ME/ML=MQ branches from the original legend, cross-check all 28 legacy points within 3.61 px (2026-12-20, v1.76; seven regression tests; CI success, 445 tests).
- [x] Extend Fig.10-21(c) with five left-side local branches/27 estimate-only points; preserve original quality labels, provisional line-style observations, 600-dpi source-page/crop hashes, axis calibration and uncertainty; leave four-family material crosswalk unresolved (2026-12-20, v1.77; five targeted regression tests pass locally; GitHub Actions run 50586262022 passed all 450 tests on Python 3.11/Linux).
- [x] Trace Fig.10-21(d) thin-solid surface-hardened steel/cast-steel ME/MQ/ML branches (18 estimate-only points); independently calibrate HRC and HV axes, preserve effective-layer-depth gate, and leave thick-solid carburized-steel branches pending (2026-12-20, v1.78; five targeted regression tests pass locally; GitHub Actions run 50586933920 passed all 455 tests on Python 3.11/Linux).
- [x] Add sparse source-image candidates for the thick-solid carburized-steel ME/MQ/ML branches in Fig.10-21(d) (3 points per branch; 9 additional points, 27 total across six branches); explicitly retain grid-overlap ambiguity and no-release status (2026-12-20, v1.79; five targeted regression tests pass locally; GitHub Actions run 50588086264 passed all 455 tests on Python 3.11/Linux).
- [x] Digitize the six visible Fig.10-21(e) branches as 75 source-image centerline estimates with separate HRC/HV calibrations, source crop hashes, no HRC extrapolation and no-design-release gates (2026-12-20, v1.90; GitHub Actions run 50595768787 passed all 491 tests on Python 3.11/Linux).
- [x] Digitize Fig.10-20(d) six visible carburized/surface-hardened steel branches as 51 source-image centerline estimates; preserve core-hardness/J=12 mm/effective-layer-depth gates, separate HRC/HV axes, terminal MQ step and no-release status (2026-12-20, v1.91; GitHub Actions run 50596375032 passed all 496 tests on Python 3.11/Linux).
6. [ ] Hold SolidWorks real-model testing until the user-requested Chapter 10 closeout gate is passed and reported. After that, synchronize the local repository, implement/run the SolidWorks 2023 stepped-shaft adapter, create/save/reopen one SLDPRT, compare measured dimensions and volume, then generate and inspect a drawing.
7. Continue CAXA and AutoCAD 2D drawing automation after the SolidWorks model/drawing consistency gate is proven.
