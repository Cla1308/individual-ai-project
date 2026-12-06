# Mistakes log

## Numerical reporting discrepancy

Verification date: 2026-11-12.
Method: Excel calculations on student-por.csv.

Checks:
1. Mean of G3: 11.90601, which rounds to 11.91.
   This agrees with the initial report.
2. Number of observations with G3 = 0: 15.
   This agrees with the initial report.
3. Sample standard deviation of Medu: 1.134552,
   which rounds to 1.13. The initial report stated 1.14.

Recorded as a numerical reporting discrepancy.
The cause has not yet been established.
Evidence: results/verifiche_iniziali.xlsx and the verification screenshot.

## Step 1 reconciliation (2026-11-16)

The reproducible rerun (script src/01_inspect_prepare.py, output
results/workflow/01_inspection_stats.csv) computes the Medu sample
standard deviation (ddof = 1) as 1.134551999953317, consistent with
the displayed Excel result 1.134552.

This reconciliation is consistent with the computational values, but
it does NOT establish the cause of the original discrepancy. Whether
the originally reported 1.14 came from rounding, transcription or a
different calculation remains unverified. No cause is recorded here.

## Step 2 logging defect (2026-11-26)

Defect: src/02_welch_g3.py accumulated the run log in memory
(log_lines) but never wrote it to results/workflow/02_welch_log.txt.
The file was reported as "produced" in the console output but was
never created on disk. The script also did not exit with a non-zero
status if the manual/library cross-check failed.

Discovery: an external review of the Step 2 numerical results and
figure recalculated the numbers from the uploaded prepared dataset and
found the defect by inspecting the uploaded script and running temporary
reruns in the review environment (no log file existed in
results/workflow/). The reviewer did not have direct access to the
researcher's computer. The review was not blind: it shared the data and
the SciPy distribution functions.

Impact: the defect affected the SAVED AUDIT TRAIL only. The numerical
results of the Step 2 run were unaffected: group sizes, means, sample
SDs, the mean difference, the Welch t statistic, df, p-value and 95%
CI were computed and saved to CSV normally, and the figure was written.
The saved log file (and the failure-exit behaviour) was missing.

Correction (verified): the script was edited to write the log
explicitly as UTF-8 on success and on failure (including SystemExit
and unexpected exceptions), and to save the log and exit non-zero if
the manual/library cross-check fails. The pre-edit script and outputs
were preserved in results/workflow/evidence/ (02_welch_g3_v1_before_logfix.py,
02_group_summary_v1.csv, 02_welch_test_v1.csv,
02_group_means_figure_v1.png); no pre-existing log file existed to
preserve, because the defect meant none was ever written.

Verification: after rerunning, results/workflow/02_welch_log.txt exists
(2726 bytes, 52 lines), decodes as UTF-8, contains the completed run's
sample counts, group summary, Welch results, cross-check PASS and the
finished-run line. SHA-256 hashes of 02_group_summary.csv,
02_welch_test.csv and 02_group_means_figure.png are identical to the
preserved v1 evidence copies, confirming the numerical results and
figure did not change.

## Step 2 output-ordering correction (2026-11-26)

Defect: in src/02_welch_g3.py, summary.to_csv(SUMMARY_CSV) and its
"summary written" log line executed BEFORE the manual/library
cross-check. A forced cross-check failure therefore still wrote
results/workflow/02_group_summary.csv, so a failed run could leave a
partial output file behind — inconsistent with the intended behaviour
that a failure saves only the failure log.

Discovery: temporary reruns in the review environment tested the
logging and non-zero exit behaviour, confirmed those fixes and found
this ordering issue. This was not access to the researcher's computer.

Impact: potential audit-trail inconsistency only. In all normal runs
the cross-check passed, so the saved outputs were complete and
correct; the numerical results were not affected by the ordering.

Correction (verified): the summary CSV write and its log message were
moved after the successful cross-check, before the Welch test CSV
write. No calculation was changed. The pre-edit script was preserved
as results/workflow/evidence/02_welch_g3_v2_before_orderfix.py.

Verification: in a temporary directory (a patched copy of the script
with a deliberately mismatched library routine), the run exited with
code 1 and produced ONLY 02_welch_log.txt — no summary CSV, test CSV
or figure. The normal project rerun exited 0, wrote the full log, and
the SHA-256 hashes of 02_group_summary.csv, 02_welch_test.csv and
02_group_means_figure.png remain identical to the v1 evidence copies,
confirming the numerical results are unchanged.

## Step 1 logging defect (found 2026-11-26, during Step 3)

