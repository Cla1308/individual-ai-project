# Parental education and Portuguese grades

Individual AI Project — Business Analytics

**Research question:** Do students with at least one tertiary-educated parent have higher average final Portuguese grades?

The project uses the Portuguese-language Student Performance dataset. The outcome is the final grade, `G3`. The exposure `parent_tertiary` equals 1 when `Medu == 4` or `Fedu == 4`, and 0 otherwise. The planned analysis compares group means using Welch's two-sample t-test and a two-sided 95% confidence interval. Zero grades are retained. The findings describe an observational association, not a causal effect or a test of family-support mechanisms. Observations come from only two schools; the Welch calculation does not adjust for possible within-school dependence.

## Where to start

| Material | Location | Purpose |
|---|---|---|
| Analysis and verification report | [results/final/06_project_report.md](results/final/06_project_report.md) | Research question, method, findings, limitations, verification and implementation comparison |
| Error analysis | [mistakes.md](mistakes.md) | Errors, discovery methods, impact, corrections and evidence limitations |
| Research plan | [plan.md](plan.md) | Approved definitions, sample, test and interpretation rule |
| Agent instructions | [AGENTS.md](AGENTS.md) | Standing rules for the OpenCode sessions |
| Data documentation | [data/README.md](data/README.md) | Provenance, variable meanings and unresolved ambiguities |
| Code | [src/](src/) | Numbered Python scripts described below |
| Excel checks | `results/verifiche_iniziali.xlsx`; `results/verifica_risultato_principale.xlsx` | Initial checks and reconstruction of headline group counts, means and difference |
| Personal reflection | [reflection.md](reflection.md) / [reflection.pdf](reflection.pdf) | Separate one-page reflection required by the submission announcement |

**Verification completed, 27 November 2026; materials approved, 6 December 2026:** the report was regenerated successfully
from the saved project results. Fifty final-review checks and eight targeted
regression tests passed. The workflow was rerun in a separate copy and its
numerical tables matched the saved tables exactly after CSV parsing. Both Excel
workbooks, the data documentation, figures and recorded autonomous output hashes
were checked. The complete autonomous script was subsequently run successfully by the
researcher with Python on her Windows computer. Its new numerical CSVs and
figure are byte-identical to the original outputs; 27 follow-up checks passed.
See [the local Python reproduction record](results/final_review/local_python_rerun/verification_summary.md)
for provenance and the scope of the uploaded evidence. See [the final verification record](results/final_review/verification_summary.md).

The one-page reflection is included in Markdown and PDF. It was drafted
with ChatGPT assistance from the
documented project experience. The student approved the reflection and all
project materials on 6 December 2026. Final GitHub publication and Blackboard
submission remain outstanding.
This package was reconstructed from the files supplied for review; it is not a
copy of an already verified GitHub repository.

## Repository structure

| Path | Contents |
|---|---|
| `data/raw/` | Original dataset; never edited by the scripts |
| `data/derived/workflow/` | Prepared data from the guided workflow |
| `data/derived/autonomous/` | Data prepared by the autonomous implementation |
| `src/` | Current numbered analysis and reporting scripts |
| `src/archive/` | Historical versions retained as evidence; not the execution entry points |
| `results/workflow/` | Guided analysis tables, figure, validation and audit logs |
| `results/autonomous/` | Autonomous analysis, checks, model records and implementation choices |
| `results/comparison/` | Comparison of the two saved sets of estimates |
| `results/autonomous_tests/` | Previously documented tests of the autonomous script |
| `results/final/` | Report and any report-build diagnostics |
| `results/final_review/` | Supplementary review checks, recomputation, environment record and isolated workflow rerun |
| `tests/` | Targeted regression checks added during the final code review |

The historical `results/copia_run_autonomo_2026-11-26.zip` is an evidence archive containing the pre-correction autonomous script, according to the project error log. It is not the final submission ZIP. Personal paths in the submission copy have been redacted; see [the privacy note](PRIVACY_NOTE.md).

## Scripts and execution order

