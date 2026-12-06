#!/usr/bin/env python3
"""
04_autonomous_analysis.py
=========================
Autonomous implementation of the analysis approved in plan.md.

Research question
-----------------
Do students with at least one tertiary-educated parent have higher average
final Portuguese grades?

Design (fixed by plan.md, not chosen here)
------------------------------------------
Outcome      : G3, final Portuguese grade, 0-20 scale.
Exposure     : parent_tertiary = 1 if Medu == 4 OR Fedu == 4, else 0.
Sample       : all observations with valid values for Medu, Fedu, G3.
               G3 = 0 is retained (no established justification to drop it).
Estimand     : mean(G3 | parent_tertiary = 1) - mean(G3 | parent_tertiary = 0).
Inference    : Welch two-sample t-test, two-sided 95% CI, unequal variances.

What this script does NOT do
----------------------------
* It does not read any earlier analysis script, prepared dataset, workflow
  result, Excel verification file, or mistakes.md.
* It does not modify data/raw/.
* It does not run any analysis beyond the one specified in plan.md.

Inputs  : data/raw/student-por.csv        (read-only)
Outputs : data/derived/autonomous/student_por_analysis_sample.csv
          results/autonomous/04_*.{csv,txt,md,log,png}

Run with:  .venv\\Scripts\\python.exe src\\04_autonomous_analysis.py
"""

from __future__ import annotations

import csv
import hashlib
import math
import platform
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats as sps
from statsmodels.stats.weightstats import CompareMeans

# --------------------------------------------------------------------------
# Fixed configuration (see 04_implementation_choices.md for justification)
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = Path(__file__).resolve()
RAW_PATH = ROOT / "data" / "raw" / "student-por.csv"
DERIVED_DIR = ROOT / "data" / "derived" / "autonomous"
OUT_DIR = ROOT / "results" / "autonomous"
DERIVED_PATH = DERIVED_DIR / "student_por_analysis_sample.csv"

ALPHA = 0.05                 # two-sided 95% interval
TERTIARY_CODE = 4            # documented: 4 = higher education
VALID_EDU_CODES = (0, 1, 2, 3, 4)
G3_MIN, G3_MAX = 0, 20

EXPECTED_COLUMNS = [
    "school", "sex", "age", "address", "famsize", "Pstatus", "Medu", "Fedu",
    "Mjob", "Fjob", "reason", "guardian", "traveltime", "studytime", "failures",
    "schoolsup", "famsup", "paid", "activities", "nursery", "higher", "internet",
    "romantic", "famrel", "freetime", "goout", "Dalc", "Walc", "health",
    "absences", "G1", "G2", "G3",
]
README_ROWS, README_COLS = 649, 33

# Model / provenance metadata. Version strings are marked "unknown" where the
# provider exposes none.
RUNNING_MODEL = {
    "provider_id": "opencode",
    "model_id": "deepseek-v4.1-flash-free",
    "model_name": "DeepSeek V4.1 Flash Free",
    "variant": "unknown (not exposed to the agent)",
    "version": "unknown (provider publishes no version string)",
    "role": "agent executing this run",
}

# Snapshot of the provider model catalogue, queried through the agent harness
# (tools.opencode.models, provider "opencode") on 2026-11-26, before this
# script was executed. Stored as literal data so the run is self-contained.
# Release timestamps are kept as the provider's epoch milliseconds and
# converted to dates here, to avoid hand-transcription error.
MODEL_CATALOG_SNAPSHOT = [
    ("opencode", "seaglass-alpha-free", "Seaglass Alpha Free", 1795651200000, "active", "minimal|low|medium|high|xhigh|max"),
    ("opencode", "tidepool-alpha-free", "Tidepool Alpha Free", 1794960000000, "active", "minimal|low|medium|high|xhigh|max"),
    ("opencode", "hy4-flash-free", "Hy4 flash Free", 1794787200000, "active", "none|high"),
    ("opencode", "iceman-free", "Iceman Free", 1793923200000, "active", ""),
    ("opencode", "flint-40b-free", "Flint 40B Free", 1792540800000, "active", "low|medium|high|xhigh|max"),
    ("opencode", "deepseek-v4.1-flash-free", "DeepSeek V4.1 Flash Free", 1792195200000, "active", "low|high|max"),
    ("opencode", "nemotron-3.5-super-vl-free", "Nemotron 3.5 Super VL Free", 1792022400000, "active", "none|minimal|low|medium|high|xhigh"),
    ("opencode", "beam-free", "Beam Free", 1791158400000, "active", "low|medium|high|xhigh|max"),
    ("opencode", "mimo-v2.6-flash-free", "MiMo-V2.6-Flash Free", 1790035200000, "active", ""),
    ("opencode", "nemotron-3.5-lightning-free", "Nemotron 3.5 Lightning Free", 1786406400000, "active", ""),
    ("opencode", "big-pickle", "Big Pickle", 1760659200000, "active", ""),
]

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
_LOG_FH = None


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str, level: str = "INFO") -> None:
    line = f"[{utc_now()}] {level:<5} {msg}"
    print(line, flush=True)
    if _LOG_FH is not None and not _LOG_FH.closed:
        _LOG_FH.write(line + "\n")
        _LOG_FH.flush()


def banner(msg: str) -> None:
    log("=" * 78)
    log(msg)
    log("=" * 78)


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def num_repr(x) -> str:
    """Full-precision string for a numeric value (no display rounding)."""
    if isinstance(x, (bool, np.bool_)):
        return str(int(x))
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, (float, np.floating)):
        return repr(float(x))
    return str(x)


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(r)
    log(f"wrote {path.relative_to(ROOT)} ({len(rows)} data rows)")


