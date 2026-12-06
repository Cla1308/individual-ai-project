# Final verification review — 27 November 2026

50 of 50 checks passed; 0 failed.

This ChatGPT-assisted review used the raw CSV recovered from the submitted
historical autonomous ZIP. Its SHA-256 matches the recorded project input.
The review is not blind and uses the same data and SciPy distribution functions.
It is a verification rerun, not a third independent agent implementation.

## Completed

- Checked raw shape and valid education/grade values without changing the raw file.
- Checked the autonomous manifest's 14 recorded hashes against actual files.
- Checked the autonomous script hash against the historical correction-test record.
- Reran current workflow scripts 01, 02 and 03 in a separate copy. Their console
  logs and resulting tables are retained in this directory. Parsed numerical
  tables match the original saved tables exactly.
- Recomputed the 13 compared quantities from the raw CSV with SciPy and compared
  them against the saved workflow quantities (relative tolerance 1e-12, exact counts).
- Read both Excel workbooks: source rows match the raw CSV; cached verification
  values agree; headline exposure formulas and cached exposure values were checked.
  Excel itself was not launched; formulas were inspected and cached values checked.
- Inspected both original figures visually for labels, group counts and CI display.
- The report generator's 16 required checks passed when rebuilt from saved inputs.
- Eight targeted regression tests passed separately (tests/test_submission_fixes.py).

## Limits and interpretation

The full autonomous script was not rerun here because statsmodels is unavailable
in this review environment. The researcher subsequently completed the full script
with Python on her Windows computer; the uploaded results were checked separately
and match the original numerical outputs. See
local_python_rerun/verification_summary.md for this completed follow-up. Its original outputs, manifest and historical T1/T2/T3
records were inspected; those historical tests were not rerun. The independent
Excel calculation covers counts, means and their difference, not inference.
Original historical outputs were preserved. Reproduction logs are supplementary:
metadata hard-coded in historical scripts describes the original development,
not the current execution environment. Actual review package versions are in
review_environment.json.

The corrected education validation does not change the real sample: the original
education values satisfy codes 0–4. Numerical agreement does not validate causal
claims, the source mirror, or independence of students within the two schools.
The one-page personal reflection and final GitHub submission remain separate tasks.
