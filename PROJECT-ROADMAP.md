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
- [ ] Structure gear material allowable-stress tables and complete all load factors KA/KV/KFα/KFβ/KHα/KHβ with source/applicability checks. (KA, Table 10-3 Kα, and Table 10-4 KHβ now have source-backed implementations. Figure 10-8 KV now has 49 visual estimates across C=6–12, source-overlay review and no-extrapolation PCHIP interpolation (estimate-only); independent engineering approval remains pending. Fig.10-13 KFβ still needs independent error bounds/review.)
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
- [ ] Run the latest complete 254-test suite in the user's Windows environment. (User ran 234 tests successfully on Windows on 2026-12-19; the later 20 tests and new CAD bridge still need a Windows rerun.)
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
2. [ ] Complete the independent engineering closeout review for Fig.10-13 (printed p.210/PDF p.213). Axis semantics are x=KFβ, y=KHβ; the 53-point nonlinear local-Hough trace covers b/h=∞,12,6,4,3 and keeps all values estimate-only. The 600-dpi source page (4248×6006 px), fixed crop rectangle [1300,900,3100,3000], canonical crop PNG SHA-256 and decoded RGB pixel-array SHA-256 are now recorded. Re-cropping the page reproduces the canonical crop exactly (maximum channel difference 0; changed channel count 0). Axis-specific uncertainty propagation (x: RSS of 1.5 px pick + 1 px calibration; y: RSS of 2 px centerline pick + 1 px calibration) reproduces all 53 CSV uncertainty values. Source overlay has been reproduced: five curve groups/order match; 50 non-seeded points have nearest grid-suppressed curve pixels within 6 px (mean 0.4809 px, max 3.6056 px), while three left-boundary intersections are manually seeded. These raster distances are not statistical confidence intervals or engineering tolerances. Remaining: independent visual/engineering review of the dense low-value end and approval of any corrections. The earlier first-order global line fit remains rejected and must never be used as design data. KFβ must never be copied from KHβ.
   Reusable chart calibration and shape-preserving MonotoneCurveTrace interpolation utilities remain trace-support only; no extrapolation by default.
3. [x] Audit Table 10-3 KHα/KFα applicability for the implemented external straight-spur rows; preserve the lower-bound status and reject unsupported helical-gear inputs. Table 10-4: the original scan is readable from the uploaded first-four-parts textbook PDF and confirms the three transcribed values 1.690, 1.639 and 1.469 are printed as shown. No publisher erratum or reliable alternate edition is available; retain all three default blocks. Do not treat GitHub's LFS pointer response as the source PDF itself.
4. [ ] Complete source-backed allowable contact/bending fatigue stress selection from Chapter 10 material/life-factor figures and tables (including life-cycle and safety-factor conditions). Table 10-1 tensile/yield values are not allowable fatigue stresses. Fig.10-18/10-19 now have four-group N0/Nc endpoints, multi-tick axis calibrations, and 28-point-per-figure independent source-raster centerline traces (7 samples per group), with pixel-fit RMS about 1.0–1.45 px and propagated pixel/axis uncertainty; source-image overlay visual review passed for all eight curves, but N0/Nc and group assignments remain manually read, all values are estimate-only, and N>Nc hatch-zone selection requires explicit human review; Fig.10-20/10-21 have five-panel material/axis/ME-MQ-ML metadata maps and a source-condition audit for all ten panels, including dual HRC/HV axes, heat-treatment restrictions, core hardness and effective-layer-depth conditions. Fig.10-20(a) has five cast-iron curve traces, all 30 samples source-overlaid (mean nearest grid-suppressed pixel distance 0.873 px, max 4.197 px); the printed legend crosswalk is now resolved: a_curve_01/a_curve_03=可锻铸铁, a_curve_02/a_curve_04=灰铸铁, a_curve_05=球墨铸铁; Fig.10-20(c) now has 30 local-Hough centerline samples across five right-hand labelled ME/MQ/ML=MQ/ML branches, but material line-style crosswalk and left-side partial branches remain unresolved. Fig.10-21(c) now has 34 local-Hough centerline samples across five right-hand labelled branches (ME, ME, MQ, ML=MQ, ML); its material line-style crosswalk and left-side fragments also remain unresolved. Fig.10-21(b) has 28 Hough-traced points for normalized steel/cast steel; all four curve groups were source-overlaid and all 28 samples fall within 4 px of grid-suppressed source pixels (mean 0.714 px, max 3 px). Fig.10-20(b) and Fig.10-21(b) retain their earlier endpoint-derived provisional estimates. All curve data remain estimate-only and non-release; the Fig.10-13 independent low-value-end review, Fig.10-18/10-19 N0/Nc and group verification, remaining Fig.10-20/10-21 panel traces/conditions, and end-to-end release gates remain open. Table 10-3 (printed p.207/PDF p.210) is now digitized as 20 normalized rows: 16 exact cells and four lower-bound cells covering hard/non-hard tooth surfaces and spur/helical cylindrical gears. The low-load '<100 N/mm' column applies to accuracy grade 5 or lower precision (grade number >=5) and yields only >=1.2 for spur or >=1.4 for helical gears; grade numbers <5 are rejected. The separate text rule KHα=KFα=1 is explicitly for straight bevel gears, not straight cylindrical spur gears. Eq.(10-14) now has a provenance gate requiring approved_design_release status, matching material/hardness metadata, explicit requested quality grade (including ML=MQ shared-curve semantics and the reviewed MQ_ML_MIDPOINT grade), correct figure pairs and explicit extrapolation approval; current estimate-only chart data are rejected. A post-Nc empirical-region record builder requires an explicit caller-supplied KN, N>Nc, material group and engineering rationale, and produces a non-approved record. A new MQ/ML midpoint builder requires matching, separately approved MQ and ML source data, including matching material-treatment condition and chart-abscissa metadata; it propagates both source uncertainties conservatively, computes an arithmetic midpoint only as a manual-review candidate, and keeps it blocked until an engineer explicitly approves the midpoint datum.
5. [x] Add an independent full textbook gear worked-example benchmark for Example 10-1 (printed pp.222–226/PDF pp.225–229), including intermediate factors, cycle counts and stress calculations. Latest successful code/test CI run 50523705289 passed 404 tests, including Fig.10-13 crop-pixel identity and axis-specific uncertainty propagation, Fig.10-20(a) material legend crosswalk and source-overlay audit, Fig.10-21(b) four-curve overlay audit, Fig.10-8 KV estimate-only interpolation, Table 10-3 lookups, and strict Eq.(10-14) provenance gates. A later docs-only audit note commit 0f1f49ba has no separate CI run yet. [ ] Re-run the full suite in the user's Windows environment; the last user-provided Windows screenshot verified 234 tests only. Important source inconsistency recorded: p.218 states straight-spur bending SF≥1.5, while Example 10-1 uses SF=1.4; the engine retains the stricter SF≥1.5 guard.
6. [ ] Hold SolidWorks real-model testing until the user-requested Chapter 10 closeout gate is passed and reported. After that, synchronize the local repository, implement/run the SolidWorks 2023 stepped-shaft adapter, create/save/reopen one SLDPRT, compare measured dimensions and volume, then generate and inspect a drawing.
7. Continue CAXA and AutoCAD 2D drawing automation after the SolidWorks model/drawing consistency gate is proven.