def write_text(path: Path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text if text.endswith("\n") else text + "\n")
    log(f"wrote {path.relative_to(ROOT)} ({len(text)} chars)")


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def validate(df: pd.DataFrame, raw_bytes: bytes) -> list[dict]:
    """Run every data-integrity check. Returns a list of check records."""
    checks: list[dict] = []

    def add(cid, desc, status, detail):
        checks.append({"id": cid, "description": desc, "status": status, "detail": detail})

    # --- schema -----------------------------------------------------------
    if list(df.columns) == EXPECTED_COLUMNS:
        add("V01", "column names and order match the documented 33 columns",
            "PASS", f"{len(df.columns)} columns, identical to data/README.md order")
    else:
        add("V01", "column names and order match the documented 33 columns",
            "FAIL", f"observed columns: {list(df.columns)}")

    if df.shape == (README_ROWS, README_COLS):
        add("V02", "file shape matches data/README.md",
            "PASS", f"{df.shape[0]} rows x {df.shape[1]} columns")
    else:
        add("V02", "file shape matches data/README.md",
            "WARN", f"observed {df.shape[0]} rows x {df.shape[1]} columns; "
                    f"README documents {README_ROWS} x {README_COLS}")

    # --- required variables ----------------------------------------------
    for col in ("Medu", "Fedu", "G3"):
        if col not in df.columns:
            add(f"V03-{col}", f"required column '{col}' present", "FAIL", "column missing")
            continue
        n_missing = int(df[col].isna().sum())
        add(f"V03-{col}", f"required column '{col}' has no missing values",
            "PASS" if n_missing == 0 else "FAIL",
            f"n_missing = {n_missing}")

    # --- education codes --------------------------------------------------
    for col in ("Medu", "Fedu"):
        s = pd.to_numeric(df[col], errors="coerce")
        non_numeric = int((s.isna() & df[col].notna()).sum())
        integral = bool((s.dropna() % 1 == 0).all()) if s.notna().any() else False
        unexpected = sorted(set(s.dropna().astype(float)) - set(map(float, VALID_EDU_CODES)))
        counts = {int(k): int(v) for k, v in s.value_counts().sort_index().items()}
        ok = (non_numeric == 0) and integral and not unexpected and s.notna().all()
        add(f"V04-{col}", f"'{col}' uses only documented codes 0-4, integral, none missing",
            "PASS" if ok else "FAIL",
            f"value_counts={counts}; non_numeric={non_numeric}; "
            f"unexpected_codes={unexpected if unexpected else 'none'}")

    # --- outcome ----------------------------------------------------------
    g3 = pd.to_numeric(df["G3"], errors="coerce")
    non_numeric_g3 = int((g3.isna() & df["G3"].notna()).sum())
    fractional = g3.notna() & (g3 % 1 != 0)
    n_fractional = int(fractional.sum())
    frac_examples = ", ".join(
        f"record {int(i) + 1} = {float(v)!r}"
        for i, v in list(zip(df.index[fractional], g3[fractional]))[:10]
    ) or "none"
    add("V05", "G3 values are integral (no fractional grades)",
        "PASS" if (non_numeric_g3 == 0 and n_fractional == 0) else "FAIL",
        f"fractional_values={n_fractional}, non_numeric={non_numeric_g3}, "
        f"examples={frac_examples}")

    outside = int(((g3 < G3_MIN) | (g3 > G3_MAX)).sum())
    n_zero = int((g3 == 0).sum())
    ok_range = (non_numeric_g3 == 0) and g3.notna().all() and outside == 0
    add("V06", "G3 within the documented 0-20 scale",
        "PASS" if ok_range else "FAIL",
        f"min={g3.min()}, max={g3.max()}, outside_0_20={outside}, "
        f"n_G3_eq_0={n_zero} (retained)")

    # --- whole-file hygiene (informational) -------------------------------
    n_na_total = int(df.isna().sum().sum())
    add("V07", "no missing cells anywhere in the file",
        "PASS" if n_na_total == 0 else "WARN", f"total NA cells = {n_na_total}")

    n_dup = int(df.duplicated().sum())
    add("V08", "no exact duplicate rows", "PASS" if n_dup == 0 else "WARN",
        f"duplicate rows = {n_dup}")

    non_ascii = sum(1 for b in raw_bytes if b > 127)
    add("V09", "raw file encoding is ASCII-clean (bears on README open question 5)",
        "PASS" if non_ascii == 0 else "WARN",
        f"non-ASCII bytes = {non_ascii} of {len(raw_bytes)}")

    return checks


def write_validation_report(checks, raw_sha_before, raw_sha_after, n_rows):
    fails = [c for c in checks if c["status"] == "FAIL"]
    warns = [c for c in checks if c["status"] == "WARN"]
    lines = []
    lines.append("04_validation_checks.txt")
    lines.append("=" * 78)
    lines.append("Generated by: src/04_autonomous_analysis.py")
    lines.append(f"Generated at: {utc_now()}")
    lines.append("Input       : data/raw/student-por.csv (opened read-only)")
    lines.append("")
    lines.append(f"Rows read: {n_rows}")
    lines.append(f"Raw file sha256 before run: {raw_sha_before}")
    lines.append(f"Raw file sha256 after run : {raw_sha_after}")
    lines.append(f"Raw file unchanged       : {'YES' if raw_sha_before == raw_sha_after else 'NO'}")
    lines.append("")
    lines.append(f"Checks: {len(checks)}  PASS: {len(checks)-len(fails)-len(warns)}  "
                 f"WARN: {len(warns)}  FAIL: {len(fails)}")
    lines.append("")
    for c in checks:
        lines.append(f"[{c['status']}] {c['id']}  {c['description']}")
        lines.append(f"        {c['detail']}")
    lines.append("")
    lines.append("Interpretation: a FAIL halts the run before any estimation; "
                 "a WARN is reported and does not halt the run.")
    write_text(OUT_DIR / "04_validation_checks.txt", "\n".join(lines))
    return fails


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------
def group_stats_math(x: np.ndarray) -> dict:
    """Descriptives from plain Python arithmetic (internal consistency path)."""
    vals = [float(v) for v in x.tolist()]
    n = len(vals)
    mean = math.fsum(vals) / n
    var = math.fsum((v - mean) ** 2 for v in vals) / (n - 1)
    return {
        "n": n,
        "mean": mean,
        "sd": math.sqrt(var),
        "var": var,
        "min": min(vals),
        "max": max(vals),
        "n_zero": sum(1 for v in vals if v == 0.0),
    }


def group_stats_pandas(x: pd.Series) -> dict:
    """Descriptives from pandas (primary path)."""
    sd = float(x.std(ddof=1))
    return {
        "n": int(x.size),
        "mean": float(x.mean()),
        "sd": sd,
        "var": sd * sd,
        "min": float(x.min()),
        "max": float(x.max()),
        "n_zero": int((x == 0).sum()),
    }


def welch_from_scratch(x1: np.ndarray, x0: np.ndarray) -> dict:
    """Plain-Python Welch statistics. Used ONLY as an internal consistency
    check of the statsmodels result, not as independent verification."""
    s1 = group_stats_math(x1)
    s0 = group_stats_math(x0)
    diff = s1["mean"] - s0["mean"]
    a = s1["var"] / s1["n"]
    b = s0["var"] / s0["n"]
    se = math.sqrt(a + b)
    t = diff / se
    df = (a + b) ** 2 / (a ** 2 / (s1["n"] - 1) + b ** 2 / (s0["n"] - 1))
    p = 2.0 * float(sps.t.sf(abs(t), df))
    tcrit = float(sps.t.ppf(1.0 - ALPHA / 2.0, df))
    return {
        "n1": s1["n"], "n0": s0["n"],
        "mean1": s1["mean"], "mean0": s0["mean"],
        "sd1": s1["sd"], "sd0": s0["sd"],
        "diff": diff, "se": se, "t": t, "df": df, "p": p,
        "tcrit": tcrit, "ci_low": diff - tcrit * se, "ci_high": diff + tcrit * se,
    }


