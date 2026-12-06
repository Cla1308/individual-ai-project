# Local Python rerun verified — 27 November 2026

The researcher executed the existing autonomous script directly with Python in
an isolated verification folder on her Windows computer, outside OpenCode.
The run is recorded at 12:43:40 UTC (13:43:40 Europe/Rome). Its environment
records Python 3.13.2 and statsmodels 0.15.0. The researcher reported the terminal
message `RUN COMPLETE: SUCCESS`; the uploaded completion file supports that
report with zero validation failures and successful internal consistency.

## Verification of the uploaded files

- 27 of 27 follow-up checks passed; 0 failed.
- The script hash recorded by the new run matches the preserved autonomous script.
- The recorded raw-file hashes before and after match the project's original input.
- Group descriptives, Welch results, internal-consistency CSV, sample-flow CSV,
  model-catalog CSV and figure are byte-identical to the original saved versions.
- The uploaded files support 12 passing validation checks and 13 agreeing internal
  consistency quantities. The completion file reports 13 of 13 promised outputs.
- 13 uploaded files with recorded hashes were re-hashed and matched.

## Scope and provenance

The new derived CSV was not part of the uploaded results-only ZIP. Its recorded
hash matches the original derived CSV, but its new bytes were not inspected.
This is the only manifest-listed, hash-bearing file omitted from the upload.
The manifest's own hash is intentionally not self-recorded.

This closes the outstanding full-script execution check through a user-run
Python reproduction. It is not a new agent session or a third independent
implementation. No AI model was called during this execution. The unchanged
script embeds historical OpenCode/DeepSeek metadata, including the label
'executing model'; that text describes original development provenance and must
not be interpreted as an AI model participating in this Python-only rerun.
The earlier environment limitation on the assistant's machine remains a
historical fact, but the script has now run successfully on the researcher's
machine. Historical T1/T2/T3 fault-injection tests were not repeated here.

Original outputs remain in results/autonomous/. The newly uploaded results
and original results-only ZIP are retained under results/final_review/local_python_rerun/.
The report's headline estimates do not change.
