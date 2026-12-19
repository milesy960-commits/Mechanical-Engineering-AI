# Python Mechanical Engineering Calculation Engine

## Purpose
Build reusable, unit-aware, testable engineering calculation modules. Calculators must be independent of any one course-design assignment.

## Current package layout
- src/mechcalc/core/: future shared units, validation, provenance and result types.
- src/mechcalc/transmission/: drivetrain, gear, belt, chain and transmission calculations.
- src/mechcalc/machine_elements/: future shafts, bearings, keys, splines, fasteners, springs, couplings and seals.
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
- Nine unit tests for nominal calculations, ratio closure, multi-stage shaft states, torque consistency and invalid inputs.

## Verification result
The test file now contains nine unit tests. Targeted isolated checks were run for multi-stage output states, per-stage/total power losses, and rejection of NaN/infinite inputs; these targeted checks passed. The complete committed test file has not yet been executed as a suite, and the Windows Python environment has not yet been tested. This is not a textbook benchmark or project validation.

## Engineering caveats
- Function names encode units; this first prototype does not yet use a dimensional-units library.
- The 9550 conversion factor is the conventional engineering approximation for kW, r/min and N·m.
- Stage efficiency must be defined per stage and bearing losses must not be double-counted.
- The textbook ratio split is a preliminary reference only. Gear diameter, immersion depth, lubrication, housing layout and strength may require adjustment.
- A passing unit test proves only the tested cases; independent textbook benchmark and project review remain required.

## Run tests
From this directory, with Python 3.10+:
```bash
python -m pip install -e .
python -m unittest discover -s tests/unit -v
```

The A6 work-machine prototype remains under 07-Mechanical-Knowledge/06-计算工具 until its interface and regression expectations are migrated and reviewed.