def main() -> int:
    global _LOG_FH

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    _LOG_FH = open(OUT_DIR / "04_run.log", "w", encoding="utf-8", newline="\n")

    t_start = utc_now()
    banner("04_autonomous_analysis.py - autonomous run of the plan.md analysis")
    log(f"started_utc={t_start}")
    log(f"script={SCRIPT_PATH}")
    log(f"cwd={Path.cwd()}")
    log(f"raw_input={RAW_PATH}")

    # ---------------- Step 1: read raw file (read-only) ------------------
    banner("Step 1 - read raw data (no modification)")
    raw_bytes = RAW_PATH.read_bytes()
    raw_sha_before = sha256_file(RAW_PATH)
    log(f"raw sha256 (before) = {raw_sha_before}")
    log(f"raw size = {len(raw_bytes)} bytes")

    df = pd.read_csv(RAW_PATH, sep=";")
    log(f"read {df.shape[0]} rows x {df.shape[1]} columns")

    checks = validate(df, raw_bytes)
    for c in checks:
        log(f"check {c['id']} [{c['status']}] {c['description']} :: {c['detail']}",
            level=c["status"])

    # ---------------- Step 2: validation gate ----------------------------
    banner("Step 2 - validation gate")
    raw_sha_after = sha256_file(RAW_PATH)
    fails = write_validation_report(checks, raw_sha_before, raw_sha_after, len(df))
    log(f"raw sha256 (after)  = {raw_sha_after}")
    log(f"raw file unchanged  = {raw_sha_before == raw_sha_after}")

    if fails:
        log(f"VALIDATION FAILED with {len(fails)} failing check(s); "
            f"stopping before any estimation. No analysis output was produced.",
            level="ERROR")
        for c in fails:
            log(f"  FAIL {c['id']}: {c['description']} :: {c['detail']}", level="ERROR")
        _LOG_FH.close()
        return 1
    log("validation gate PASSED - no missing or unexpected values in Medu, Fedu, G3")

    # ---------------- Step 3: derived variable and sample ----------------
    banner("Step 3 - derive parent_tertiary and define the analysis sample")
    # Convert only after an explicit integrality guard: a fractional value must
    # stop the run, never be silently rounded or truncated by astype(int).
    medu_raw = pd.to_numeric(df["Medu"], errors="coerce")
    fedu_raw = pd.to_numeric(df["Fedu"], errors="coerce")
    g3_raw = pd.to_numeric(df["G3"], errors="coerce")
    non_integral = []
    for name, s in (("Medu", medu_raw), ("Fedu", fedu_raw), ("G3", g3_raw)):
        if bool(s.isna().any()) or not bool((s % 1 == 0).all()):
            bad = s[s.isna() | (s % 1 != 0)]
            non_integral.append((name, bad))
    if non_integral:
        for name, bad in non_integral:
            log(f"STOP: '{name}' contains non-integral or missing values: "
                f"{list(zip((bad.index + 1).tolist(), bad.tolist()))[:10]}", level="ERROR")
        log("Refusing to round or truncate. No analysis was run.", level="ERROR")
        _LOG_FH.close()
        return 1

    medu = medu_raw.astype(int)
    fedu = fedu_raw.astype(int)
    g3 = g3_raw.astype(int)

    parent_tertiary = np.where((medu == TERTIARY_CODE) | (fedu == TERTIARY_CODE), 1, 0)
    df = df.assign(parent_tertiary=parent_tertiary.astype(int))
    log(f"parent_tertiary counts: {df['parent_tertiary'].value_counts().sort_index().to_dict()}")
    assert set(df["parent_tertiary"].unique()) <= {0, 1}, "parent_tertiary is not binary"

    # Explicit validity mask. Per the approved instructions, missing or
    # unexpected values must STOP the run, never trigger silent dropping.
    valid = (
        medu.isin(VALID_EDU_CODES)
        & fedu.isin(VALID_EDU_CODES)
        & g3.between(G3_MIN, G3_MAX)
    )
    n_total = int(len(df))
    n_valid = int(valid.sum())
    n_invalid = n_total - n_valid
    log(f"rows read = {n_total}; rows with valid Medu/Fedu/G3 = {n_valid}; "
        f"invalid = {n_invalid}")

    if n_invalid != 0:
        bad = df.loc[~valid, ["Medu", "Fedu", "G3"]]
        log(f"STOP: {n_invalid} row(s) have missing or out-of-range Medu/Fedu/G3. "
            f"No exclusion is applied automatically; the run stops here so the "
            f"issue can be reported before any observation is dropped.", level="ERROR")
        write_csv(
            OUT_DIR / "04_invalid_rows.csv",
            ["raw_row_id", "Medu", "Fedu", "G3"],
            [[int(i) + 1, num_repr(r.Medu), num_repr(r.Fedu), num_repr(r.G3)]
             for i, r in bad.iterrows()],
        )
        _LOG_FH.close()
        return 2

    sample = df.loc[valid].copy()
    sample.insert(0, "row_id", np.arange(1, n_total + 1))
    log(f"analysis sample = {len(sample)} rows; dropped = 0; "
        f"reason = no invalid values found (no complete-case exclusion applied)")
    log(f"G3 = 0 rows retained: {int((sample['G3'] == 0).sum())} "
        f"(plan.md: no established justification to exclude)")

    # Sample flow table (AGENTS.md: report n and reason after every filter)
    flow_rows = [
        ["raw file read", n_total, 0, "none", "data/raw/student-por.csv"],
        ["schema and value-domain validation", n_total, 0,
         "all checks passed; no missing or unexpected Medu/Fedu/G3 values",
         "04_validation_checks.txt"],
        ["analysis sample (valid Medu, Fedu, G3)", len(sample), 0,
         f"no complete-case exclusion applied; G3 = 0 rows retained "
         f"({int((sample['G3'] == 0).sum())})",
         "04_sample_flow.csv"],
    ]
    write_csv(OUT_DIR / "04_sample_flow.csv",
              ["step", "n_rows", "n_dropped", "reason", "evidence_file"],
              flow_rows)

    # Save derived analysis sample
    derived = sample[["row_id", "school", "Medu", "Fedu", "parent_tertiary", "G3"]].copy()
    derived.to_csv(DERIVED_PATH, index=False, lineterminator="\n")
    log(f"wrote {DERIVED_PATH.relative_to(ROOT)} ({len(derived)} rows)")

    # ---------------- Step 4: descriptives -------------------------------
    banner("Step 4 - group descriptives")
    g1 = sample.loc[sample["parent_tertiary"] == 1, "G3"]
    g0 = sample.loc[sample["parent_tertiary"] == 0, "G3"]
    x1 = g1.to_numpy(dtype=float)
    x0 = g0.to_numpy(dtype=float)
    s1 = group_stats_pandas(g1)
    s0 = group_stats_pandas(g0)
    diff = s1["mean"] - s0["mean"]

    log(f"parent_tertiary=1: n={s1['n']}, mean={s1['mean']!r}, sd={s1['sd']!r}, "
        f"min={s1['min']}, max={s1['max']}, n_G3_0={s1['n_zero']}")
    log(f"parent_tertiary=0: n={s0['n']}, mean={s0['mean']!r}, sd={s0['sd']!r}, "
        f"min={s0['min']}, max={s0['max']}, n_G3_0={s0['n_zero']}")
    log(f"difference (1 minus 0) = {diff!r}")

    desc_rows = []
    for label, s in (("parent_tertiary=1", s1), ("parent_tertiary=0", s0)):
        desc_rows.append([label, s["n"], num_repr(s["mean"]), num_repr(s["sd"]),
                          num_repr(s["var"]), s["min"], s["max"], s["n_zero"]])
    write_csv(OUT_DIR / "04_group_descriptives.csv",
              ["group", "n", "mean_G3", "sd_G3_sample_ddof1", "var_G3_sample",
               "min_G3", "max_G3", "n_G3_eq_0"],
              desc_rows)

    # ---------------- Step 5: Welch test and 95% CI ----------------------
    banner("Step 5 - Welch two-sample t-test and two-sided 95% CI")
    cm = CompareMeans.from_data(x1, x0)
    t_stat, p_value, df_welch = cm.ttest_ind(usevar="unequal")
    ci_low, ci_high = cm.tconfint_diff(alpha=ALPHA, usevar="unequal")
    se = math.sqrt(s1["var"] / s1["n"] + s0["var"] / s0["n"])

    log(f"t = {float(t_stat)!r}")
    log(f"Welch df = {float(df_welch)!r}")
    log(f"p (two-sided) = {float(p_value)!r}")
    log(f"95% CI for difference = [{float(ci_low)!r}, {float(ci_high)!r}]")
    log(f"standard error of difference = {se!r}")
    log(f"check: difference / se = {diff / se!r} vs t = {float(t_stat)!r}")

    welch_rows = [
        ["test", "Welch two-sample t-test (unequal variances)", ""],
        ["alternative", "two-sided", ""],
        ["alpha", num_repr(ALPHA), "1 - confidence level"],
        ["n_parent_tertiary_1", num_repr(s1["n"]), "students with Medu=4 or Fedu=4"],
        ["n_parent_tertiary_0", num_repr(s0["n"]), "all other students"],
        ["mean_G3_parent_tertiary_1", num_repr(s1["mean"]), "grade points, 0-20 scale"],
        ["mean_G3_parent_tertiary_0", num_repr(s0["mean"]), "grade points, 0-20 scale"],
        ["sd_G3_parent_tertiary_1", num_repr(s1["sd"]), "sample SD, ddof=1"],
        ["sd_G3_parent_tertiary_0", num_repr(s0["sd"]), "sample SD, ddof=1"],
        ["difference_mean_G3", num_repr(diff), "mean(1) - mean(0), grade points"],
        ["se_difference", num_repr(se), "sqrt(s1^2/n1 + s0^2/n0)"],
        ["t_statistic", num_repr(float(t_stat)), "statsmodels CompareMeans.ttest_ind"],
        ["df_welch_satterthwaite", num_repr(float(df_welch)),
         "Welch-Satterthwaite approximation"],
        ["p_value_two_sided", num_repr(float(p_value)), "not used for the plan.md verdict"],
        ["ci95_low", num_repr(float(ci_low)), "two-sided 95% CI, Welch df"],
        ["ci95_high", num_repr(float(ci_high)), "two-sided 95% CI, Welch df"],
        ["estimator_source", "statsmodels.stats.weightstats.CompareMeans", "usevar='unequal'"],
        ["distribution_source", "scipy.stats.t (via statsmodels)", "t distribution, Welch df"],
    ]
    write_csv(OUT_DIR / "04_welch_test.csv", ["quantity", "value", "notes"], welch_rows)

    # ---------------- Step 6: internal consistency check -----------------
    banner("Step 6 - internal consistency check (csv/math, same estimand)")
    # Re-read the saved derived CSV with the csv module: a separate data path
    # and separate arithmetic from the pandas/statsmodels computation above.
    csv_pairs = []
    with open(DERIVED_PATH, "r", encoding="utf-8", newline="") as fh:
        for rec in csv.DictReader(fh):
            csv_pairs.append((int(rec["parent_tertiary"]), float(rec["G3"])))
    log(f"re-read {DERIVED_PATH.relative_to(ROOT)}: {len(csv_pairs)} records")
    x1_csv = np.array([g for t, g in csv_pairs if t == 1], dtype=float)
    x0_csv = np.array([g for t, g in csv_pairs if t == 0], dtype=float)
    log(f"csv counts: parent_tertiary=1 -> {x1_csv.size}, "
        f"parent_tertiary=0 -> {x0_csv.size}")
    chk = welch_from_scratch(x1_csv, x0_csv)
    log("recomputed with csv/math + scipy.stats.t quantile:")
    for k in ("n1", "n0", "mean1", "mean0", "sd1", "sd0", "diff", "se", "t", "df",
              "p", "tcrit", "ci_low", "ci_high"):
        log(f"  {k} = {chk[k]!r}")

    pairs = [
        ("n_parent_tertiary_1", float(s1["n"]), float(chk["n1"]), "count", 0.0),
        ("n_parent_tertiary_0", float(s0["n"]), float(chk["n0"]), "count", 0.0),
        ("mean_G3_parent_tertiary_1", s1["mean"], chk["mean1"], "float", 1e-12),
        ("mean_G3_parent_tertiary_0", s0["mean"], chk["mean0"], "float", 1e-12),
        ("sd_G3_parent_tertiary_1", s1["sd"], chk["sd1"], "float", 1e-12),
        ("sd_G3_parent_tertiary_0", s0["sd"], chk["sd0"], "float", 1e-12),
        ("difference_mean_G3", diff, chk["diff"], "float", 1e-12),
        ("se_difference", se, chk["se"], "float", 1e-12),
        ("t_statistic", float(t_stat), chk["t"], "float", 1e-10),
        ("df_welch_satterthwaite", float(df_welch), chk["df"], "float", 1e-10),
        ("p_value_two_sided", float(p_value), chk["p"], "float", 1e-10),
        ("ci95_low", float(ci_low), chk["ci_low"], "float", 1e-10),
        ("ci95_high", float(ci_high), chk["ci_high"], "float", 1e-10),
    ]
    check_rows = []
    all_agree = True
    for name, primary, check, kind, tol in pairs:
        absdiff = abs(float(primary) - float(check))
        agrees = absdiff <= tol * max(1.0, abs(float(primary)), abs(float(check)))
        all_agree = all_agree and agrees
        check_rows.append([name, num_repr(primary), num_repr(check), num_repr(absdiff),
                           num_repr(tol), "YES" if agrees else "NO", kind])
    write_csv(
        OUT_DIR / "04_internal_consistency_check.csv",
        ["quantity", "primary_value_statsmodels_pandas", "check_value_csv_math",
         "abs_difference", "tolerance", "agrees", "value_kind"],
        check_rows,
    )
    log(f"internal consistency check: all quantities agree = {all_agree}")

    # Fail-fast gate: a failed consistency check must never lead to a figure,
    # an interpretation, a completion check or a manifest. Those files are the
    # only things that can present a run as successful, so none is written.
    if not all_agree:
        disagree = [r for r in check_rows if r[5] == "NO"]
        evidence = [
            "04_consistency_failure.txt",
            "=" * 78,
            "Generated by: src/04_autonomous_analysis.py",
            f"Generated at: {utc_now()}",
            "",
            "RESULT: internal consistency check FAILED.",
            "",
            "The primary pandas/statsmodels values and the csv/math recomputation",
            "of the same estimand disagree beyond tolerance. The run was stopped.",
            "",
            f"Disagreeing quantities: {len(disagree)} of {len(check_rows)}",
            "",
            "quantity,primary_value,check_value,abs_difference,tolerance",
        ]
        for r in disagree:
            evidence.append(f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]}")
        evidence += [
            "",
            "Files written by this failed run:",
            "  results/autonomous/04_run.log",
            "  results/autonomous/04_validation_checks.txt",
            "  results/autonomous/04_sample_flow.csv",
            "  results/autonomous/04_group_descriptives.csv",
            "  results/autonomous/04_welch_test.csv",
            "  results/autonomous/04_internal_consistency_check.csv",
            "  results/autonomous/04_consistency_failure.txt",
            "  data/derived/autonomous/student_por_analysis_sample.csv",
            "",
            "Files deliberately NOT written because the run failed:",
            "  results/autonomous/04_figure_g3_by_parent_tertiary.png",
            "  results/autonomous/04_interpretation.md",
            "  results/autonomous/04_completion_check.txt",
            "  results/autonomous/04_output_manifest.csv",
            "  results/autonomous/04_implementation_choices.md",
            "  results/autonomous/04_model_calls.md",
            "  results/autonomous/04_available_models.csv",
            "  results/autonomous/04_environment.txt",
            "",
            "Any of those files already present in this directory were written by",
            "an earlier run and do not describe this failed run.",
            "",
            "Exit code: 4",
        ]
        write_text(OUT_DIR / "04_consistency_failure.txt", "\n".join(evidence))
        log(f"STOP: internal consistency check FAILED for {len(disagree)} quantity(ies): "
            f"{[r[0] for r in disagree]}", level="ERROR")
        log("No figure, interpretation, completion check or manifest was written. "
            "This run must not be presented as successful.", level="ERROR")
        log("RUN FAILED: internal consistency check", level="ERROR")
        _LOG_FH.close()
        return 4

    # ---------------- Step 7: figure -------------------------------------
    banner("Step 7 - figure")
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.4),
                             gridspec_kw={"width_ratios": [1.45, 1.0]})
    ax = axes[0]
    ax.boxplot([x0, x1], tick_labels=["parent_tertiary = 0", "parent_tertiary = 1"],
               widths=0.5, patch_artist=True,
               boxprops=dict(facecolor="#dbe6f2", edgecolor="#33506e"),
               medianprops=dict(color="#1a2b3c", linewidth=1.4),
               whiskerprops=dict(color="#33506e"),
               capprops=dict(color="#33506e"),
               flierprops=dict(marker="o", markersize=3, markerfacecolor="none",
                               markeredgecolor="#7f8c9a"))
    ax.scatter([1, 2], [s0["mean"], s1["mean"]], marker="D", s=42, color="#c0392b",
               zorder=3, label="group mean")
    ax.set_ylabel("G3 (final Portuguese grade, 0-20)")
    ax.set_title(f"G3 by parental education\n"
                 f"n0 = {s0['n']}, n1 = {s1['n']}", fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.7)
    ax.set_axisbelow(True)

    ax2 = axes[1]
    ax2.errorbar([1], [diff], yerr=[[diff - float(ci_low)], [float(ci_high) - diff]],
                 fmt="o", color="#c0392b", capsize=7, markersize=7,
                 ecolor="#c0392b", elinewidth=1.6)
    ax2.axhline(0, color="#555555", linestyle="--", linewidth=1)
    ax2.set_xlim(0.4, 1.6)
    ax2.set_xticks([1])
    ax2.set_xticklabels(["difference\n(1 minus 0)"], fontsize=9)
    ax2.set_ylabel("mean G3 difference (grade points)")
    ax2.set_title(f"Mean difference with 95% CI\n[{float(ci_low):.2f}, {float(ci_high):.2f}]",
                  fontsize=10)
    ax2.grid(axis="y", color="#e6e6e6", linewidth=0.7)
    ax2.set_axisbelow(True)

    fig.tight_layout()
    fig_path = OUT_DIR / "04_figure_g3_by_parent_tertiary.png"
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)
    log(f"wrote {fig_path.relative_to(ROOT)}")

    # ---------------- Step 8: interpretation -----------------------------
    banner("Step 8 - interpretation under the plan.md decision rule")
    if float(ci_low) > 0:
        verdict = ("The 95% confidence interval lies entirely above zero, which "
                   "supports the predicted positive association.")
        verdict_short = "supports the predicted positive association"
    elif float(ci_high) < 0:
        verdict = ("The 95% confidence interval lies entirely below zero, which "
                   "contradicts the predicted positive association.")
        verdict_short = "contradicts the predicted positive association"
    else:
        verdict = ("The 95% confidence interval contains zero, which is "
                   "inconclusive. It is not proof that there is no association.")
        verdict_short = "inconclusive (interval contains zero)"
    log(f"verdict = {verdict_short}")

    # Derived from the computed check, never hard-coded, so the text cannot
    # assert agreement if the check failed.
    consistency_line = (
        "All quantities agree with the primary computation."
        if all_agree
        else "The internal consistency check FAILED; see 04_consistency_failure.txt."
    )

    interp = f"""# Interpretation

Generated by `src/04_autonomous_analysis.py`.
Every number below is written by the script from the same computed values that
produced the saved CSV files named in the traceability table. Full precision is
kept in the CSVs; values here are rounded for display only.

## Question

Do students with at least one tertiary-educated parent have higher average final
Portuguese grades?

## Design as fixed by plan.md

- Data: `data/raw/student-por.csv`, one student per row, Portuguese-language course.
- Outcome: `G3`, final grade on the documented 0-20 scale.
- Exposure: `parent_tertiary` = 1 if `Medu` = 4 or `Fedu` = 4, else 0.
- Sample: all {len(sample)} rows with valid `Medu`, `Fedu`, `G3`. No observation was
  excluded. {int((sample['G3'] == 0).sum())} rows with `G3` = 0 were retained, as plan.md
  requires; their meaning is not established in the documentation
  (`data/README.md`, section 4).
- Estimand: mean(G3 | parent_tertiary = 1) - mean(G3 | parent_tertiary = 0).
- Inference: Welch two-sample t-test, two-sided 95% confidence interval,
  unequal variances assumed.

## Result

| Group | n | Mean G3 | Sample SD |
|---|---|---|---|
| At least one parent with higher education (`parent_tertiary` = 1) | {s1['n']} | {s1['mean']:.4f} | {s1['sd']:.4f} |
| No parent with higher education (`parent_tertiary` = 0) | {s0['n']} | {s0['mean']:.4f} | {s0['sd']:.4f} |
| Difference (1 minus 0) | | {diff:+.4f} | |

- Standard error of the difference: {se:.4f}
- Welch t = {float(t_stat):.4f} on {float(df_welch):.4f} degrees of freedom
- Two-sided p = {float(p_value):.4g}
- Two-sided 95% confidence interval for the difference: [{float(ci_low):.4f}, {float(ci_high):.4f}]
  grade points

## Application of the plan.md decision rule

{verdict}

The p-value is reported for completeness only; plan.md bases the verdict on the
confidence interval, not on a threshold applied to p.

## What this does and does not show

- This is an observational association between parental education and final
  grade in this sample. It is not a causal effect of parental education.
- The proposed mechanisms in plan.md (educational support, familiarity with
  schooling, cultural resources) are not measured here and are not established
  by this analysis.
- The data come from two Portuguese secondary schools. Nothing here justifies
  generalising to all Portuguese students.
- `parent_tertiary` is a binary summary of an ordinal variable. Collapsing
  `Medu` and `Fedu` into one indicator discards information about which parent
  and which level; that simplification is mandated by plan.md, not chosen here.
- No adjustment for confounders was made, because plan.md specifies an
  unadjusted group comparison.

## Internal consistency check

A second computation of the same estimand (group descriptives and the Welch
formulas in plain `csv`/`math`, with `scipy.stats.t` used only for the
t-distribution quantile at the calculated Welch degrees of freedom) is saved in
`04_internal_consistency_check.csv`. {consistency_line} This is an internal consistency check of one script, **not**
independent verification: the two paths share the same input file, the same
`scipy.stats.t` distribution functions, and the same author. Independent
verification of the group means and their difference is being performed
separately by the researcher and is not part of this run.

## Traceability

| Number | Saved in | Produced by |
|---|---|---|
| n per group, means, SDs, min, max, count of G3 = 0 | `results/autonomous/04_group_descriptives.csv` | `src/04_autonomous_analysis.py` |
| difference, SE, t, df, p, 95% CI | `results/autonomous/04_welch_test.csv` | `src/04_autonomous_analysis.py` |
| rows read, rows retained, drops and reasons | `results/autonomous/04_sample_flow.csv` | `src/04_autonomous_analysis.py` |
| validation checks and raw-file hashes | `results/autonomous/04_validation_checks.txt` | `src/04_autonomous_analysis.py` |
| analysis sample underlying all numbers | `data/derived/autonomous/student_por_analysis_sample.csv` | `src/04_autonomous_analysis.py` |
| recomputation of the same estimand | `results/autonomous/04_internal_consistency_check.csv` | `src/04_autonomous_analysis.py` |
| figure | `results/autonomous/04_figure_g3_by_parent_tertiary.png` | `src/04_autonomous_analysis.py` |
"""
    write_text(OUT_DIR / "04_interpretation.md", interp)

    # ---------------- Step 9: implementation choices ---------------------
    banner("Step 9 - implementation choices log")
    choices = f"""# Implementation choices

Every choice made while implementing the approved `plan.md` analysis, and the
clause it implements. `plan.md` was not modified.

| # | Choice | Justification / plan.md reference |
|---|---|---|
| C01 | Single script `src/04_autonomous_analysis.py` performs read, validation, derivation, estimation, figure, and reporting in one run. | plan.md "Reproducibility": numbered scripts in `src/`, outputs in `results/`. |
| C02 | Raw file read with `pandas.read_csv(sep=';')` and never written to. SHA-256 is recorded before and after and compared. | AGENTS.md "Never modify anything in `data/raw/`". |
| C03 | `Medu` and `Fedu` are required to be integral and to take only documented codes 0-4; `G3` is required to be integral and within 0-20. Any violation is a FAIL that halts the run. | plan.md "Check for missing or unexpected codes before creating this variable." |
| C04 | No observation is dropped automatically. The script builds an explicit validity mask; if any row is invalid it stops, writes `04_invalid_rows.csv`, and exits with code 2 before estimating anything. | Approved instruction: "stop and report the issue before excluding observations". |
| C05 | `parent_tertiary = 1` if `Medu = 4` or `Fedu = 4`, else 0, applied to integer codes. | plan.md "Variables". |
| C06 | All {len(sample)} valid rows are analysed; `G3` = 0 is retained. | plan.md "Sample" and "Retain G3 = 0". |
| C07 | Group standard deviations use `ddof=1` (sample SD). | plan.md "sample standard deviation". |
| C08 | Difference computed as mean(1) - mean(0), i.e. the direction stated in plan.md and the hypothesis. | plan.md "Calculate the difference". |
| C09 | Welch test and interval from `statsmodels.stats.weightstats.CompareMeans` with `usevar='unequal'`; the interval uses the Welch-Satterthwaite degrees of freedom returned by `ttest_ind`, not a normal critical value. | plan.md "Welch's two-sample t-test and its two-sided 95% confidence interval, allowing unequal group variances." |
| C10 | Alpha fixed at 0.05, two-sided, so the interval is a 95% interval. | plan.md "two-sided 95% confidence interval". |
| C11 | A second computation of the same estimand uses only `csv` + `math`, plus `scipy.stats.t` for the t quantile at the calculated Welch df. It is labelled an internal consistency check, never independent or Excel verification. | Approved instruction on the internal consistency check. |
| C12 | Shared dependency disclosed: both paths obtain the t distribution from `scipy.stats.t`. The check therefore validates data handling and arithmetic, not the distribution implementation. | Approved instruction: "Document the shared distribution-function dependency". |
| C13 | Agreement tolerance: exact for counts; 1e-12 for means, SDs, difference and SE; 1e-10 for t, df, p and interval bounds. | Internal consistency only; tolerances are far below any substantively meaningful difference. |
| C14 | A `row_id` column (1-based data-record index; file line = `row_id` + 1) is added to the derived CSV only, to make every analysed row traceable to the raw file. | AGENTS.md traceability; raw file untouched. |
| C15 | Derived data written to `data/derived/autonomous/student_por_analysis_sample.csv`, columns `row_id, school, Medu, Fedu, parent_tertiary, G3`. | Approved instruction; `data/README.md` section 3. |
| C16 | The p-value is reported but the verdict follows only the plan.md confidence-interval rule. | plan.md "Interpretation". |
| C17 | The figure has two panels: boxplots of G3 by group with group means marked, and the mean difference with its 95% CI against a zero line. It is descriptive and adds no new estimand. | Approved output list ("figures"); no additional statistical analysis. |
| C18 | No random seed is set because the run contains no stochastic step: no bootstrap, no permutation, no jitter, no sampling. | AGENTS.md "Fix random seeds" - satisfied vacuously and stated explicitly rather than inventing a seed. |
| C19 | Numbers are stored at full precision in CSV; rounding to 4 decimals appears only in `04_interpretation.md`, generated from the same variables. | AGENTS.md "Round only for display". |
| C20 | The interpretation text is generated by the script from computed values, not retyped, so no number can drift from its source. | AGENTS.md "Every number ... comes from a file in `results/`". |
| C21 | `04_model_calls.md` records the verbatim task prompt, the executing model, and the fact that the analysis script makes no model calls. Provider version information is recorded as "unknown" where none is published. | AGENTS.md "log the prompt, output and model name of every model call"; approved instruction on model recording. |
| C22 | `04_available_models.csv` stores the provider catalogue snapshot as literal data captured before the run, so the run stays self-contained and reproducible. | Approved instruction "available model information". |
| C23 | `04_output_manifest.csv` lists every promised file with size and SHA-256; the script fails if any promised file is missing or empty. | Approved instruction "Verify that all promised output files were actually written". |
| C24 | No comparison with the workflow run, no sensitivity analysis, no subgroup test, no regression, no alternative outcome or exposure definition. | Approved instruction; plan.md scope. |
| C25 | The run log is closed before the completion check and manifest are written, so the sizes and hashes recorded in `04_output_manifest.csv` are final. `04_completion_check.txt` saves the verification result as its own file. | Approved instruction "Verify that all promised output files were actually written". |
| C26 | `G3`, `Medu` and `Fedu` are checked for integrality before any integer conversion. A fractional value is a validation FAIL: the run stops with exit code 1 and the offending record numbers and values are written to `04_validation_checks.txt`. Values are never rounded or truncated. | External review finding 1 (2026-11-26); plan.md "Check for missing or unexpected codes before creating this variable". |
| C27 | A failed internal consistency check stops the run with exit code 4 after writing `04_consistency_failure.txt`. No figure, interpretation, completion check or manifest is written, and the interpretation text derives its agreement sentence from the computed check rather than asserting it. | External review finding 2 (2026-11-26). |
| C28 | The validity mask in Step 3 is kept as a second guard against silent dropping, even though the validation gate already rejects invalid rows first. | Approved instruction "stop and report the issue before excluding observations". |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Run completed: all checks passed, all promised outputs written. |
| 1 | Validation FAIL (missing, non-numeric, fractional or out-of-range values): no estimation performed. |
| 3 | Output manifest or completion check failed: a promised file is missing or empty. |
| 4 | Internal consistency check failed: failure evidence saved, no success artifacts written. |


## Known limitations carried into the report

- `parent_tertiary` collapses an ordinal variable and ignores which parent holds
  the tertiary qualification.
- `G3` = 0 rows are retained but their substantive meaning is undocumented
  (`data/README.md` unresolved question 2).
- The dataset is observational and covers two schools; no causal or
  population-level claim is made.
"""
    write_text(OUT_DIR / "04_implementation_choices.md", choices)

    # ---------------- Step 10: model / prompt log ------------------------
    banner("Step 10 - model and prompt log")
    model_calls = f"""# Model calls and task prompt

## Executing model

| Field | Value |
|---|---|
| Provider ID | `{RUNNING_MODEL['provider_id']}` |
| Model ID | `{RUNNING_MODEL['model_id']}` |
| Model name | {RUNNING_MODEL['model_name']} |
| Variant | {RUNNING_MODEL['variant']} |
| Version string | {RUNNING_MODEL['version']} |
| Role | {RUNNING_MODEL['role']} |
| Agent harness | OpenCode |
| Run date (UTC) | {t_start} |

The provider exposes no version string for this model, so version is recorded as
unknown rather than inferred.

## Model calls made by the analysis

None. `src/04_autonomous_analysis.py` is deterministic code: it reads a CSV,
computes statistics with `pandas`/`statsmodels`/`scipy`, and writes files. It
makes no API calls, sends no prompts, and produces no model output. The only
model involved in this run is the agent that wrote and executed the script, and
its prompt and role are recorded below.

## Prompt 1 - task specification (verbatim)

```
We are preparing the autonomous run required by the project brief.
The step-by-step workflow is already complete.

Read:
- AGENTS.md
- plan.md
- data/README.md
- data/raw/student-por.csv, if inspection is necessary

Follow the approved research question, hypothesis, sample rules
and statistical method in plan.md.

Develop an independent implementation. Do not read or reuse
previous analysis scripts, prepared datasets, workflow results,
Excel verification files or mistakes.md.
If prior results are already present in your context, disclose that.

Keep this run separate:
- Script: src/04_autonomous_analysis.py
- Derived data, if needed: data/derived/autonomous/
- Tables, figures, logs and interpretation: results/autonomous/

Preserve all existing files and keep data/raw/ unchanged.

Once I authorise execution in Build, carry out the complete
approved analysis without requesting approval for each analytical
step. Make routine implementation decisions yourself within
plan.md and document every choice made without asking me.

Save the task prompt, available model information, execution log,
implementation choices and final interpretation. Every reported
number must be traceable to a saved output and generating script.
Verify that all promised output files were actually written.

Do not compare with the workflow results yet.
Do not change plan.md or introduce additional statistical analyses.

For now, remain in Plan: present one concise execution plan
and the proposed output files. Do not execute or write files.
```

## Prompt 2 - approval and clarifications (verbatim)

```
I approve the complete autonomous run, with these clarifications:

1. Do not automatically apply complete-case exclusions.
   If Medu, Fedu or G3 contains missing or unexpected values,
   stop and report the issue before excluding observations.
   Retain G3 = 0 as specified in plan.md.

2. For the internal consistency check, compute the descriptive
   statistics and Welch formulas independently using csv/math.
   You may use scipy.stats for the t-distribution quantile.
   Use the calculated Welch degrees of freedom for the 95% CI;
   do not substitute a fixed normal critical value.
   Document the shared distribution-function dependency and
   continue to label this an internal consistency check.

Proceed with the proposed implementation and outputs.
Make routine implementation choices autonomously within plan.md
and record them without asking for intermediate approval.

Ensure every reported numerical result is traceable to its saved
output file and generating script. Record the actual model used;
mark unavailable version information as unknown.

Preserve all existing files. Do not read previous analysis code,
prepared datasets, workflow results or Excel evidence.

Verify that all promised files exist and that checks pass before
reporting completion. Stop after this autonomous run, before any
comparison with the workflow or any further replication.
```

## Disclosure of prior context

At the start of this run the agent had read `AGENTS.md`, `plan.md`,
`data/README.md`, `pyproject.toml`, the `.python-version` file, the first three
lines of `data/raw/student-por.csv`, and directory listings of `src/` and
`results/`. No earlier analysis script, prepared dataset, workflow result,
Excel file, or `mistakes.md` was opened, and no prior numerical result was
present in the agent's context. `data/README.md` states that workflow outputs
and a prepared dataset exist; they were not used.
"""
    write_text(OUT_DIR / "04_model_calls.md", model_calls)

    # ---------------- Step 11: available models --------------------------
    banner("Step 11 - available model information")
    model_rows = [
        [RUNNING_MODEL["provider_id"], RUNNING_MODEL["model_id"], RUNNING_MODEL["model_name"],
         "catalogue lists low|high|max; variant in use unknown (not exposed to the agent)",
         RUNNING_MODEL["version"], "YES", "session metadata"],
    ]
    for prov, mid, name, released_ms, status, variants in MODEL_CATALOG_SNAPSHOT:
        released = datetime.fromtimestamp(released_ms / 1000, tz=timezone.utc).date().isoformat()
        model_rows.append([prov, mid, name, variants or "none",
                           "unknown (no version string published)",
                           "YES" if mid == RUNNING_MODEL["model_id"] else "no",
                           f"tools.opencode.models snapshot, released {released}, status {status}"])
    write_csv(OUT_DIR / "04_available_models.csv",
              ["provider_id", "model_id", "model_name", "variants", "version",
               "is_running_model", "source"],
              model_rows)

    # ---------------- Step 12: environment -------------------------------
    banner("Step 12 - environment record")
    env_lines = [
        "04_environment.txt",
        "=" * 78,
        "Generated by: src/04_autonomous_analysis.py",
        f"Generated at: {utc_now()}",
        "",
        f"python_version : {platform.python_version()}",
        f"python_build   : {platform.python_build()}",
        f"platform       : {platform.platform()}",
        f"machine        : {platform.machine()}",
        f"processor      : {platform.processor()}",
        f"cwd            : {Path.cwd()}",
        f"script_path    : {SCRIPT_PATH}",
        f"script_sha256  : {sha256_file(SCRIPT_PATH)}",
        "",
        "package versions",
        f"  pandas       : {pd.__version__}",
        f"  numpy        : {np.__version__}",
        f"  scipy        : {__import__('scipy').__version__}",
        f"  statsmodels  : {__import__('statsmodels').__version__}",
        f"  matplotlib   : {matplotlib.__version__}",
        "",
        "input",
        f"  data/raw/student-por.csv sha256 (before): {raw_sha_before}",
        f"  data/raw/student-por.csv sha256 (after) : {sha256_file(RAW_PATH)}",
        f"  unchanged: {raw_sha_before == sha256_file(RAW_PATH)}",
        "",
        "randomness",
        "  No random seed is set because the run has no stochastic step",
        "  (no bootstrap, no permutation, no jitter, no sampling).",
        "",
        "executing model",
        f"  provider_id : {RUNNING_MODEL['provider_id']}",
        f"  model_id    : {RUNNING_MODEL['model_id']}",
        f"  model_name  : {RUNNING_MODEL['model_name']}",
        f"  version     : {RUNNING_MODEL['version']}",
        "",
    ]
    write_text(OUT_DIR / "04_environment.txt", "\n".join(env_lines))

    # ---------------- Step 13: summary, then close the log ---------------
    banner("SUMMARY")
    log(f"n analysed        = {len(sample)} (0 dropped, G3=0 retained)")
    log(f"mean G3 group 1   = {s1['mean']!r} (n={s1['n']})")
    log(f"mean G3 group 0   = {s0['mean']!r} (n={s0['n']})")
    log(f"difference        = {diff!r}")
    log(f"95% CI            = [{float(ci_low)!r}, {float(ci_high)!r}]")
    log(f"Welch t, df, p    = {float(t_stat)!r}, {float(df_welch)!r}, {float(p_value)!r}")
    log(f"verdict           = {verdict_short}")
    log("closing the log file now; the completion check and the manifest are "
        "written afterwards so that the log hash recorded in the manifest is final")
    _LOG_FH.close()
    _LOG_FH = None

    # ---------------- Step 14: completion check and manifest -------------
    banner("Step 14 - completion check and output manifest (stdout only)")
    promised = [
        ("results/autonomous/04_run.log", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_environment.txt", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_available_models.csv", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_model_calls.md", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_validation_checks.txt", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_sample_flow.csv", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_group_descriptives.csv", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_welch_test.csv", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_internal_consistency_check.csv", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_figure_g3_by_parent_tertiary.png", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_implementation_choices.md", "src/04_autonomous_analysis.py"),
        ("results/autonomous/04_interpretation.md", "src/04_autonomous_analysis.py"),
        ("data/derived/autonomous/student_por_analysis_sample.csv", "src/04_autonomous_analysis.py"),
    ]

    verified = []
    missing = []
    for rel, producer in promised:
        p = ROOT / rel
        exists = p.exists()
        size = p.stat().st_size if exists else 0
        digest = sha256_file(p) if exists else ""
        verified.append((rel, exists, size, digest, producer))
        if not exists or size == 0:
            missing.append(rel)
            log(f"MISSING or EMPTY promised output: {rel}", level="ERROR")
        else:
            log(f"verified {rel} ({size} bytes)")

    raw_unchanged = sha256_file(RAW_PATH) == raw_sha_before
    completion = [
        "04_completion_check.txt",
        "=" * 78,
        "Generated by: src/04_autonomous_analysis.py",
        f"Generated at: {utc_now()}",
        "",
        "Purpose: confirm that every promised output exists and is non-empty.",
        "This file is written after the run log was closed, so the sizes and",
        "hashes recorded in 04_output_manifest.csv are final.",
        "",
        f"Promised outputs          : {len(promised)}",
        f"Present and non-empty     : {len(promised) - len(missing)}",
        f"Missing or empty          : {len(missing)}"
        + (f" -> {missing}" if missing else " -> none"),
        f"Validation FAIL checks    : {len(fails)}",
        f"Internal consistency agree: {all_agree}",
        f"Raw file unchanged        : {raw_unchanged}",
        "",
        "path,exists,bytes,sha256",
    ]
    for rel, exists, size, digest, _ in verified:
        completion.append(f"{rel},{'YES' if exists else 'NO'},{size},{digest}")
    completion.append("")
    completion.append("04_output_manifest.csv is the last file written and is not listed")
    completion.append("inside itself; its presence is checked on stdout by the script.")
    write_text(OUT_DIR / "04_completion_check.txt", "\n".join(completion))

    manifest_rows = [[rel, "YES" if exists else "NO", size, digest, producer, utc_now()]
                     for rel, exists, size, digest, producer in verified]
    cc_path = OUT_DIR / "04_completion_check.txt"
    manifest_rows.append(["results/autonomous/04_completion_check.txt", "YES",
                          cc_path.stat().st_size, sha256_file(cc_path),
                          "src/04_autonomous_analysis.py", utc_now()])
    manifest_rows.append(["results/autonomous/04_output_manifest.csv", "YES", "", "",
                          "src/04_autonomous_analysis.py",
                          "self-referential: written last, own hash not recorded"])
    write_csv(OUT_DIR / "04_output_manifest.csv",
              ["path", "exists", "bytes", "sha256", "generated_by", "checked_utc"],
              manifest_rows)

    manifest_path = OUT_DIR / "04_output_manifest.csv"
    manifest_ok = manifest_path.exists() and manifest_path.stat().st_size > 0
    ok = (not missing) and all_agree and manifest_ok and raw_unchanged
    log(f"manifest written and non-empty: {manifest_ok}")
    log(f"promised files verified: {len(promised) - len(missing)}/{len(promised)}")
    log(f"internal consistency check passed: {all_agree}")
    log(f"validation checks failed: {len(fails)}")
    log(f"raw file unchanged: {raw_unchanged}")
    log(f"RUN COMPLETE: {'SUCCESS' if ok else 'PROBLEMS FOUND'}", level="INFO" if ok else "ERROR")
    return 0 if ok else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        log("UNHANDLED EXCEPTION", level="ERROR")
        log(traceback.format_exc(), level="ERROR")
        if _LOG_FH is not None:
            _LOG_FH.close()
        raise
