# Python Mechanical Engineering Calculation Engine

## Purpose
Build reusable, unit-aware, testable engineering calculation modules. Calculators must be independent of any one course-design assignment.

## Current package layout
- src/mechcalc/core/: shared explicit-unit quantities, source/formula provenance and structured calculation-result envelope (initial limited unit set).
- src/mechcalc/transmission/: drivetrain, gear, belt, chain and transmission calculations.
- src/mechcalc/machine_elements/: shaft statics and explicit spur-gear-to-shaft load mapping; future bearings, keys, splines, fasteners, springs, couplings and seals.
- src/mechcalc/structures/: future strength, stiffness, buckling, fatigue and structural checks.
- src/mechcalc/materials/: future material properties and allowable data with source/revision metadata.
- src/mechcalc/optimization/: future constrained sizing and trade studies.
- tests/unit/: formula-level tests and input validation.
- tests/benchmarks/: textbook examples and independently checked cases.
- data/reference/: structured reference datasets with source and applicability metadata.

## Implemented in v0.1
- Work-machine useful power, drum speed and torque from tangential force, linear speed and drum diameter.
- Shaft torque from power and rotational speed.
- Single-stage and multi-stage power/speed/torque transfer using per-stage ratio and efficiency; returns every shaft state, cumulative ratio/efficiency and stage/total power losses.
- Two-stage expanded cylindrical reducer ratio split using the course-design textbook reference relation i1=sqrt(k*i), i2=i/i1, with k constrained to 1.3–1.4.
- Standard external spur-gear mesh force magnitudes: tangential, radial, normal and zero axial force under the stated spur-gear assumptions.
- Markdown transmission report generation with shaft-state and per-stage power-loss tables.
- Shaft statics for two ideal supports with transverse point loads (including overhangs), uniform distributed loads over finite intervals, and applied bending couples; calculates signed reactions, two-plane shear, bending moments, resultant moments and left/right discontinuity stations.
- Explicit spur-gear force mapping into a shaft y-z coordinate frame, with designer-supplied radial orientation and force direction signs; returns a shaft point-load object ready for statics analysis.
- Piecewise-constant shaft torque distribution from signed applied torques, with global equilibrium checks and left/right torque-jump stations.
- Nominal elastic stress calculation for a solid circular shaft section under axial force, bending moment and torque; returns axial/bending normal stress, torsional shear stress, von Mises stress and maximum shear stress. This is not an allowable-stress or fatigue design check.
- Combined shaft-section analysis that takes bending moments from the two-plane statics solver, internal torque from the torque diagram, and a supplied local solid-round diameter to report nominal stresses at the requested section.
- Textbook-backed shaft bending/torsion equivalent stress per 《机械设计》第十一版 Eq. (15-5), with explicit torque-cycle case (steady/pulsating/alternating → α=0.3/0.6/1.0); the code does not infer the torque load cycle or perform allowable-stress acceptance.
- Stepped-shaft geometry model with contiguous diameter segments, local diameter lookup, and left/right shoulder-boundary selection; feeds the selected local diameter into the combined shaft-section analysis.
- Table 15-1 source-backed shaft allowable bending stress lookup by material, heat treatment and blank diameter range (not finished shaft diameter); Eq. (15-5) can now be compared with the selected allowable stress. No interpolation or inferred heat treatment is allowed.
- Table 15-4 section-modulus calculations for solid/hollow circular shafts, single keyway, two opposed keyways and transverse hole; the general Eq. (15-4) calculation accepts separate bending and torsional section moduli W/WT. Spline-shaft formula remains registered but disabled pending independent validation.
- Shaft fatigue safety factors per textbook Eqs. (15-6)–(15-8), with explicit fatigue limits, stress amplitudes/means, effective stress concentration factors and mean-stress sensitivity factors. Table 15-1 bending/shear fatigue limits are selected by exact material, heat treatment and blank-diameter range, with source-page provenance.
- Preliminary solid/hollow shaft diameter sizing per textbook Eqs. (15-1)–(15-3) and Table 15-3 allowable torsional shear-stress ranges; explicit keyway diameter allowances are checked against the textbook's diameter bands.
- Source-backed shaft notch lookups: theoretical stress concentration for shoulder fillets (Appendix Table 3-2) and transverse holes (Appendix Table 3-3); effective stress concentration for keyways (Appendix Table 3-4) and external splines (Appendix Table 3-5). Exact table-grid lookups only; no interpolation.
- Preliminary digitization of steel notch-sensitivity qσ/qτ curves from Appendix Figure 3-1, with explicit estimate warning, bounded piecewise-linear interpolation and mandatory opt-in; not approved for engineering release.
- Preliminary digitization of bending size/shape factors εσ (Figure 3-2), torsional size factors ετ (Figure 3-3) and surface-quality βσ curves (Figure 3-4); all are opt-in chart estimates with bounded interpolation and manual-review warnings. The textbook approximation βτ≈βσ is flagged as an approximation.
- Shared core types for explicit units/conversions, source references with printed/PDF page metadata, formula applicability/verification status and structured calculation results.
- Nine unit tests for nominal calculations, ratio closure, multi-stage shaft states, torque consistency and invalid inputs.

