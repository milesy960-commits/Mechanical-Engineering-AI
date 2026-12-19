# Python Mechanical Engineering Calculation Engine

## Purpose
Build reusable, unit-aware, testable engineering calculation modules. Calculators must be independent of any one course-design assignment.

## Package direction
- src/mechcalc/core/: units, validation, common result types and provenance.
- src/mechcalc/transmission/: gears, belts, chains, shafts and drivetrain calculations.
- src/mechcalc/machine_elements/: bearings, keys, splines, fasteners, springs, couplings and seals.
- src/mechcalc/structures/: strength, stiffness, buckling, fatigue and structural checks.
- src/mechcalc/materials/: material properties and allowable data with source/revision metadata.
- src/mechcalc/optimization/: constrained sizing and trade studies.
- tests/unit/: formula-level tests and input validation.
- tests/benchmarks/: textbook examples and independently checked cases.
- data/reference/: structured reference datasets; each row retains source and applicability metadata.

## Mandatory calculator interface
Each public calculator should:
1. accept named inputs with explicit units;
2. reject invalid or dimensionally inconsistent values;
3. state assumptions and applicability limits;
4. return values with units, intermediate values and warnings;
5. return provenance IDs for formulas and datasets;
6. expose deterministic functions suitable for unit tests;
7. distinguish preliminary, checked and released results.

## Test strategy
- Formula unit tests and dimensional checks.
- Boundary and invalid-input tests.
- Textbook example regression tests.
- Independent benchmark calculations.
- Property-based tests for monotonicity/invariants where useful.
- Regression tests whenever formulas or reference data change.

## Current implementation
The initial A6 work-machine pre-calculation script is stored under 07-Mechanical-Knowledge/06-计算工具/. It is a prototype and should later be migrated into this reusable package structure after its inputs and test expectations are reviewed. Do not claim broad calculation-engine coverage yet.
