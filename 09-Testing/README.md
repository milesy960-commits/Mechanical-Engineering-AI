# Engineering Verification and Regression Testing

Testing must cover engineering correctness as well as software execution.

## Test layers
- L1 Source tests: source identity, edition, page mapping, OCR/image transcription checks.
- L2 Formula tests: dimensional consistency, equation implementation and known examples.
- L3 Data tests: table completeness, units, footnotes, allowed ranges and invalid values.
- L4 Component tests: gears, shafts, bearings, fasteners, springs and other calculators.
- L5 CAD tests: rebuild status, dimensions, solid count, mass properties, interference and export/reopen.
- L6 CAE tests: mesh/solver setup, boundary conditions, convergence and analytical comparison.
- L7 Workflow tests: requirement-to-report pipeline, failure recovery, approvals and audit trail.
- L8 Project regression: previously validated projects rerun after changes to formulas, data, software or automation.

## Test case record
Every test should record:
- Test ID and capability under test.
- Source/example ID and revision.
- Inputs with units and assumptions.
- Expected result and tolerance.
- Actual result, software/environment version and timestamp.
- Pass/fail, reviewer and issue link.
- Whether it is a unit, benchmark, regression or project-level test.

## Release rule
A green test suite proves only the tested cases. It does not prove all engineering conditions are safe or valid. Safety-critical and regulated outputs require qualified human review.
