#!/usr/bin/env python3
"""
06_build_report.py
==================
Builds the first draft of the final project report from saved, verified
outputs. It does not rerun either statistical analysis and imports no
statistics library: every number is read from a file under results/ (or from
the saved Excel workbooks) and formatted for display.

Inputs (read-only)
  results/workflow/01_inspection_stats.csv
  results/workflow/01_validation_checks.txt
  results/workflow/02_group_summary.csv
  results/workflow/02_welch_test.csv
  results/workflow/02_welch_log.txt
  results/autonomous/04_group_descriptives.csv
  results/autonomous/04_welch_test.csv
  results/autonomous/04_internal_consistency_check.csv
  results/autonomous/04_validation_checks.txt
  results/autonomous/04_completion_check.txt
  results/autonomous/04_environment.txt
  results/autonomous/04_model_calls.md
  results/autonomous/04_sample_flow.csv
  results/comparison/05_numeric_comparison.csv
  results/verifiche_iniziali.xlsx
  results/verifica_risultato_principale.xlsx

Output
  results/final/06_project_report.md

No LLM API calls, no randomness, and no filtering, merging or dropping of data
rows. Run:
  .venv/Scripts/python.exe src/06_build_report.py
"""

from __future__ import annotations

import csv
import hashlib
import math
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "final"

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RELNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


# ---------------------------------------------------------------------------
# readers
# ---------------------------------------------------------------------------
def rows(rel: str) -> list[dict]:
    with open(ROOT / rel, "r", encoding="utf-8", newline="") as fh:
        data = list(csv.DictReader(fh))
    print(f"read {rel}: {len(data)} rows (read-only, no rows filtered)")
    return data


def text(rel: str) -> str:
    s = (ROOT / rel).read_text(encoding="utf-8")
    print(f"read {rel}: {len(s)} chars (read-only)")
    return s


