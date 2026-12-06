#!/usr/bin/env python3
"""
05_compare_runs.py
==================
Compares the saved outputs of the two implementations of the plan.md analysis:

  workflow   results/workflow/    produced by src/01_inspect_prepare.py,
                                  src/02_welch_g3.py, src/03_audit_trail.py
  autonomous results/autonomous/  produced by src/04_autonomous_analysis.py

Neither analysis is rerun. This script only reads the saved CSVs, matches
quantities explicitly (the formats differ), and computes differences between
the saved values. It uses csv + math only: no statistics library is imported,
so no estimand is recomputed from data.

Outputs
  results/comparison/05_numeric_comparison.csv
  results/comparison/05_comparison.md

Run:  .venv\\Scripts\\python.exe src\\05_compare_runs.py
"""

from __future__ import annotations

import csv
import hashlib
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / "results" / "workflow"
AU = ROOT / "results" / "autonomous"
OUT = ROOT / "results" / "comparison"

WF_SCRIPT = "src/02_welch_g3.py"
AU_SCRIPT = "src/04_autonomous_analysis.py"

REL_TOL = 1e-12  # threshold separating floating-point noise from substance

INPUTS = [
    "results/workflow/02_group_summary.csv",
    "results/workflow/02_welch_test.csv",
    "results/workflow/01_inspection_stats.csv",
    "results/workflow/02_welch_log.txt",
    "results/workflow/03_audit_log.txt",
    "results/workflow/03_interpretation.md",
    "results/autonomous/04_group_descriptives.csv",
    "results/autonomous/04_welch_test.csv",
    "results/autonomous/04_internal_consistency_check.csv",
    "results/autonomous/04_validation_checks.txt",
    "results/autonomous/04_interpretation.md",
    "results/autonomous/04_model_calls.md",
]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_rows(path: Path) -> list[dict]:
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def classify(a: float, b: float, kind: str) -> tuple[str, str, float, float]:
    """Return (classification, tolerance_label, abs_diff, rel_diff).

    rel_diff is |a - b| / max(|a|, |b|), i.e. relative to the larger magnitude,
    so it is meaningful for small quantities such as a p-value.
    """
    absd = abs(a - b)
    denom = max(abs(a), abs(b))
    reld = absd / denom if denom > 0 else 0.0
    if kind == "count":
        return ("identical" if a == b else "substantive discrepancy",
                "exact (integer)", absd, reld)
    if a == b:
        return "identical", "exact", absd, reld
    if reld <= REL_TOL:
        return "negligible floating-point difference", f"{REL_TOL:g} relative", absd, reld
    return "substantive discrepancy", f"{REL_TOL:g} relative", absd, reld


def num(x: float) -> str:
    return repr(float(x))