Defect: src/01_inspect_prepare.py had the same defect as the Step 2
script: it accumulated log_lines and printed them, but never wrote
results/workflow/01_validation_checks.txt on success (only the failure
path wrote it). The console output listed the file as produced, but it
did not exist on disk.

Discovery: src/03_audit_trail.py failed with FileNotFoundError when
reading the Step 1 validation log for the G3 = 0 count, exposing the
missing file.

Impact: the saved audit trail for Step 1 was incomplete. The inspection
statistics CSV and the prepared dataset were written normally; no
numerical result was affected.

Correction (verified): added explicit UTF-8 log writing on success, on
SystemExit and on unexpected exceptions, mirroring the Step 2 fix. The
pre-edit script was preserved as
results/workflow/evidence/01_inspect_prepare_v1_before_logfix.py.
After rerunning Step 1, 01_validation_checks.txt exists (3863 bytes,
all checks PASSED) and the SHA-256 hashes of 01_inspection_stats.csv
(604BCFA5...) and student_por_prepared.csv (6585C689...) are identical
to their pre-rerun values.

## Autonomous run: G3 integrality check missing (found 2026-11-26)

Defect: in src/04_autonomous_analysis.py, validate() added a check
labelled "G3 integral and within documented 0-20 scale", but the code
tested only range, non-numeric and missing values. Integrality was
never tested, so a fractional grade such as 10.5 passed validation.
In the pre-correction script, a local series
g3 = pd.to_numeric(df["G3"]).astype(int) was used in the validity mask;
estimation itself used the original sample["G3"] values. The
demonstrated defect was therefore the failure to reject fractional
grades, not the use of truncated grades in the estimates.

Discovery: external review of the saved run. The reviewer tested the
original validate() function in isolation, not the full script,
because statsmodels was unavailable in the review environment. With a
synthetic input containing G3 = 10.5, the check labelled as testing
integrality returned PASS.

Impact: none on the delivered numerical results. The real file
contains only integer G3 values (649 rows, observed range 0-19), so no
fractional grade was present and no reported estimate was affected.
The defect was latent. Had the input contained a fractional grade,
validation would have accepted it, and the local integer cast would
have produced a truncated value for the validity mask. The estimates
themselves were computed from the original G3 column.

Correction: the single check was split into V05 (integrality) and V06
(range). V05 computes the number of fractional values and reports up
to 10 offending record numbers and values. A FAIL halts the run
before any conversion. A second guard in Step 3 re-tests integrality
before astype(int) and exits with code 1 rather than rounding or
truncating.

Verification: test T2 ran the script in a temporary directory on a
copy of the raw file with one G3 changed from 10 to 10.5 (data record
24). Evidence: results/autonomous_tests/T2_fractional_G3/. The run
exited 1 and wrote only 04_run.log and 04_validation_checks.txt; the
report contains "[FAIL] V05 ... fractional_values=1 ... examples=
record 24 = 10.5". No derived dataset, Welch output, figure or
manifest was written. The modified input is preserved as
student-por_fractional.csv (93222 bytes).

## Autonomous run: interpretation asserted success before the failure exit (found 2026-11-26)

Defect: 04_interpretation.md contained the fixed sentence "All
quantities agree with the primary computation." and was written after
the consistency CSV but before the final exit. The original final exit
condition already included all_agree and returned exit code 3 on
disagreement. The defect was therefore the ordering: the success
interpretation was written before that failure exit could stop the
run, so a run whose internal check failed could still leave a
success-style interpretation file behind.

Discovery: external review of the saved run, by code inspection.

Impact: none on the delivered run, whose internal consistency check
passed for all 13 quantities. Latent: a failing check could have left
a success-style interpretation on disk even though the process later
exited non-zero.

Correction: a fail-fast gate now sits immediately after the
consistency CSV is written. On disagreement the script writes
04_consistency_failure.txt (disagreeing quantities with both values
and tolerances, plus the lists of files written and deliberately not
written), logs "RUN FAILED", closes the log and exits with code 4.
The figure, interpretation, completion check, manifest and provenance
documents are not written. The agreement sentence in the
interpretation is now derived from the computed check
(consistency_line) instead of being hard-coded.

Verification: test T3 ran the script in a temporary directory through
a wrapper that shifted the check-path mean by +0.5, so the primary
and recomputed values disagreed. Evidence:
results/autonomous_tests/T3_consistency_failure/. Exit code 4. Only
the log, validation report, sample flow, group descriptives, Welch
CSV, consistency CSV, failure file and derived dataset exist; no
figure, interpretation, completion check or manifest. The failure
file records 1 of 13 disagreeing quantities
(mean_G3_parent_tertiary_1: 12.95673076923077 vs 13.45673076923077).

## Autonomous run: defects found during development, before delivery (2026-11-26)