## Verification result
The repository currently contains 145 test methods: nine powertrain tests, two spur-gear force tests, one report-rendering test, seventeen shaft-statics tests, seven gear-to-shaft mapping/integration tests, six shaft-torsion tests, twenty-two nominal/textbook shaft-stress, section-modulus and worked-example tests, nine combined shaft-section tests, six stepped-geometry tests, seven material-allowable lookup tests and six core-data-model tests. Independent arithmetic spot-checks were run for the 20-degree spur-gear force equations and a two-stage power/efficiency example; the expected values matched. GitHub Actions run #8 executed the prior complete suite on Python 3.11/Linux: **24 tests passed**. GitHub Actions run #22 executed the prior complete 35-test suite on Python 3.11/Linux: **35 tests passed (OK)**. GitHub Actions run #34 executed the 48-test suite (including gear-to-shaft mapping and shaft torque distribution) on Python 3.11/Linux: **48 tests passed (OK)**. GitHub Actions run #43 executed the 58-test suite on Python 3.11/Linux: **58 tests passed (OK)**. GitHub Actions run #51 executed the complete 64-test suite on Python 3.11/Linux: **64 tests passed (OK)**, including textbook Eq. (15-4)/(15-5) stress/load-case checks. GitHub Actions run #61 executed the complete 73-test suite on Python 3.11/Linux: **73 tests passed (OK)**. GitHub Actions run #70 executed the complete 83-test suite: **83 tests passed (OK)**, including Table 15-1 material allowable lookup and textbook shaft strength checks. GitHub Actions run #81 executed the complete 84-test suite on Python 3.11/Linux: **84 tests passed (OK)**. A dedicated regression test prevents confusing Table 15-1 blank diameter with finished shaft diameter. GitHub Actions run #87 executed the complete 89-test suite on Python 3.11/Linux: **89 tests passed (OK)**. GitHub Actions run #96 executed the complete 98-test suite: **98 tests passed (OK)**, including the textbook Figure 15-26 shaft fatigue worked-example benchmark. GitHub Actions run #103 executed the complete 103-test suite on Python 3.11/Linux: **103 tests passed (OK)**, including Table 15-1 fatigue-limit lookups and provenance-backed fatigue checks. GitHub Actions run #107 executed the complete 107-test suite: **107 tests passed (OK)**, including Table 15-4 single-keyway, opposed-double-keyway and transverse-hole section-modulus checks. GitHub Actions run #112 executed the complete 109-test suite: **109 tests passed (OK)**, including spline-shaft section-modulus and geometry validation. GitHub Actions run #118 executed the complete 115-test suite: **115 tests passed (OK)**, including solid/hollow preliminary shaft sizing and keyway diameter allowance checks. GitHub Actions run #127 executed the complete 126-test suite: **126 tests passed (OK)**, including source-backed shoulder/hole theoretical factors and keyway/spline effective-factor table lookups. GitHub Actions run #132 executed the complete 131-test suite: **131 tests passed (OK)**, including surface-strengthening factor range lookups from Appendix Tables 3-9 to 3-11. GitHub Actions run #140 executed the complete 138-test suite: **138 tests passed (OK)**, including Figure 3-1 q-curve strength-label mapping, monotonicity, interpolation, opt-in and range guards. GitHub Actions run #146 executed the complete 145-test suite: **145 tests passed (OK)**, including Figure 3-2/3-3 size factors, Figure 3-4 surface-quality factors and explicit βτ approximation labeling. This covers the current unit tests, not yet textbook benchmark or project validation. The user's Windows Python environment has not yet been tested; no textbook benchmark or project validation has been completed.

## Engineering caveats
- The shared Quantity model currently supports a deliberately small unit set and dimension checking; it is not yet a full dimensional-analysis system and existing calculators have not all been migrated to it.
- The 9550 conversion factor is the conventional engineering approximation for kW, r/min and N·m.
- Stage efficiency must be defined per stage and bearing losses must not be double-counted.
- Shaft statics currently assumes two ideal supports at x=0 and x=L and supports transverse point loads, uniform distributed loads and applied bending couples, including overhung load regions. It does not handle non-uniform distributed loads, axial loads, deflection or stress.
- Shaft torque distribution currently uses signed discrete applied torques along a 1-D shaft and requires global torque equilibrium. It does not infer torque signs, gear direction, losses or torsional stiffness/angle of twist.
- Nominal shaft stress is currently limited to a homogeneous solid circular section with linear-elastic nominal formulas. The combined section helper uses the supplied local diameter and the chosen left/right side of any torque jump. A separate textbook equivalent-stress function implements Eq. (15-5) only when torque-cycle type is explicitly supplied. A stepped-shaft geometry model now selects local diameters on either side of shoulders, but it does not calculate notch effects. The Eq. (15-5) check now selects [σ-1] from Table 15-1 using exact material, heat-treatment and blank-diameter ranges. Fatigue equations (15-6)–(15-8) are implemented but require explicit user-supplied fatigue limits, stress cycles, concentration factors and mean-stress sensitivity; these factors are not inferred from geometry. Keyway/fillet stress concentration, size/surface corrections and standards-based acceptance remain incomplete.
- Spur-gear force functions return magnitudes only. The mapping helper requires the user to supply radial orientation and both force direction signs from the actual free-body diagram; it deliberately does not infer mesh side, rotation or torque direction. It covers only standard external spur gears, not helical or bevel gears.
- The textbook ratio split is a preliminary reference only. Gear diameter, immersion depth, lubrication, housing layout and strength may require adjustment.
- A passing unit test proves only the tested cases; independent textbook benchmark and project review remain required.

## Run tests
From this directory, with Python 3.10+:
```bash
python -m pip install -e .
python -m unittest discover -s tests/unit -v
```

The A6 work-machine prototype remains under 07-Mechanical-Knowledge/06-计算工具 until its interface and regression expectations are migrated and reviewed.