Run commands from the project root. The project already uses a Python virtual environment. Required third-party packages, as imported by the scripts, are `numpy`, `pandas`, `scipy`, `matplotlib` and `statsmodels`. A portable `requirements.txt` lists these packages plus `openpyxl` for workbook verification. It is not a lockfile: preserve any original `pyproject.toml` and `uv.lock` already present in your project. Original recorded versions, actual review versions and the local Python rerun environment are documented separately in the results.

| Step | Script | Function |
|---|---|---|
| 1 | `src/01_inspect_prepare.py` | Validate input, inspect variables and derive the workflow exposure |
| 2 | `src/02_welch_g3.py` | Calculate group summaries, Welch inference and a figure; cross-check with SciPy |
| 3 | `src/03_audit_trail.py` | Produce the guided workflow interpretation and audit log from saved outputs |
| 4 | `src/04_autonomous_analysis.py` | Execute the separately developed autonomous analysis and its internal checks |
| 5 | `src/05_compare_runs.py` | Compare the two saved sets of estimates without rerunning estimation |
| 6 | `src/06_build_report.py` | Build the report from saved outputs, workbooks and integrity checks |

Windows PowerShell, using the project's existing environment:

```powershell
.\.venv\Scripts\python.exe src/01_inspect_prepare.py
.\.venv\Scripts\python.exe src/02_welch_g3.py
.\.venv\Scripts\python.exe src/03_audit_trail.py
.\.venv\Scripts\python.exe src/04_autonomous_analysis.py
.\.venv\Scripts\python.exe src/05_compare_runs.py
.\.venv\Scripts\python.exe src/06_build_report.py
```

Stop if any command fails. Run reproduction in a copy of the project: the scripts overwrite their output files and logs. Historical development evidence and Excel checks are preserved inputs, not recreated by executing these commands. On macOS/Linux the corresponding interpreter path is `.venv/bin/python`.

To rebuild only the report, all its documented input files must already exist. Its inputs include both Excel workbooks, saved workflow/autonomous/comparison outputs, the raw file for hashing, and the historical autonomous ZIP. Run only Step 6 in that case. It makes no model calls and does not rerun statistical estimation.

Targeted checks for the final corrections:

```powershell
.\.venv\Scripts\python.exe tests/test_submission_fixes.py
```

These tests use synthetic data. The additional `tests/verify_saved_project.py`
checks the supplied raw data, saved numerical evidence, Excel workbooks, hashes
and archived review-rerun tables; it writes review outputs only. It does not
itself rerun the full analysis pipeline or launch Excel.
`tests/verify_local_python_rerun.py` checks the separately uploaded user-run
Python reproduction against the original results. The review-rerun
commands were Steps 1–3 above, executed in a separate copy.

To install dependencies in a new environment, run `python -m venv .venv`, then
on Windows:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## AI assistance and verification

The project records a guided OpenCode workflow using GLM-5.3-Flash Free and an autonomous fresh-session implementation using DeepSeek V4.1 Flash Free. Model versions were not exposed and are recorded as unknown. The Python scripts themselves make no LLM API calls. Later review and the corrections documented on 27 November used ChatGPT assistance.

The autonomous implementation also serves as the fresh-session/different-model replication. Model and execution mode changed together, so their separate effects cannot be inferred. Excel checks reconstruct counts, means and the mean difference; they do not independently verify the p-value or confidence interval. Agreement between scripts does not rule out shared errors. See the report for the evidence and its limits.

## Submission

The announcement requires one GitHub repository containing code, a clear README, error analysis and a separate one-page personal reflection. Retain the analysis and its supporting evidence inside the repository as well. Submit the GitHub repository link and a ZIP of that same repository on Blackboard by **6 December 2026, 11:59 p.m.**, as stated in the announcement.

The project materials and personal reflection have been approved by the student. Before submitting, ensure the repository can be accessed by the assessor and that the submitted ZIP matches its contents. If analysis inputs change, rebuild and review the report again. Do not include the local virtual environment, Python caches or credentials in the submission archive.

## Privacy of the submission copy

Personal identifiers and workbook author metadata have been removed, including
from nested evidence archives. Sources, tool attribution, formulas and numerical
results are retained. See [PRIVACY_NOTE.md](PRIVACY_NOTE.md) for how this affects
historical file hashes and optional Excel import metadata.