The original failure logs for these four issues were NOT preserved.
The saved 04_run.log was overwritten by each rerun and contains only
the final successful run. What follows is reconstructed from the
console output observed at the time, not read from a saved file.
Because the original evidence is unavailable, no detailed cause is
asserted.

1. NameError in the variance helper. The first run aborted in the
   variance helper with a NameError. It had already written the
   validation report, sample flow and derived dataset; those were
   overwritten by the next run. No result from that attempt was
   published. Correction: the helper was rewritten so that it
   evaluates its input once.

2. Manifest hash for the run log could be stale. The manifest's
   recorded hash for 04_run.log could be stale, so the manifest could
   list a wrong hash. Correction: the log is closed before the completion check and
   manifest are written (choice C25). Verified by re-hashing all 14
   manifest entries externally: 0 mismatches.

3. Five of the eleven model release dates were off by one day. Impact
   was confined to the provenance file 04_available_models.csv. The
   original cause was not preserved. Correction: the epoch values are
   stored and converted in-script. Verified against the provider
   listing.

4. The scipy version was recorded as "unknown" in
   04_environment.txt. Impact was confined to the environment record.
   The original cause was not preserved. Correction: the version is
   now read from the scipy package. Verified: 04_environment.txt now
   records scipy 1.18.1.

## Autonomous run: post-correction rerun and archive status (2026-11-26)

After the two corrections, the valid analysis was rerun in the
project. It exited 0 with 12/12 validation checks passing and 13/13
consistency quantities agreeing. The five numerical outputs
(04_group_descriptives.csv, 04_welch_test.csv,
04_internal_consistency_check.csv, 04_sample_flow.csv,
04_available_models.csv) are byte-identical to their pre-correction
versions, compared against the manifest preserved as
results/autonomous_tests/before_rerun_manifest.csv. 04_interpretation.md
changed only in line wrapping (4281 bytes before and after; all
reported numbers unchanged). The raw file SHA-256 is unchanged
(a7594a11...fb3f).

Test T1 additionally reran the corrected script in a temporary
directory on the valid dataset and reproduced those five files
byte-for-byte (results/autonomous_tests/T1_valid/).

The archive results/copia_run_autonomo_2026-11-26.zip was created
before these corrections and is preserved unchanged by instruction
(SHA-256 e2615139...f54e). It therefore contains the pre-correction
script. Its numerical outputs are identical to the corrected run's
outputs; only the validation report, implementation choices,
interpretation wording and script differ.

## Reporting corrections (2026-11-26)

The following corrections were made to the final report
(results/final/06_project_report.md), its generator
(src/06_build_report.py) and the comparison document
(results/comparison/05_comparison.md). They correct descriptions, not
numerical results.

1. Mechanisms: the dataset includes famsup, a binary family
   educational support indicator. It was not used in the analysis.
   The report no longer says the dataset contains no support
   indicators; it says the planned comparison did not test or
   identify the proposed mechanisms.

2. External review: the review separately recalculated the results
   from the uploaded prepared dataset and later from the original CSV
   in the autonomous archive, and reviewed code and figures. It was
   not blind and shared the data and the SciPy distribution functions.
   For the autonomous integrality defect it tested the original
   validate() function in isolation, because statsmodels was
   unavailable in the review environment. For the workflow logging
   defect it inspected the code and ran temporary reruns in the review
   environment; it did not have direct access to the researcher's
   computer.

3. Fractional G3: the pre-correction script used a local integer-cast
   g3 series in the validity mask; estimation used the original
   sample["G3"]. The demonstrated defect was failure to reject
   fractional grades, not use of truncated grades in the estimates.

4. Consistency failure: the original final exit already included
   all_agree and returned exit code 3 on disagreement. The defect was
   writing the success interpretation before that failure exit.

5. Reproducibility: claims that agreement rules out implementation
   errors were removed. The report now says that no substantive
   discrepancy was found among the quantities compared.

6. Initial Medu statistic: the correction changed an initial
   descriptive statistic. The headline estimates were not changed.

7. Initial report date: the date of the initial report is not
   inferred from the 2026-11-12 Excel verification date.

8. Scripts: the analysis scripts make no LLM API calls, but some
   contain stored prompt text.

9. Excel formulas: the formulas were supplied with ChatGPT assistance
   and entered and executed by the researcher. Exact equality with
   Excel is claimed only for workbook cells whose values were actually
   read and compared; otherwise agreement is reported at displayed
   precision.

10. Reconstructed development errors: detailed causes are not
    asserted where the original evidence is unavailable.