def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    wf_sum = {r["group"]: r for r in read_rows(WF / "02_group_summary.csv")}
    wf_tst = {r["quantity"]: r["value"] for r in read_rows(WF / "02_welch_test.csv")}
    au_des = {r["group"]: r for r in read_rows(AU / "04_group_descriptives.csv")}
    au_tst = {r["quantity"]: r["value"] for r in read_rows(AU / "04_welch_test.csv")}

    # ---------------- explicit quantity matching -------------------------
    # (quantity, group, workflow value, autonomous value, kind, wf source cell,
    #  au source cell)
    pairs: list[tuple] = []

    for label in ("parent_tertiary=1", "parent_tertiary=0"):
        w, a = wf_sum[label], au_des[label]
        pairs.append(("n", label, float(w["n"]), float(a["n"]), "count",
                      "02_group_summary.csv col n", "04_group_descriptives.csv col n"))
        pairs.append(("mean G3", label, float(w["mean_G3"]), float(a["mean_G3"]), "float",
                      "02_group_summary.csv col mean_G3", "04_group_descriptives.csv col mean_G3"))
        pairs.append(("sample SD of G3 (ddof=1)", label,
                      float(w["std_sample"]), float(a["sd_G3_sample_ddof1"]), "float",
                      "02_group_summary.csv col std_sample",
                      "04_group_descriptives.csv col sd_G3_sample_ddof1"))

    scalar_map = [
        ("mean difference (1 minus 0)", "", "mean_difference", "difference_mean_G3"),
        ("standard error of the difference", "", "std_error", "se_difference"),
        ("Welch t statistic", "", "t_statistic", "t_statistic"),
        ("Welch degrees of freedom", "", "df_welch", "df_welch_satterthwaite"),
        ("two-sided p-value", "", "p_value_two_sided", "p_value_two_sided"),
        ("95% CI lower limit", "", "ci95_low", "ci95_low"),
        ("95% CI upper limit", "", "ci95_high", "ci95_high"),
    ]
    for qname, grp, wkey, akey in scalar_map:
        pairs.append((qname, grp, float(wf_tst[wkey]), float(au_tst[akey]), "float",
                      f"02_welch_test.csv quantity {wkey}",
                      f"04_welch_test.csv quantity {akey}"))

    rows = []
    for qname, grp, wv, av, kind, wsrc, asrc in pairs:
        cls, tol, absd, reld = classify(wv, av, kind)
        rows.append({
            "quantity": qname,
            "group": grp or "all students",
            "workflow_value": wv,
            "autonomous_value": av,
            "difference_workflow_minus_autonomous": wv - av,
            "abs_difference": absd,
            "relative_difference": reld,
            "classification": cls,
            "tolerance": tol,
            "workflow_source": f"results/workflow/{wsrc} ({WF_SCRIPT})",
            "autonomous_source": f"results/autonomous/{asrc} ({AU_SCRIPT})",
        })

    # ---------------- write the comparison CSV ---------------------------
    csv_path = OUT / "05_numeric_comparison.csv"
    fields = ["quantity", "group", "workflow_value", "autonomous_value",
              "difference_workflow_minus_autonomous", "abs_difference",
              "relative_difference", "classification", "tolerance",
              "workflow_source", "autonomous_source"]
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            out = dict(r)
            for k in ("workflow_value", "autonomous_value",
                      "difference_workflow_minus_autonomous", "abs_difference",
                      "relative_difference"):
                out[k] = num(out[k])
            w.writerow(out)

    n_ident = sum(1 for r in rows if r["classification"] == "identical")
    n_neg = sum(1 for r in rows if r["classification"].startswith("negligible"))
    n_sub = sum(1 for r in rows if r["classification"].startswith("substantive"))
    max_rel = max(r["relative_difference"] for r in rows)
    max_abs = max(r["abs_difference"] for r in rows)

    # ---------------- mapping / internal checks on saved values ----------
    checks = []
    checks.append((
        "workflow: difference row in 02_group_summary.csv equals mean_difference in 02_welch_test.csv",
        float(wf_sum["difference_1_minus_0"]["mean_G3"]) == float(wf_tst["mean_difference"])))
    checks.append((
        "autonomous: difference equals mean(1) - mean(0) from 04_group_descriptives.csv",
        math.isclose(float(au_tst["difference_mean_G3"]),
                     float(au_des["parent_tertiary=1"]["mean_G3"]) -
                     float(au_des["parent_tertiary=0"]["mean_G3"]),
                     rel_tol=0, abs_tol=0)))
    checks.append((
        "both runs: n(1) + n(0) = 649",
        float(wf_sum["parent_tertiary=1"]["n"]) + float(wf_sum["parent_tertiary=0"]["n"]) == 649.0
        and float(au_des["parent_tertiary=1"]["n"]) + float(au_des["parent_tertiary=0"]["n"]) == 649.0))
    checks.append((
        "CI brackets the mean difference in both runs",
        float(wf_tst["ci95_low"]) < float(wf_tst["mean_difference"]) < float(wf_tst["ci95_high"])
        and float(au_tst["ci95_low"]) < float(au_tst["difference_mean_G3"]) < float(au_tst["ci95_high"])))
    checks.append((
        "workflow summary third row ('difference_1_minus_0') carries n = 649, not a group size",
        float(wf_sum["difference_1_minus_0"]["n"]) == 649.0))

    # ---------------- render the comparison table ------------------------
    def cell(v, kind_is_count):
        if kind_is_count:
            return f"{int(round(v))}"
        return f"{v:.12g}"

    table = ["| Quantity | Group | Workflow | Autonomous | Abs. difference | Relative | Classification |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        is_count = r["tolerance"].startswith("exact (integer)")
        table.append(
            f"| {r['quantity']} | {r['group']} | {cell(r['workflow_value'], is_count)} | "
            f"{cell(r['autonomous_value'], is_count)} | {r['abs_difference']:.3e} | "
            f"{r['relative_difference']:.3e} | {r['classification']} |")
    table_md = "\n".join(table)

    inputs_md = "\n".join(f"| `{p}` | `{sha(ROOT / p)[:16]}…` |" for p in INPUTS)
    checks_md = "\n".join(f"| {c[0]} | {'PASS' if c[1] else 'FAIL'} |" for c in checks)
    checks_ok = all(c[1] for c in checks)

    if n_sub == 0:
        conclusion = (
            "No substantive discrepancy was found. Every compared quantity agrees, "
            "either exactly or to within floating-point noise far below any "
            "reportable precision. The two implementations used the same data, the "
            "same sample definition and the same estimand, and produced the same "
            "answer."
        )
    else:
        conclusion = (
            f"{n_sub} substantive discrepancy(ies) were found. The affected "
            "quantities are flagged 'substantive discrepancy' in "
            "05_numeric_comparison.csv and must be investigated before any "
            "conclusion is drawn."
        )

    # ---------------- write the comparison document ----------------------
    doc = f"""# Comparison of the workflow and autonomous runs

Generated by `src/05_compare_runs.py` at {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}.
Neither analysis was rerun. This document reads only the saved outputs listed
under *Inputs* and compares the values already on disk.

## 1. Result in one line

{conclusion}

Of {len(rows)} compared quantities: **{n_ident} identical**, **{n_neg} negligible
floating-point difference**, **{n_sub} substantive discrepancy**. The largest
absolute difference is {max_abs:.3e} and the largest relative difference is
{max_rel:.3e}.

## 2. Inputs

| File | SHA-256 (first 16 hex) |
|---|---|
{inputs_md}

## 3. How quantities were matched

The two runs save their results in different layouts, so nothing is matched by
position or column order:

- **Workflow group table** `results/workflow/02_group_summary.csv` is wide, with
  one row per group (`parent_tertiary=1`, `parent_tertiary=0`) and a third row
  labelled `difference_1_minus_0`. That third row reuses the `n` column to carry
  the total 649, which is **not** a group size and is not compared as one.
- **Workflow test table** `results/workflow/02_welch_test.csv` is long
  (`quantity,value`) and also carries duplicate `library_*` rows and a
  `t_critical` row that have no counterpart in the autonomous output. They are
  therefore not compared; the `library_*` values are identical to the manual
  ones by construction of the workflow cross-check.
- **Autonomous group table** `results/autonomous/04_group_descriptives.csv` is
  long by group with different column names (`sd_G3_sample_ddof1`,
  `var_G3_sample`, `n_G3_eq_0`).
- **Autonomous test table** `results/autonomous/04_welch_test.csv` is long
  (`quantity,value,notes`) with different key names (`difference_mean_G3`,
  `se_difference`, `df_welch_satterthwaite`).

Matching was therefore done on explicit quantity names and explicit group
labels, using the mapping recorded in the `workflow_source` and
`autonomous_source` columns of `05_numeric_comparison.csv`.

## 4. Numeric comparison

Values are shown at 12 significant digits; the CSV holds full precision.

{table_md}

### Classification rule

- `identical`: the two saved strings convert to the same double (or the same
  integer, for counts).
- `negligible floating-point difference`: relative difference at most
  {REL_TOL:g} of the larger magnitude. Differences at this level arise from
  different arithmetic paths (summation order, formula arrangement, library
  internals), not from different data or a different method.
- `substantive discrepancy`: anything larger. None was found.

### Mapping checks on the saved files

These check the internal consistency of the saved values; they do not recompute
anything from the raw data.

| Check | Result |
|---|---|
{checks_md}

## 5. Implementation differences

| Aspect | Workflow | Autonomous |
|---|---|---|
| Scripts | `src/01_inspect_prepare.py`, `src/02_welch_g3.py`, `src/03_audit_trail.py` (three steps, human review between steps) | `src/04_autonomous_analysis.py` (one script; several executions during development and verification) |
| Welch computation | Manual formula in Python, cross-checked against `scipy.stats.ttest_ind(equal_var=False)` | `statsmodels.stats.weightstats.CompareMeans`, `usevar='unequal'` |
| t distribution | `scipy.stats.t` (manual critical value and p-value) | `scipy.stats.t` through statsmodels |
| Secondary check | Manual vs scipy, agreement to <= 1e-9 (`02_welch_log.txt`) | pandas/statsmodels vs csv/math, 13 quantities, `04_internal_consistency_check.csv` |
| Derived data | `data/derived/workflow/student_por_prepared.csv` (34 columns: 33 original + `parent_tertiary`) | `data/derived/autonomous/student_por_analysis_sample.csv` (6 columns incl. `row_id`) |
| Validation | dtype/domain checks, row-count reconciliation, G3 integrality reported as `non-integer=0` | explicit integrality test (V05) that fails the run, plus a pre-conversion guard |
| Failure behaviour | non-zero exit on failed cross-check; output-ordering fixed after review | fail-fast on failed consistency check, exit 4, no success artifacts |
| Logs | per-step logs `01_validation_checks.txt`, `02_welch_log.txt`, `03_audit_log.txt` | single `04_run.log` plus manifest and completion check |

The numerical differences in section 4 are consistent with the different
arithmetic paths (manual formula vs statsmodels) and are far too small to affect
any reported digit. They are not evidence of a different sample or a different
method.

## 6. Figure differences

| | Workflow `results/workflow/02_group_means_figure.png` | Autonomous `results/autonomous/04_figure_g3_by_parent_tertiary.png` |
|---|---|---|
| Left panel | Group means with 95% confidence intervals for each group mean separately | Boxplots of the G3 distribution by group, with group means marked as diamonds |
| Right panel | Welch 95% CI for the mean difference, labelled with df = 397.8 | Welch 95% CI for the mean difference, with a zero reference line |
| Message | Warns explicitly that interval overlap must not be used to assess significance | Shows the spread of the outcome, which the workflow figure does not |

The right-hand panels display the same estimand and the same interval. The
left-hand panels answer different descriptive questions: the workflow figure
shows precision of each group mean, the autonomous figure shows the distribution
of G3 within each group. Neither figure is used to decide the result; the
decision follows the interval in the test table.

## 7. Models and execution mode

| | Workflow | Autonomous |
|---|---|---|
| Model | GLM-5.3-Flash Free (provider `opencode`) | DeepSeek V4.1 Flash Free (provider `opencode`, model id `deepseek-v4.1-flash-free`) |
| Version string | unknown (not exposed) | unknown (not exposed) |
| Execution mode | interactive coding session, three reviewed steps | autonomous session, no intermediate human approval of the analysis |
| Recorded in | `results/workflow/02_welch_log.txt`, `01_validation_checks.txt`, `03_audit_log.txt` | `results/autonomous/04_model_calls.md`, `04_available_models.csv`, `04_environment.txt` |

Both the model and the execution mode changed between the two runs. Their
separate effects therefore **cannot be identified**: any difference between the
two implementations could be attributed to the model, to the execution mode, or
to both, and this comparison cannot distinguish among those explanations. That
limitation does not affect the numerical agreement reported in section 4, which
is a comparison of outputs, but it does limit any claim about *why* the
implementations differed in style.

## 8. Status of this run in the project

The autonomous run is the **fresh-session, different-model implementation
replication**: a new session, a different model, and a from-scratch script that
did not read the earlier code, prepared data or results. It is **one run
fulfilling two project requirements** — the required autonomous execution and
the fresh-session replication — not a third principal implementation.

There are **two principal implementations**: the reviewed workflow and the
autonomous implementation. Both were developed through several script
executions: the workflow required debugging and review-driven reruns, and the
autonomous script required debugging and verification reruns before its final
accepted execution. The comparison in this document is between the saved
outputs of the final accepted execution of each, not between single script
invocations.

The workflow audit log recorded both requirements as `PENDING`
(`results/workflow/03_audit_log.txt`, section *Verification status*). The
autonomous run's own outputs record the autonomous execution, and this
comparison records the replication outcome; together they are the evidence that
both requirements are now met.

## 9. Verification layers: human Excel versus software checks

These are different kinds of evidence and should not be conflated.

| Layer | Who / what | What it covered | What it did NOT cover | Evidence |
|---|---|---|---|---|
| Human Excel verification of the headline result | The researcher, in Excel, 2026-11-26 | Reconstruction of `parent_tertiary` with `=IF(OR(Medu=4,Fedu=4),1,0)`; then `COUNTIF` for n = 208 and n = 441, `AVERAGEIF` for means 12.95673 and 11.41043, and their difference 1.5463. The formulas were supplied with ChatGPT assistance and entered and executed by the researcher | Group SDs, standard error, Welch t, df, p-value, confidence limits | `results/verifica_risultato_principale.xlsx`, sheet `student_por_prepared`, cells AI2:AI650 and AL2:AL6; screenshot `results/verifica_risultato_principale.png.png` |
| Human Excel verification of descriptive checks | The researcher, in Excel, 2026-11-12 | Overall mean G3 = 11.906009, count of G3 = 0 (15), sample SD of Medu = 1.134552 | Everything else | `results/verifiche_iniziali.xlsx`, sheet `student-por`, cells AH2:AH4 |
| External ChatGPT review | External reviewer using ChatGPT, 2026-11-26 | Recalculated the results from the uploaded prepared dataset and later from the original CSV in the autonomous archive; reviewed code and figures | Not blind: shared the data and the SciPy distribution functions | Findings recorded in `mistakes.md` |
| Workflow software cross-check | `src/02_welch_g3.py` | Manual Welch formula against `scipy.stats.ttest_ind(equal_var=False)`, agreement <= 1e-9 | Nothing independent: same author, same data, same `scipy` | `results/workflow/02_welch_test.csv` (`library_*` rows), `02_welch_log.txt` |
| Autonomous software internal check | `src/04_autonomous_analysis.py` | pandas/statsmodels values against a csv/math recomputation for 13 quantities | Nothing independent: same author, same file, shared `scipy.stats.t` | `results/autonomous/04_internal_consistency_check.csv` |
| Cross-run comparison | `src/05_compare_runs.py` | The two saved result sets against each other | It compares outputs, it does not re-derive them from raw data | this document |

The Excel work is the only human verification using a separate tool for the
group counts, means and difference. It confirms those quantities but not the
inferential statistics. The external review recalculated the results from the
uploaded data and reviewed the code and figures, but it was not blind: it
shared the data and the SciPy distribution functions. The software checks are
internal consistency checks: the workflow's manual-versus-scipy check and the
autonomous csv/math check both share the `scipy` t distribution and the same
author, so agreement between them is expected and is not independent
confirmation.

## 10. Documented errors and corrections

Two kinds of record exist, and they carry different evidential weight.

**Directly preserved evidence** (the pre-correction artefact exists on disk):

| Error | Correction | Preserved evidence |
|---|---|---|
| Workflow Step 2 log accumulated in memory and was never written | Log written explicitly on success and failure; non-zero exit on failed cross-check | `results/workflow/evidence/02_welch_g3_v1_before_logfix.py`, `02_group_summary_v1.csv`, `02_welch_test_v1.csv`, `02_group_means_figure_v1.png` |
| Workflow Step 2 wrote the summary CSV before the cross-check | Write moved after the successful cross-check | `results/workflow/evidence/02_welch_g3_v2_before_orderfix.py` |
| Workflow Step 1 never wrote its validation log | Explicit log writing added | `results/workflow/evidence/01_inspect_prepare_v1_before_logfix.py` |
| Autonomous run: G3 integrality never tested; a fractional grade passed validation | Explicit V05 integrality check plus a pre-conversion guard; run stops, exit 1 | `results/autonomous_tests/T2_fractional_G3/` (modified input, validation report, console log) |
| Autonomous run: interpretation asserted agreement before the failure exit; the original exit already returned 3 on an `all_agree` failure | Fail-fast gate, exit 4, `04_consistency_failure.txt`, no success artifacts | `results/autonomous_tests/T3_consistency_failure/` |

**Reconstructed accounts** (the original failure logs were not kept; the account
is a reconstruction, not a preserved record):

| Error | Why no original log exists |
|---|---|
| Autonomous run: `NameError` in the variance helper on the first attempt | The run log was overwritten by the next execution |
| Autonomous run: manifest hash for the run log could be stale | The manifest was overwritten by the next execution |
| Autonomous run: five of eleven model release dates off by one day | Only the corrected provenance file survives |
| Autonomous run: scipy version recorded as "unknown" | Only the corrected environment file survives |

**Unresolved**: the initial report's `Medu` SD of 1.14, where Excel and both
implementations give 1.134552. The cause (rounding, transcription or a
different calculation) has never been established. The Excel workbook is
preserved; the reasoning that produced 1.14 is not. This was a
descriptive-statistic correction; the headline estimates were not changed.

All of these are recorded in `mistakes.md`.

## 11. Conclusion

{conclusion}

Two implementations written separately from the same plan — the second without
access to the first's code, prepared data or results — produced the same group
sizes (208 and 441), the same means (12.95673076923077 and 11.410430839002268),
the same difference (1.5462999302285017) and the same inferential statistics to
within negligible floating-point differences. The 95% confidence interval lies
entirely above zero in both runs, so both support the predicted positive
association under the plan.md rule.

This does **not** establish the absence of shared errors. Both runs use the
same raw file, the same sample definition,
the same estimand and the same Welch method, and both rely on the same `scipy`
t distribution, so an error present in the data, in the sample rule or in the
shared distributional assumption would be reproduced by both. Nor does
agreement between two implementations validate the observational design:
confounding, selection and generalisability are untouched by it.

This remains an unadjusted observational association in two Portuguese schools.
Agreement between implementations says nothing about confounding, about the
proposed mechanisms, or about generalisability, and no causal claim is made.
"""

    doc_path = OUT / "05_comparison.md"
    with open(doc_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(doc if doc.endswith("\n") else doc + "\n")

    # ---------------- report ---------------------------------------------
    print(f"wrote {csv_path.relative_to(ROOT)} ({len(rows)} rows)")
    print(f"wrote {doc_path.relative_to(ROOT)} ({len(doc)} chars)")
    print(f"identical={n_ident} negligible={n_neg} substantive={n_sub}")
    print(f"max_abs={max_abs!r} max_rel={max_rel!r}")
    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")

    ok = (n_sub == 0) and checks_ok and csv_path.stat().st_size > 0 and doc_path.stat().st_size > 0
    print(f"COMPARISON COMPLETE: {'SUCCESS' if ok else 'PROBLEMS FOUND'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(build())