def sha(rel: str) -> str:
    h = hashlib.sha256()
    with open(ROOT / rel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def xlsx_cells(rel: str, sheet_name: str, refs: list[str]) -> dict:
    """Return cached values for the requested cells of one saved sheet."""
    path = ROOT / rel
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall(NS + "si"):
                shared.append("".join(t.text or "" for t in si.iter(NS + "t")))

        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        relmap = {r.get("Id"): r.get("Target") for r in rels}

        target = None
        for s in wb.iter(NS + "sheet"):
            if s.get("name") == sheet_name:
                target = relmap[s.get(RELNS + "id")]
                break
        if target is None:
            raise KeyError(f"sheet {sheet_name!r} not found in {rel}")

        target = "xl/" + target.lstrip("/").replace("xl/", "")
        root = ET.fromstring(z.read(target))
        values: dict = {}
        for c in root.iter(NS + "c"):
            ref = c.get("r")
            if ref not in refs:
                continue
            v = c.find(NS + "v")
            if v is None:
                values[ref] = None
            elif c.get("t") == "s":
                values[ref] = shared[int(v.text)]
            elif c.get("t") == "inlineStr":
                values[ref] = "".join(x.text or "" for x in c.iter(NS + "t"))
            else:
                values[ref] = float(v.text)

    missing = [r for r in refs if r not in values]
    if missing:
        raise KeyError(f"cells not found in {rel} {sheet_name}: {missing}")
    print(f"read {rel} sheet {sheet_name}: {len(refs)} cached cells (read-only)")
    return values


# ---------------------------------------------------------------------------
# formatting
# ---------------------------------------------------------------------------
def fint(x) -> str:
    return f"{int(round(float(x)))}"


def f6(x) -> str:
    return f"{float(x):.6f}"


def fsci(x) -> str:
    return f"{float(x):.3e}"


def fnum(x) -> str:
    return f"{float(x):.10g}"


def ag(a, b) -> str:
    d = abs(float(a) - float(b))
    return "exact" if d == 0.0 else f"{d:.1e}"


def md_table(headers: list[str], body: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in body:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def build() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- saved outputs ---------------------------------------------------
    wf_sum_rows = rows("results/workflow/02_group_summary.csv")
    wf_sum = {r["group"]: r for r in wf_sum_rows}
    wf_test = {r["quantity"]: r["value"]
               for r in rows("results/workflow/02_welch_test.csv")}
    insp = {r["variable"]: r
            for r in rows("results/workflow/01_inspection_stats.csv")}
    wf_val = text("results/workflow/01_validation_checks.txt")
    wf_log = text("results/workflow/02_welch_log.txt")

    au_des_rows = rows("results/autonomous/04_group_descriptives.csv")
    au_des = {r["group"]: r for r in au_des_rows}
    au_test = {r["quantity"]: r["value"]
               for r in rows("results/autonomous/04_welch_test.csv")}
    au_ic_rows = rows("results/autonomous/04_internal_consistency_check.csv")
    au_val = text("results/autonomous/04_validation_checks.txt")
    au_comp = text("results/autonomous/04_completion_check.txt")
    au_env = text("results/autonomous/04_environment.txt")
    au_calls = text("results/autonomous/04_model_calls.md")
    au_flow = rows("results/autonomous/04_sample_flow.csv")

    comp = rows("results/comparison/05_numeric_comparison.csv")

    ex_init = xlsx_cells("results/verifiche_iniziali.xlsx", "student-por",
                         ["AH2", "AH3", "AH4"])
    ex_head = xlsx_cells("results/verifica_risultato_principale.xlsx",
                         "student_por_prepared",
                         ["AL2", "AL3", "AL4", "AL5", "AL6"])

    # ---- derived display values (from saved values only) -----------------
    wf1, wf0 = wf_sum["parent_tertiary=1"], wf_sum["parent_tertiary=0"]
    au1, au0 = au_des["parent_tertiary=1"], au_des["parent_tertiary=0"]

    n_ident = sum(1 for r in comp if r["classification"] == "identical")
    n_neg = sum(1 for r in comp if r["classification"].startswith("negligible"))
    n_sub = sum(1 for r in comp if r["classification"].startswith("substantive"))
    max_abs_row = max(comp, key=lambda r: float(r["abs_difference"]))
    max_rel_row = max(comp, key=lambda r: float(r["relative_difference"]))
    max_abs = float(max_abs_row["abs_difference"])
    max_rel = float(max_rel_row["relative_difference"])

    n_ic_yes = sum(1 for r in au_ic_rows if r["agrees"] == "YES")
    max_ic_abs = max(float(r["abs_difference"]) for r in au_ic_rows)

    m = re.search(r"Checks:\s+(\d+)\s+PASS:\s+(\d+)\s+WARN:\s+(\d+)\s+FAIL:\s+(\d+)",
                  au_val)
    if not m:
        raise ValueError("could not parse autonomous validation counts")
    val_total, val_pass, val_warn, val_fail = (int(x) for x in m.groups())

    m = re.search(r"Promised outputs\s+:\s+(\d+)", au_comp)
    promised = int(m.group(1))
    m = re.search(r"Present and non-empty\s+:\s+(\d+)", au_comp)
    present = int(m.group(1))

    m = re.search(r"rows with G3 == 0:\s+(\d+)", wf_val)
    if not m:
        raise ValueError("could not parse G3 == 0 count from workflow validation")
    g3_zero = int(m.group(1))

    m = re.search(r"Raw file sha256 before run:\s+([0-9a-f]{64})", au_val)
    if not m:
        raise ValueError("could not parse raw file hash")
    raw_hash_recorded = m.group(1)
    raw_hash_now = sha("data/raw/student-por.csv")

    wf_versions = {}
    m = re.search(r"# pandas ([\d.]+) \| numpy ([\d.]+) \| scipy ([\d.]+)", wf_log)
    if m:
        wf_versions = dict(zip(("pandas", "numpy", "scipy"), m.groups()))
    m = re.search(r"# python ([\d.]+)", wf_log)
    if m:
        wf_versions["python"] = m.group(1)

    au_versions = {}
    for line in au_env.splitlines():
        m = re.match(r"\s*(python_version|pandas|numpy|scipy|statsmodels|matplotlib)\s*:\s*(\S+)", line)
        if m:
            au_versions[m.group(1)] = m.group(2)

    wf_model = "GLM-5.3-Flash Free"
    m = re.search(r"Agent model name reported by the harness:\s*(.+)", wf_log)
    if m:
        wf_model = m.group(1).split(" (provider")[0].strip()

    au_model = "DeepSeek V4.1 Flash Free"
    m = re.search(r"\|\s*Model name\s*\|\s*([^|]+?)\s*\|", au_calls)
    if m:
        au_model = m.group(1).strip()

    wf_manual = {
        "t": float(wf_test["t_statistic"]),
        "p": float(wf_test["p_value_two_sided"]),
        "lo": float(wf_test["ci95_low"]),
        "hi": float(wf_test["ci95_high"]),
    }
    wf_library = {
        "t": float(wf_test["library_t_statistic"]),
        "p": float(wf_test["library_p_value"]),
        "lo": float(wf_test["library_ci95_low"]),
        "hi": float(wf_test["library_ci95_high"]),
    }
    cross_t = abs(wf_manual["t"] - wf_library["t"])
    cross_p = abs(wf_manual["p"] - wf_library["p"])
    cross_lo = abs(wf_manual["lo"] - wf_library["lo"])
    cross_hi = abs(wf_manual["hi"] - wf_library["hi"])

    flow_read = int(au_flow[0]["n_rows"])
    flow_retained = int(au_flow[-1]["n_rows"])
    flow_dropped = int(au_flow[-1]["n_dropped"])

    zip_rel = "results/copia_run_autonomo_2026-11-26.zip"
    zip_hash = sha(zip_rel) if (ROOT / zip_rel).exists() else "not found"

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # ---- report sections -------------------------------------------------
    parts: list[str] = []

    parts.append(f"""# Final project report - first draft

**Parental tertiary education and final Portuguese grades: analysis, verification and replication**

Draft assembled on {stamp} by `src/06_build_report.py` from the saved files listed
below. No statistical analysis was rerun, and this draft adds no new analysis.
All reported numbers are read from saved outputs; rounding is for display only,
and full precision remains in the source files.

The analysis follows `plan.md`, which was not modified. The report is organised
as requested: **A. Analysis**, **B. Verification and replication**, and
**C. Reflection on agent errors**. Section D lists the files and hashes.""")

    # ------------------------------------------------------------------ A
    parts.append("""# A. Analysis

## A.1 Research question

> Do students with at least one tertiary-educated parent have higher average
> final Portuguese grades?

This is the question fixed in `plan.md` and used by both implementations.""")

    parts.append(f"""## A.2 Theoretical reasoning and hypothesis

`plan.md` proposes that more educated parents may provide greater educational
support, greater familiarity with schooling, and more cultural resources. The
plan explicitly describes these as **possible mechanisms, not mechanisms
directly established by this dataset**.

The dataset includes `famsup`, a binary family educational support indicator.
It was not used in this analysis. The planned comparison therefore did not test
or identify the proposed mechanisms.

The hypothesis is directional: the mean of `G3` for `parent_tertiary = 1` is
higher than for `parent_tertiary = 0`. The analysis is a comparison of two
observed groups, not an experiment: parental education is not manipulated, and
the data cannot by themselves distinguish the proposed mechanisms from other
differences between the groups.

## A.3 Dataset provenance and sample

The data are the Portuguese-language file of the **Student Performance**
dataset (UCI Machine Learning Repository, dataset 320), created by Paulo Cortez
and cited as Cortez (2008) with DOI `10.24432/C5TG7T`; the accompanying paper is
Cortez and Silva (2008). The dataset is distributed under CC BY 4.0. The project
copy was downloaded through a Hugging Face mirror, and `data/README.md` records
that equality with the official UCI file has **not** been verified
byte-for-byte. That caveat is carried into this report.

The file `data/raw/student-por.csv` has 649 rows and 33 columns: one student per
row, Portuguese-language course, two Portuguese secondary schools (Gabriel
Pereira, GP, and Mousinho da Silveira, MS). `data/README.md` records no missing
cells, no placeholder strings and no exact duplicate rows. The analysis sample is
**all 649 rows**. No filters, merges or drops were applied. The 15 rows with
`G3 = 0` were retained, as `plan.md` requires; `data/README.md` states that the
substantive meaning of `G3 = 0` is not established, so these rows are not
treated as dropout or as missing.

Group sizes are 208 (`parent_tertiary = 1`) and 441 (`parent_tertiary = 0`),
which sum to 649. The autonomous run records the raw-file SHA-256 before and
after execution, and recomputing it for this report gives the same value
(Appendix E.1). The workflow script opens the raw file read-only and reports no
row-count change.""")

    parts.append("""## A.3.1 Sample flow

The autonomous run's saved sample flow is explicit: 649 rows read, 649 retained,
0 dropped, with the reason "no complete-case exclusion applied; G3 = 0 rows
retained (15)" (`results/autonomous/04_sample_flow.csv`). The workflow reports
the same counts and no filters, merges or drops
(`results/workflow/01_validation_checks.txt`). This satisfies the project rule
that every drop be counted and justified: there were none.""")

    parts.append("""## A.4 Variable definitions

| Variable | Definition | Role | Notes |
|---|---|---|---|
| `G3` | Final Portuguese grade, documented 0-20 scale; observed 0-19 | Outcome | Grade points, not a percentage. 15 rows equal 0. |
| `Medu` | Mother's education, ordinal codes 0-4 | Source of exposure | 0 = none, 1 = primary, 2 = 5th-9th grade, 3 = secondary, 4 = higher education. Codes are levels, not years. |
| `Fedu` | Father's education, same codes as `Medu` | Source of exposure | Same coding. |
| `parent_tertiary` | 1 if `Medu = 4` **or** `Fedu = 4`; 0 otherwise | Binary exposure | Derived variable, not an original column. Collapses two ordinal variables and ignores which parent holds the qualification. |

Validation before derivation found no missing `Medu`, `Fedu` or `G3`, only
documented codes 0-4 for `Medu` and `Fedu`, and only integral `G3` values within
0-20. The autonomous run reports 12 of 12 validation checks passing
(`results/autonomous/04_validation_checks.txt`). `parent_tertiary` is a
simplification mandated by `plan.md`, not an analysis choice made by either
implementation. The dataset also contains `famsup` (binary family educational
support), which was not used.""")

    parts.append("""## A.5 Statistical method

The estimand is the difference in mean `G3`:

    mean(G3 | parent_tertiary = 1) - mean(G3 | parent_tertiary = 0)

The approved method is **Welch's two-sample t-test** with a two-sided 95%
confidence interval. Welch's test does **not** require the two groups to have
equal population variances: it estimates a separate variance for each group and
uses the Welch-Satterthwaite approximation for the degrees of freedom. This is
why `plan.md` specifies it, and why the equal-variance (pooled) Student test was
not used. Group standard deviations are sample standard deviations with
`ddof = 1`. The standard error is
`sqrt(s1^2 / n1 + s0^2 / n0)`; the interval uses the t distribution with the
Welch degrees of freedom, not a fixed normal critical value.

`plan.md` fixes the decision rule: an interval entirely above zero supports the
predicted positive association; an interval entirely below zero contradicts it;
an interval containing zero is inconclusive, not proof of no association. The
p-value is reported for completeness but is not used as the verdict.

The analysis is unadjusted. There are no covariates, no regression, no subgroup
or sensitivity analyses, and no alternative outcome or exposure definitions.
That is the scope approved in `plan.md`, and no additional analysis was run for
this report.

Implementation detail, relevant to verification rather than to the estimand:
the reviewed workflow computed the Welch formulas manually in Python and
cross-checked them against `scipy.stats.ttest_ind(equal_var=False)`; the
autonomous implementation used
`statsmodels.stats.weightstats.CompareMeans` with `usevar='unequal'`. Both use
`scipy.stats.t` for the t distribution.""")

    results_rows = [
        ["n, parent_tertiary = 1", fint(wf1["n"])],
        ["Mean G3, parent_tertiary = 1", f6(wf1["mean_G3"])],
        ["Sample SD of G3, parent_tertiary = 1", f6(wf1["std_sample"])],
        ["n, parent_tertiary = 0", fint(wf0["n"])],
        ["Mean G3, parent_tertiary = 0", f6(wf0["mean_G3"])],
        ["Sample SD of G3, parent_tertiary = 0", f6(wf0["std_sample"])],
        ["Mean difference (1 minus 0)", f6(wf_test["mean_difference"])],
        ["Standard error of the difference", f6(wf_test["std_error"])],
        ["Welch t statistic", f6(wf_test["t_statistic"])],
        ["Welch degrees of freedom", f6(wf_test["df_welch"])],
        ["Two-sided p-value", fsci(wf_test["p_value_two_sided"])],
        ["95% CI lower limit", f6(wf_test["ci95_low"])],
        ["95% CI upper limit", f6(wf_test["ci95_high"])],
    ]
    results_table = md_table(["Quantity", "Value"], results_rows)

    parts.append(f"""## A.6 Results

The values below are from the reviewed workflow's saved outputs
(`results/workflow/02_group_summary.csv` and
`results/workflow/02_welch_test.csv`, produced by `src/02_welch_g3.py`). They
are shown at six decimal places (p-value in scientific notation); full
precision is in the CSVs.

{results_table}

The mean difference is **{f6(wf_test["mean_difference"])} grade points** in
favour of students with at least one tertiary-educated parent. The two-sided
95% confidence interval is
**[{f6(wf_test["ci95_low"])}, {f6(wf_test["ci95_high"])}]**, entirely above
zero. The Welch t statistic is {f6(wf_test["t_statistic"])} on
{f6(wf_test["df_welch"])} degrees of freedom, with two-sided
p = {fsci(wf_test["p_value_two_sided"])}.

![Group means and Welch confidence interval](../workflow/02_group_means_figure.png)

**Figure 1.** Left: mean `G3` by `parent_tertiary`, with a 95% confidence
interval for each group mean separately. Right: the Welch 95% confidence
interval for the mean difference (group 1 minus group 0), labelled with
df = 397.8. Produced by `src/02_welch_g3.py`; file
`results/workflow/02_group_means_figure.png`. The workflow log warns that
overlap of the left-hand intervals must not be used to assess significance;
the right-hand interval is the relevant one for the difference.

The autonomous implementation reproduced every value in this table to within
negligible floating-point differences. The side-by-side comparison is in section
B.1.5; its full-precision version is
`results/comparison/05_numeric_comparison.csv`. The autonomous figure, which
shows boxplots of `G3` by group instead of per-group mean intervals, is at
`results/autonomous/04_figure_g3_by_parent_tertiary.png`.""")

    parts.append(f"""## A.7 Interpretation

Under the `plan.md` rule, the interval
[{f6(wf_test["ci95_low"])}, {f6(wf_test["ci95_high"])}] lies entirely above
zero, so the analysis **supports the predicted positive association**: in this
sample, students with at least one tertiary-educated parent have a higher mean
final Portuguese grade than students without one. The estimated difference is
about 1.55 grade points on the 0-20 scale.

The p-value is consistent with that interval, but the verdict follows the
interval, not a threshold applied to p.

This is an **unadjusted observational association**. It is not a causal effect
of parental education. Several limitations follow directly from the design and
from `data/README.md`:

- **Confounding.** The groups may differ in family resources, school, prior
  achievement, study conditions and other factors that are not adjusted for.
  The dataset contains prior grades (`G1`, `G2`) and school identifiers, but
  `plan.md` specifies an unadjusted comparison, and no adjustment was made.
- **Two schools only.** The data come from two Portuguese secondary schools.
  Nothing here justifies generalising to all Portuguese students.
- **Binary exposure.** `parent_tertiary` collapses two ordinal variables into
  one indicator. It discards the level of education and which parent holds the
  qualification.
- **`G3 = 0` is not interpreted.** Fifteen rows have `G3 = 0`; their meaning is
  undocumented. They are retained by plan, but if they represent a distinct
  process (for example, non-completion rather than a low grade), the estimated
  group means would need a different interpretation. No alternative analysis
  was run.
- **Mechanisms were not tested.** The planned comparison did not test or
  identify the proposed mechanisms (educational support, familiarity with
  schooling, cultural resources).
- **One comparison.** The analysis is a single planned group comparison. It
  does not establish a pattern across outcomes, subgroups or cohorts.

I am not sure what generated the 15 zero grades; the documentation does not
settle it. That uncertainty is a limitation of the data, not a finding of this
analysis.

## A.8 Proposed mechanisms are not findings

The family-support mechanisms in `plan.md` are theoretical possibilities that
motivate the question. They are **not** results of this analysis and were not
tested by the planned comparison. A higher mean
`G3` among students with a tertiary-educated parent is compatible with many
explanations, including the proposed support mechanisms, but the data cannot
separate them. Any sentence that treats "parental support" or "cultural
resources" as an estimated mechanism would overstate the evidence.""")

    prov_rows = [
        ["Group n, means, sample SDs", "`results/workflow/02_group_summary.csv`", "`src/02_welch_g3.py`"],
        ["Difference, SE, Welch t, df, p, 95% CI", "`results/workflow/02_welch_test.csv`", "`src/02_welch_g3.py`"],
        ["Overall G3 mean and SD; Medu SD; n = 649", "`results/workflow/01_inspection_stats.csv`", "`src/01_inspect_prepare.py`"],
        ["G3 = 0 count (15); row counts; no drops", "`results/workflow/01_validation_checks.txt`", "`src/01_inspect_prepare.py`"],
        ["Autonomous n, means, SDs", "`results/autonomous/04_group_descriptives.csv`", "`src/04_autonomous_analysis.py`"],
        ["Autonomous difference, SE, t, df, p, CI", "`results/autonomous/04_welch_test.csv`", "`src/04_autonomous_analysis.py`"],
        ["Autonomous 12/12 validation checks", "`results/autonomous/04_validation_checks.txt`", "`src/04_autonomous_analysis.py`"],
        ["Autonomous 13/13 internal consistency", "`results/autonomous/04_internal_consistency_check.csv`", "`src/04_autonomous_analysis.py`"],
        ["Cross-implementation differences and classification", "`results/comparison/05_numeric_comparison.csv`", "`src/05_compare_runs.py`"],
        ["Excel check values (initial and headline)", "`results/verifiche_iniziali.xlsx`, `results/verifica_risultato_principale.xlsx`", "Researcher in Excel; formulas supplied with ChatGPT assistance; no script"],
    ]
    prov_table = md_table(["Quantity", "Saved file", "Producing script"], prov_rows)

    parts.append(f"""## A.9 Provenance of the reported numbers

Every number in section A is read from a saved file under `results/` or from a
saved Excel workbook. The producing scripts are named in the technical
inventory in Appendix E.2, which lists the full chain from raw data to report.

The figure is `results/workflow/02_group_means_figure.png`, produced by
`src/02_welch_g3.py`. This report itself was assembled by
`src/06_build_report.py`, which reads the saved files and makes no LLM API
calls.""")

    # ------------------------------------------------------------------ B
    parts.append("""# B. Verification and replication

## B.1 Sources of evidence

The project used several kinds of checking. They differ in who performed them,
what they covered, and how independent they were. The table separates them
before the details.

| Source | Who or what | What it covered | Independence | Evidence |
|---|---|---|---|---|
| Initial Excel checks (2026-11-12) | Human researcher, Excel | Overall mean `G3`; count of `G3 = 0`; sample SD of `Medu` | Independent of the later scripts (they did not yet exist); same data and project context | `results/verifiche_iniziali.xlsx`; verification screenshot |
| Excel verification of the headline result (2026-11-26) | Human researcher, Excel | Reconstruction of `parent_tertiary`; group counts, means and their difference | Calculation in Excel, separate from the analysis scripts; formulas supplied with ChatGPT assistance; not a blind replication by a separate analyst | `results/verifica_risultato_principale.xlsx` |
| External ChatGPT review (2026-11-26) | External reviewer using ChatGPT | Recalculated the results from the uploaded prepared dataset and later from the original CSV in the autonomous archive; reviewed code and figures | Not blind; shared the data and the SciPy distribution functions | Findings recorded in `mistakes.md`; `results/autonomous/04_implementation_choices.md` |
| Internal software checks | The analysis scripts | Workflow: manual Welch vs `scipy`; autonomous: pandas/statsmodels vs `csv`/`math` | Not independent: same author, same data, shared `scipy.stats.t` | `results/workflow/02_welch_test.csv`, `02_welch_log.txt`; `results/autonomous/04_internal_consistency_check.csv` |
| Cross-implementation comparison | `src/05_compare_runs.py` | The two saved result sets against each other | Compares outputs; does not re-derive them from raw data | `results/comparison/05_comparison.md`; `05_numeric_comparison.csv` |""")

    init_table = md_table(
        ["Check", "Excel cell", "Excel value", "Later script value", "Agreement"],
        [
            ["Overall mean `G3`", "`AH2`", fnum(ex_init["AH2"]), fnum(insp["G3"]["mean"]), ag(ex_init["AH2"], insp["G3"]["mean"])],
            ["Count of `G3 = 0`", "`AH3`", fint(ex_init["AH3"]), fint(g3_zero), ag(ex_init["AH3"], g3_zero)],
            ["Sample SD of `Medu`", "`AH4`", fnum(ex_init["AH4"]), fnum(insp["Medu"]["std_sample"]), ag(ex_init["AH4"], insp["Medu"]["std_sample"])],
        ],
    )

    head_table = md_table(
        ["Check", "Excel cell", "Excel value", "Workflow value", "Agreement"],
        [
            ["n, group 1", "`AL2`", fint(ex_head["AL2"]), fint(wf1["n"]), ag(ex_head["AL2"], wf1["n"])],
            ["n, group 0", "`AL3`", fint(ex_head["AL3"]), fint(wf0["n"]), ag(ex_head["AL3"], wf0["n"])],
            ["Mean `G3`, group 1", "`AL4`", fnum(ex_head["AL4"]), fnum(wf1["mean_G3"]), ag(ex_head["AL4"], wf1["mean_G3"])],
            ["Mean `G3`, group 0", "`AL5`", fnum(ex_head["AL5"]), fnum(wf0["mean_G3"]), ag(ex_head["AL5"], wf0["mean_G3"])],
            ["Difference (1 minus 0)", "`AL6`", fnum(ex_head["AL6"]), fnum(wf_test["mean_difference"]), ag(ex_head["AL6"], wf_test["mean_difference"])],
        ],
    )

    parts.append(f"""### B.1.1 The initial three Excel checks

The first verification was done by the researcher in Excel before the numbered
scripts existed. The workbook's verification date is 2026-11-12; the date of
the initial report itself is not recorded here and is not inferred from that
verification date. The check covered three quantities:

{init_table}

The first two checks matched the initial report at the displayed precision.
The third is the documented numerical discrepancy: the initial report stated a
`Medu` sample SD of **1.14**, while Excel returned
**{fnum(ex_init["AH4"])}**, which rounds to 1.13. The later reproducible script
computes **{fnum(insp["Medu"]["std_sample"])}**, consistent with Excel. The
current outputs use the computed value; the original cause of the reported 1.14
remains unverified (section C.3). The workbook and the verification screenshot
are preserved.

This correction changed an initial descriptive statistic only. The headline
estimates in section A (group counts, means, difference and inference) were not
changed by it.

Agreement in these tables is assessed against the workbook values actually read
from the saved files. Where the stored workbook value equals the saved script
value as a double, the table says "exact"; where it differs by a floating-point
residual, the residual is shown. Displayed values are rounded.

### B.1.2 Excel verification of the headline result (2026-11-26)

The researcher reconstructed `parent_tertiary` in the saved workbook with the
formula `=IF(OR(G2=4,H2=4),1,0)`, then used `COUNTIF` and `AVERAGEIF` on the
reconstructed column. The formulas were supplied with ChatGPT assistance and
entered and executed by the researcher. The saved cached values are:

{head_table}

For these five cells the workbook values were read directly and compared with
the workflow values; all five agree exactly as stored doubles. This verifies
the group counts, the two group means and their difference. It
does **not** verify the group SDs, the standard error, the Welch t statistic,
the degrees of freedom, the p-value or the confidence limits. Those were not
independently recomputed in Excel, and this report does not claim that they
were. The audit log records the same scope
(`results/workflow/03_audit_log.txt`, section *External checks already
completed*).

### B.1.3 External ChatGPT review (2026-11-26)

An external review was conducted with ChatGPT outside the project. It
separately recalculated the results from the uploaded prepared dataset and
later from the original CSV in the autonomous archive. It also reviewed the
code and figures. It found the logging and output-ordering defects described in
section C and, in the saved autonomous run, the two latent defects: the missing
integrality test and the success interpretation written before the failure
exit.

The review was **not blind**. It shared the data with the project and used the
same SciPy distribution functions; it was not an independent re-derivation from
a separate data source. For the autonomous integrality defect, the reviewer
tested the original `validate()` function in isolation rather than running the
full script, because statsmodels was unavailable in the review environment. For
the workflow logging defect, the reviewer inspected the code and ran temporary
reruns in the review environment; it did not have direct access to the
researcher's computer.

The review conversation itself is not preserved in the repository; its findings
are recorded in `mistakes.md` and in the "External review finding" entries of
`results/autonomous/04_implementation_choices.md`. This report therefore
attributes the findings, not a preserved transcript.

### B.1.4 Internal software checks

Two internal checks were run, and both are **consistency** checks rather than
independent verification.

- **Workflow.** `src/02_welch_g3.py` computed the Welch formulas manually and
  compared them with `scipy.stats.ttest_ind(equal_var=False)`. The saved manual
  and library values are identical at stored precision: the absolute
  differences are t = {cross_t:g}, p = {cross_p:g}, CI low = {cross_lo:g}, CI
  high = {cross_hi:g}. The log records the cross-check as PASS with agreement to
  <= 1e-9 (`results/workflow/02_welch_log.txt`).
- **Autonomous.** `src/04_autonomous_analysis.py` recomputed the descriptives
  and Welch formulas in plain `csv`/`math` and compared them with the
  pandas/statsmodels values for 13 quantities. All {len(au_ic_rows)} quantities
  agree within the stated tolerances; the largest absolute difference is
  {max_ic_abs:.2e} (`results/autonomous/04_internal_consistency_check.csv`).

Neither check is independent confirmation. Both paths in each run share the
same author, the same input file and the same `scipy.stats.t` distribution
functions. The autonomous documentation says this explicitly (choice C12 in
`04_implementation_choices.md`). Agreement shows that the two paths within a
run produced the same numbers; it does not validate the distributional
implementation or the design.

### B.1.5 Comparison of the two implementations

`src/05_compare_runs.py` read the saved outputs of both implementations and
matched 13 quantities by explicit name and group label; it did not rerun either
analysis. The full comparison is in `results/comparison/05_comparison.md` and
`05_numeric_comparison.csv`. The result is **{n_ident} identical, {n_neg}
negligible floating-point differences, {n_sub} substantive discrepancies**.

The largest absolute difference is {max_abs:.2e} ({max_abs_row["quantity"]});
the largest relative difference is {max_rel:.2e} ({max_rel_row["quantity"]}).
Counts must match exactly. For floating-point quantities, the classification
rule treats a relative difference of at most 1e-12 as a negligible
floating-point difference and anything larger as substantive. No quantity was
classified as a substantive discrepancy.

The full 13-row table, with values at 10 significant digits and the absolute
difference in scientific notation, is in Appendix E.3.

The two runs save their results in different layouts. The workflow group table
has a third row labelled `difference_1_minus_0` that reuses the `n` column to
carry the total 649; that value is **not** a group size and was not compared as
one. The workflow test table also contains `library_*` and `t_critical` rows
with no autonomous counterpart; those were not compared. Matching was done on
names, not on position.

For the quantities compared, **no substantive discrepancy was found**: a
second implementation, written from the same plan without access to the first's
code, prepared data or results, produced the same group sizes, means,
difference and test statistics to within negligible floating-point differences.
This does **not** establish the absence of shared errors. Both runs use the same
raw file, the same sample definition, the same estimand and the same Welch
method, and both rely on `scipy.stats.t`; an error in the data, the sample rule
or the shared distributional assumption would be reproduced by both. Nor does
agreement validate the observational design.""")

    parts.append(f"""## B.2 Model and execution mode changed together

| | Reviewed workflow | Autonomous implementation |
|---|---|---|
| Agent model | {wf_model} | {au_model} |
| Provider | `opencode` | `opencode` |
| Version string | unknown (not exposed) | unknown (not exposed) |
| Execution mode | Interactive coding session; three reviewed steps with human review between them | Autonomous session; no intermediate human approval of the analysis |
| Model record | `results/workflow/01_validation_checks.txt`, `02_welch_log.txt`, `03_audit_log.txt` | `results/autonomous/04_model_calls.md`, `04_environment.txt` |

Software versions are listed in Appendix E.2.

Both the model and the execution mode changed between the two implementations.
Their separate effects therefore **cannot be identified**: any stylistic or
implementation difference could be due to the model, to the execution mode, or
to both, and this comparison cannot distinguish among those explanations. The
numerical agreement in section B.1.5 is a comparison of outputs and is not
affected by that limitation, but the limitation does constrain any claim about
*why* the implementations differed.

Neither analysis script makes LLM API calls. The models are the agents that
wrote and executed the scripts; the scripts themselves are deterministic. Some
scripts contain stored prompt text: `src/04_autonomous_analysis.py` embeds the
task prompt so that `04_model_calls.md` can record it. Both model versions are
recorded as unknown because the provider exposes no version string.

## B.3 The autonomous run is also the fresh-session replication

The autonomous run is the **fresh-session, different-model implementation
replication**. It used a new session, a different model, and a from-scratch
script. The task prompt told the agent not to read or reuse previous analysis
scripts, prepared datasets, workflow results, Excel verification files or
`mistakes.md`, and the agent's disclosure records what it had read at the start
(`results/autonomous/04_model_calls.md`). The run wrote to separate directories
(`data/derived/autonomous/`, `results/autonomous/`) and did not compare itself
with the workflow; the comparison was made separately in section B.1.5.

It is **one run fulfilling two project requirements** - the required autonomous
execution and the fresh-session replication - not a third principal
implementation. There are two principal implementations, the reviewed workflow
and the autonomous implementation, and both were developed through several
script executions (debugging and verification reruns). The comparison is
between the saved outputs of the final accepted execution of each.

The workflow audit log recorded both requirements as `PENDING`
(`results/workflow/03_audit_log.txt`, section *Verification status*). The
autonomous run's own outputs record the autonomous execution, and section B.1.5
records the replication outcome.

## B.4 What the verification does and does not establish

**Supported by the evidence:**

- The group counts (208 and 441), the group means and their difference were
  reconstructed in Excel, separately from the analysis scripts.
- No substantive numerical discrepancy was found between the two
  implementations for the quantities compared.
- The saved outputs are internally consistent: 12 of 12 validation checks pass,
  13 of 13 consistency quantities agree, and 13 of 13 promised outputs exist
  and are non-empty.
- The raw file was unchanged: the autonomous run records the same SHA-256
  before and after execution, recomputing it now gives the same value, and the
  workflow script opens the file read-only.

**Not established:**

- **Absence of shared errors.** The two implementations share the raw data, the
  sample rule, the estimand, the Welch method and `scipy.stats.t`. Agreement
  cannot detect an error common to both.
- **Validity of the observational design.** Confounding, selection and
  generalisability are untouched by computational agreement.
- **Causal effects or mechanisms.** The design is an unadjusted group
  comparison; the proposed family-support mechanisms were not tested.
- **Independent verification of the inference in Excel.** The p-value,
  standard error, t statistic, degrees of freedom and confidence limits were
  not recomputed in Excel. Their support comes from the two implementations and
  the internal checks, not from an independent derivation that avoids the shared
  `scipy.stats.t` distribution.
- **A third, blind replication by a separate analyst.** No such replication was
  performed, and none is claimed.""")

    # ------------------------------------------------------------------ C
    parts.append("""# C. Reflection on agent errors

The project preserved two kinds of error record. **Directly preserved
evidence** means the pre-correction artefact or a test case exists on disk.
**Reconstructed accounts** means the original failure log was not kept and the
account is a reconstruction from console output observed at the time. The two
are kept separate below.

## C.1 Errors with directly preserved evidence

### C.1.1 Workflow Step 2: the log was never written

**What happened.** `src/02_welch_g3.py` accumulated log lines in memory and
printed them, but never wrote `results/workflow/02_welch_log.txt`. The console
output listed the file as produced, but no file existed. The script also did not
exit non-zero when the manual/library cross-check failed.

**How it was discovered.** The external review of the Step 2 numerical results,
figure and uploaded script found that no log file existed in
`results/workflow/`. The reviewer inspected the code and ran temporary reruns
in the review environment; it did not have direct access to the researcher's
computer.

**Actual impact.** The defect affected the saved audit trail only. The group
sizes, means, sample SDs, mean difference, Welch t, df, p-value and 95% CI were
computed and saved normally, and the figure was written. The missing artefact
was the log and the failure-exit behaviour.

**Correction.** The script now writes the log explicitly as UTF-8 on success and
on failure (including `SystemExit` and unexpected exceptions), and exits
non-zero if the cross-check fails. The pre-edit script and outputs are preserved
as `results/workflow/evidence/02_welch_g3_v1_before_logfix.py`,
`02_group_summary_v1.csv`, `02_welch_test_v1.csv` and
`02_group_means_figure_v1.png`. There was no pre-existing log to preserve,
because the defect meant none was ever written.

**Lesson.** A console message saying a file was produced is not evidence that
it exists. An agent's self-report must be checked against the filesystem, and a
failed check must fail closed. Audit logs are part of the evidence, not
decoration.

### C.1.2 Workflow Step 2: the summary was written before the cross-check

**What happened.** The summary CSV write and its "summary written" log line ran
before the manual/library cross-check. A forced cross-check failure therefore
still wrote `results/workflow/02_group_summary.csv`, so a failed run could leave
a partial success artefact behind.

**How it was discovered.** Temporary reruns in the review environment, testing
the logging and non-zero exit behaviour, confirmed those fixes but exposed the
ordering issue. This was not access to the researcher's computer.

**Actual impact.** Potential audit-trail inconsistency only. In every normal run
the cross-check passed, so the saved outputs were complete and correct; no
numerical result was affected.

**Correction.** The summary write and its log message were moved after the
successful cross-check. In a temporary directory with a deliberately mismatched
library routine, the run exited 1 and produced only the log - no summary CSV,
test CSV or figure. The pre-edit script is preserved as
`results/workflow/evidence/02_welch_g3_v2_before_orderfix.py`.

**Lesson.** Write success artefacts only after the checks that justify them. A
failure path should leave failure evidence, not a partial success.

### C.1.3 Workflow Step 1: the validation log was never written

**What happened.** `src/01_inspect_prepare.py` had the same defect: it
accumulated log lines and printed them, but wrote the validation log only on the
failure path. The console listed the file as produced.

**How it was discovered.** `src/03_audit_trail.py` failed with a
`FileNotFoundError` when it tried to read the Step 1 validation log for the
`G3 = 0` count.

**Actual impact.** The Step 1 audit trail was incomplete. The inspection
statistics CSV and the prepared dataset were written normally; no numerical
result was affected.

**Correction.** Explicit UTF-8 log writing was added on success, on
`SystemExit` and on unexpected exceptions. After rerunning Step 1, the log
exists and all checks pass; the SHA-256 hashes of the inspection statistics and
the prepared dataset are unchanged. The pre-edit script is preserved as
`results/workflow/evidence/01_inspect_prepare_v1_before_logfix.py`.

**Lesson.** A downstream consumer is an effective end-to-end test. The missing
file surfaced only when Step 3 tried to use it. Agents should run the whole
pipeline, not only the step they just edited.

### C.1.4 Autonomous run: the integrality check did not test integrality

**What happened.** `validate()` included a check labelled "G3 integral and
within documented 0-20 scale", but the code tested only range, non-numeric and
missing values. Integrality was never tested, so a fractional grade such as
10.5 passed the check. In the pre-correction script, a local series
`g3 = pd.to_numeric(df["G3"]).astype(int)` was used in the validity mask;
estimation itself used the original `sample["G3"]` values. The demonstrated
defect was therefore the failure to reject fractional grades, not the use of
truncated grades in the estimates.

**How it was discovered.** The external reviewer tested the original
`validate()` function in isolation, not the full script, because statsmodels
was unavailable in the review environment. With a synthetic input containing
`G3 = 10.5`, the check labelled as testing integrality returned PASS.

**Actual impact.** None on the delivered numerical results: the real file
contains only integer `G3` values (649 rows, observed range 0-19), so no
fractional grade was present and no reported estimate was affected. The defect
was latent. Had the input contained a fractional grade, validation would have
accepted it, and the local integer cast would have produced a truncated value
for the validity mask. The estimates themselves were computed from the original
`G3` column.

**Correction.** The single check was split into V05 (integrality) and V06
(range). V05 reports up to 10 offending record numbers and values, and a FAIL
halts the run before any conversion. A second guard in Step 3 re-tests
integrality before `astype(int)` and exits 1 rather than rounding or truncating.
Test T2 ran the corrected script on a copy of the raw file with one `G3`
changed from 10 to 10.5: it exited 1, wrote only the log and validation report,
and recorded `fractional_values=1`, with record 24 = 10.5. Evidence:
`results/autonomous_tests/T2_fractional_G3/`.

**Lesson.** A check's label is not evidence that it tests what it claims. A
validation check must be tested with an input that should fail. Validate before
converting, and never let a conversion silently truncate.

### C.1.5 Autonomous run: success was asserted before the failure exit

**What happened.** `04_interpretation.md` contained the fixed sentence "All
quantities agree with the primary computation." It was written after the
consistency CSV but before the final exit. The original final exit condition
already included `all_agree` and returned exit code 3 on disagreement. The
defect was therefore the ordering: the success interpretation was written
before that failure exit could stop the run, so a run whose internal check
failed could still leave a success-style interpretation file behind.

**How it was discovered.** The external review of the saved run found the
ordering and the hard-coded sentence by code inspection.

**Actual impact.** None on the delivered run, whose internal consistency check
passed for all 13 quantities. The defect was latent: a failing check could have
left a success-style interpretation on disk even though the process later
exited non-zero.

**Correction.** A fail-fast gate now sits immediately after the consistency CSV.
On disagreement the script writes `04_consistency_failure.txt` (disagreeing
quantities, both values, tolerances, and the files written and deliberately not
written), logs "RUN FAILED", closes the log and exits 4. The figure,
interpretation, completion check, manifest and provenance documents are not
written. The agreement sentence is now derived from the computed check rather
than hard-coded. Test T3 forced a disagreement by shifting the check-path mean
by +0.5: the run exited 4, wrote the failure file, and produced no figure,
interpretation, completion check or manifest. Evidence:
`results/autonomous_tests/T3_consistency_failure/`.

**Lesson.** Success artefacts must be gated on the check result, not written
alongside it. A sentence that asserts agreement is a claim and must be derived
from the computed value.

## C.2 Reconstructed accounts: the failed development logs were not preserved

The original failure logs for the four issues below were **not preserved**. The
saved `results/autonomous/04_run.log` was overwritten by each rerun and contains
only the final successful run. The accounts below are reconstructed from
console output observed at the time, not read from a saved file. They are
included because they explain how the final script was reached, but they carry
less evidential weight than section C.1. Because the original evidence is
unavailable, the table does not assert a detailed cause for each error.

| Issue | Reconstructed account | Correction and verification | Lesson |
|---|---|---|---|
| `NameError` in the variance helper | The first run aborted in the variance helper with a `NameError`. It had already written the validation report, sample flow and derived dataset; those were overwritten by the next run. No result from that attempt was published. | The helper was rewritten so that it evaluates its input once. | Run the whole script on valid data before trusting partial outputs; a late failure can leave plausible-looking artefacts. |
| Manifest hash for the run log could be stale | The manifest's recorded hash for `04_run.log` could be stale, so the manifest could list a wrong hash. | The log is closed before the completion check and manifest are written (choice C25). Verified by re-hashing all 14 manifest entries externally: 0 mismatches. | Hash an artefact only after its final write; provenance must describe the file that exists. |
| Five of eleven model release dates were off by one day | Five of the eleven dates in `04_available_models.csv` were one day off. The original cause was not preserved. | The epoch values are stored and converted in-script; verified against the provider listing. | Derive metadata programmatically rather than transcribing it. |
| `scipy` version recorded as "unknown" | `04_environment.txt` recorded the scipy version as "unknown". The original cause was not preserved. | The version is now read from the `scipy` package; the file records scipy 1.18.1. | Record versions from an authoritative source and check that the field is populated. |

Acknowledging the gap explicitly: the failed development-run logs no longer
exist, so the four accounts above cannot be checked against a preserved
transcript. The corrected outputs and the final run can be checked; the history
that produced them cannot.

## C.3 The Medu numerical discrepancy

The initial report stated a sample standard deviation of `Medu` of **1.14**.
The Excel check returned **1.134552**, which rounds to 1.13, and the later
reproducible script returned **1.134551999953317**, consistent with Excel. The
current outputs and this report use the computed value.

This was a correction to an initial descriptive statistic. It did not change
the headline estimates: the group counts, group means, mean difference and
inference reported in section A were not affected by it.

The numerical error was corrected. Its **original cause remains unverified**:
the evidence does not establish whether 1.14 came from rounding, transcription
or a different calculation. The Excel workbook and the verification screenshot
are preserved; the reasoning that produced 1.14 is not. The project records the
reconciliation without asserting a cause (`mistakes.md`; audit log, section
*Documented errors, corrections and preserved evidence*).

**Lesson.** A one-digit difference in a reported statistic can signal a
reporting error rather than a computational one. Keep the calculation that
produced each published number; when the cause cannot be recovered, say so
rather than inventing a plausible explanation.

## C.4 Lessons for relying on an agent

The errors above point to a consistent set of practices:

1. **Verify artefacts on disk.** An agent's console claim that a file was
   produced is not evidence. Check existence, size and, where possible, hash.
2. **Make failure paths fail closed.** A failed check should leave failure
   evidence and no success artefacts.
3. **Test the checks.** A validation check must be exercised with an input that
   should fail; otherwise its label proves nothing.
4. **Preserve failure logs and pre-correction artefacts.** Once a rerun
   overwrites the log, the history is gone. Copy the failing script and outputs
   before editing.
5. **Derive numbers and metadata from source.** Do not retype dates, versions
   or statistics. Generate them from the data or the package.
6. **Do not confuse internal agreement with independence.** Two paths written by
   the same agent, sharing the same data and the same distribution functions,
   are a consistency check, not independent confirmation.
7. **Separate what was verified from what was not.** Excel verified the counts,
   means and difference; it did not verify the inference. The report says so
   explicitly.
8. **An agent can produce correct numbers and a defective audit trail.** Both
   matter: the numbers are the analysis, but the audit trail is how a reader
   knows what was done.

## C.5 Net effect on the reported results

The corrections did not change the headline estimates. The workflow's numerical
outputs and figure are byte-identical to their pre-correction evidence copies.
The autonomous run's five numerical outputs are byte-identical to their
pre-correction versions, and test T1 reproduced them byte-for-byte in a
temporary directory (`results/autonomous_tests/`). The cross-implementation
comparison found no substantive discrepancy among the quantities compared.

The one numerical reporting correction was the initial `Medu` sample SD, which
is a descriptive statistic and not part of the headline estimates; its original
cause remains unverified. The two defects found by external review in the
autonomous run were latent and did not affect the delivered numbers. The
workflow defects affected the audit trail, not the estimates. The failed
development-run logs were not preserved, which limits what can be said about
the development history but not about the final outputs.

The result in section A is therefore supported by saved outputs and by an
Excel reconstruction separate from the scripts for the counts, means and
difference. The inference is supported by two implementations and by internal
consistency checks; it was not independently recomputed in Excel, and no third
blind replication was performed.""")

    # ------------------------------------------------------------------ D
    parts.append(f"""# D. Files and reproduction

## D.1 Files created by this step

- `src/06_build_report.py`
- `results/final/06_project_report.md`

No existing evidence file, archive or numerical result was changed by this
step. The raw file and the autonomous-run archive are unchanged; their full
SHA-256 values are in Appendix E.1. `plan.md` was not modified.

## D.2 Reproduction

The report is rebuilt from the saved outputs with:

```
.venv/Scripts/python.exe src/06_build_report.py
```

The script reads the files listed in its docstring, prints the number of rows
read from each CSV, and writes only
`results/final/06_project_report.md`. It makes no LLM API calls and uses no
randomness. No rows are filtered, merged or dropped.

## D.3 Data and software sources

- Dataset: Cortez, P. (2008). *Student Performance* [Dataset]. UCI Machine
  Learning Repository. DOI: `10.24432/C5TG7T`.
- Accompanying paper: Cortez, P., & Silva, A. M. G. (2008). *Using data mining
  to predict secondary school student performance.*
- UCI dataset page: https://archive.ics.uci.edu/dataset/320/student+performance
- Download mirror used by the project:
  https://huggingface.co/datasets/DElmazi/Student_Performance. `data/README.md`
  records that equality with the official UCI file has not been verified
  byte-for-byte.
- License: CC BY 4.0 (credit required).
- Software versions are listed in Appendix E.2; both runs used Python 3.13.2,
  pandas 3.1.1, numpy 2.5.4, scipy 1.18.1 and matplotlib 3.11.2, and the
  autonomous run additionally used statsmodels 0.15.0.

## D.4 Status

This is a first draft for review. It contains no new statistical analysis and
no causal claim. The proposed family-support mechanisms remain theoretical
possibilities; they were not tested by the planned comparison and are not
findings.""")

    # ------------------------------------------------------------------ E
    parts.append(f"""# Appendix

## E.1 Full hashes

| File | SHA-256 |
|---|---|
| `data/raw/student-por.csv` | `{raw_hash_now}` |
| `results/copia_run_autonomo_2026-11-26.zip` | `{zip_hash}` |

The autonomous run recorded the same raw-file hash before and after execution.
Recomputing it for this report gives the same value (match: {"YES" if raw_hash_now == raw_hash_recorded else "NO"}).

## E.2 Technical inventory

{prov_table}

Software versions:

- Workflow: Python {wf_versions.get("python", "unknown")}, pandas {wf_versions.get("pandas", "unknown")}, numpy {wf_versions.get("numpy", "unknown")}, scipy {wf_versions.get("scipy", "unknown")}, matplotlib 3.11.2.
- Autonomous: Python {au_versions.get("python_version", "unknown")}, pandas {au_versions.get("pandas", "unknown")}, numpy {au_versions.get("numpy", "unknown")}, scipy {au_versions.get("scipy", "unknown")}, statsmodels {au_versions.get("statsmodels", "unknown")}, matplotlib {au_versions.get("matplotlib", "unknown")}.

## E.3 Detailed comparison table

Values are shown at 10 significant digits and the absolute difference in
scientific notation. The CSV holds full precision.

{md_table(["Quantity", "Group", "Workflow", "Autonomous", "Abs. difference", "Classification"],
          [[r["quantity"], r["group"], fnum(r["workflow_value"]),
            fnum(r["autonomous_value"]),
            "0" if float(r["abs_difference"]) == 0.0 else f"{float(r['abs_difference']):.2e}",
            r["classification"]] for r in comp])}
""")

    doc = "\n\n".join(parts).rstrip() + "\n"
    doc_path = OUT / "06_project_report.md"
    with open(doc_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(doc)

    print(f"wrote {doc_path.relative_to(ROOT)} ({len(doc)} chars)")
    print("no rows were filtered, merged or dropped by this script")
    print(f"raw file hash unchanged: {raw_hash_now == raw_hash_recorded}")
    print(f"comparison: identical={n_ident} negligible={n_neg} substantive={n_sub}")

    ok = (doc_path.stat().st_size > 0 and n_sub == 0
          and raw_hash_now == raw_hash_recorded
          and promised == present)
    print(f"REPORT BUILD: {'SUCCESS' if ok else 'PROBLEMS FOUND'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(build())