The preserved v1 report and generator are
results/final/archive/06_project_report_v1_2026-11-26.md and
src/archive/06_build_report_v1_2026-11-26.py. No numerical output,
raw data file or ZIP archive was changed.






## Final code review: report total concatenated strings (2026-11-27)

Discovery: ChatGPT-assisted inspection of the uploaded source and an isolated
execution of the report's actual total expression. The `fint()` formatter returns
text, so `fint(208) + fint(441)` produces `208441`, not `649`.

Impact: this affects a sentence generated in section A.3, not the estimation
formula. The separately uploaded report already says 649, demonstrating that
it was not generated by the current uploaded template unchanged. No current
report regeneration or real-data rerun was performed in this review.

Correction: add the numeric counts before formatting their total. The regression
test evaluates the actual expression in the report template and confirms 649.
The pre-correction generator is preserved at
`src/archive/06_build_report_before_review_2026-11-27.py`.

Lesson: perform arithmetic on numeric values and format only the result; a
syntactically valid generator can silently produce a wrong sentence.

## Final code review: workflow education validation truncated codes (2026-11-27)

Discovery: `src/01_inspect_prepare.py` converted unique education values with
`int()` before testing membership in codes 0-4. A synthetic 649-row input with
`Medu = 3.5` was accepted by the original script and produced output files.
This is a separate finding from the previously documented autonomous G3 check.

Impact: invalid fractional education values can pass the workflow validation.
The actual raw dataset has not been inspected in this review, so no claim is
made about whether the original project input triggered the defect.

Correction: compare original values directly with the allowed codes, before
any integer conversion. Tests reject -0.5, 3.5 and 4.5 in either education
column before writing CSV outputs. A valid synthetic dataset produces exactly
the same inspection and prepared-data CSV bytes before and after the change;
its raw input remains unchanged. This is not a real-data reproduction check.
The original script is preserved at
`src/archive/01_inspect_prepare_before_review_2026-11-27.py`.

Lesson: validating a converted value may hide the very error the check is
supposed to detect.

## Final code review: report validation used different tolerances (2026-11-27)

Discovery: comparison of the generator against the actual analysis scripts.
Step 2 uses an absolute tolerance of 1e-9 (`rtol=0`); the report builder instead
used a relative tolerance. Step 4 uses `tol * max(1, abs(primary), abs(check))`;
the report builder instead compared the absolute difference with unscaled tol.
Thus the builder could disagree with the checks it was meant to reproduce.

Correction: the builder now applies Step 2's absolute rule and Step 4's scaled
rule, recomputing the latter difference from the two stored values. The
cross-implementation relative tolerance remains unchanged. Boundary tests
cover both acceptance and rejection, small p-values, larger statistics and
non-finite values. The real saved files have not yet been tested with the
corrected builder; no claim is made about their resulting pass/fail status.

Verification record: `tests/test_submission_fixes.py` passed all eight test
methods in the review environment. The evidence includes original-defect
reproduction and synthetic before/after output comparison. The full real-data
pipeline and report regeneration remain pending.


## Final review follow-up on actual project evidence (2026-11-27)

The raw CSV was recovered without alteration from the uploaded historical
archive and its SHA-256 matched the recorded input. All actual education values
satisfy the documented codes. Current workflow scripts 01–03 were rerun in a
separate copy: the three numerical CSV tables match the original saved tables
exactly after pandas parsing. The 14 autonomous manifest hashes match actual
files; the autonomous source hash matches the preserved correction-test record.
The two workbooks' raw rows and verification cells were inspected and compared.
The corrected report generator passed all 16 required checks and regenerated
the report from saved results. Fifty checks in tests/verify_saved_project.py
passed; evidence is retained under results/final_review/.

The full autonomous script and its T1/T2/T3 cases were not rerun in this review
environment because statsmodels was unavailable. Their preserved records were
inspected. This limitation is distinct from the completed workflow rerun and
raw-data numerical recomputation. No original evidence archive was altered.


## Full autonomous Python reproduction completed locally (2026-11-27)

The researcher ran the existing autonomous script directly with Python in a
separate verification folder on her Windows computer. The uploaded environment
record identifies the same script hash and raw-file hash as the project.
The completion file reports zero validation failures, successful internal
consistency, 13/13 outputs and an unchanged raw input. The numerical CSVs and
figure match the original outputs byte-for-byte; 27 follow-up checks passed.
The new derived-data CSV was not included in the results-only upload: its
recorded hash matches the original, but its new bytes were not inspected.

This resolves the pending full-script execution check via a local user-run
reproduction. It is not a new autonomous-agent session: historical model labels
embedded in the unchanged Python script do not describe a live model call.
Evidence and details: results/final_review/local_python_rerun/verification_summary.md.
