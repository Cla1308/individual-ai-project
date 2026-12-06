"""Step 1 (workflow): reproducible inspection + data preparation.

Reads data/raw/student-por.csv (READ-ONLY), regenerates the inspection
statistics, validates Medu / Fedu / G3, then (only after successful
validation) creates parent_tertiary exactly as defined in plan.md and
writes the prepared dataset.

Outputs:
  results/workflow/01_inspection_stats.csv
  results/workflow/01_validation_checks.txt
  data/derived/workflow/student_por_prepared.csv

No LLM calls are made by this script. Full precision is retained in all
calculations; rounding is applied only for display.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import scipy

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "student-por.csv"
RESULTS_WF = ROOT / "results" / "workflow"
DERIVED_WF = ROOT / "data" / "derived" / "workflow"
STATS_CSV = RESULTS_WF / "01_inspection_stats.csv"
LOG_TXT = RESULTS_WF / "01_validation_checks.txt"
PREPARED_CSV = DERIVED_WF / "student_por_prepared.csv"

# Fixed random seed per AGENTS.md (no randomness is used; set for completeness).
SEED = 42
np.random.seed(SEED)

# Expected reference values to CHECK against (not results; the values used
# below are computed from the actual input file).
EXPECTED_ROWS = 649
EXPECTED_G3_ZERO = 15

STAT_COLUMNS = ["G3", "Medu", "Fedu", "studytime", "absences"]

log_lines: list[str] = []


def log(msg: str = "") -> None:
    print(msg)
    log_lines.append(msg)


def fail(msg: str) -> None:
    log(f"VALIDATION FAILURE: {msg}")
    save_log()
    log("Script stopped before any recoding, exclusion or file preparation.")
    sys.exit(1)


def save_log() -> None:
    """Write the accumulated log explicitly as UTF-8 (safe to call on failure)."""
    RESULTS_WF.mkdir(parents=True, exist_ok=True)
    LOG_TXT.write_text("\n".join(log_lines) + "\n", encoding="utf-8")


def main() -> None:
    log("# Step 1 validation log — 01_inspect_prepare.py")
    log(f"# run started: {datetime.now().isoformat(timespec='seconds')}")
    log(f"# random seed: {SEED} (fixed per AGENTS.md; no randomness used)")
    log(f"# pandas {pd.__version__} | numpy {np.__version__} | scipy {scipy.__version__}")
    log(f"# python {sys.version.split()[0]}")
    log("")

    log("## Model information")
    log("- Producing agent: OpenCode agent (interactive coding session).")
    log("- Agent model name reported by the harness: GLM-5.3-Flash Free (provider: opencode).")
    log("- Agent runtime/build version: unknown (not exposed to the agent).")
    log("- This Python script itself makes NO LLM calls (no model API calls, no API keys used).")
    log("- Model/version information for the script itself: unknown / not applicable.")
    log("")

    # ------------------------------------------------------------------
    # Load raw data (read-only)
    # ------------------------------------------------------------------
    df = pd.read_csv(RAW, sep=";")
    n_rows_raw, n_cols_raw = df.shape
    log("## Input file")
    log(f"- data/raw/student-por.csv: {n_rows_raw} rows x {n_cols_raw} columns (computed from file)")
    log(f"- check vs expected reference value of {EXPECTED_ROWS} rows: "
        f"{'PASS' if n_rows_raw == EXPECTED_ROWS else 'FAIL'}")
    if n_rows_raw != EXPECTED_ROWS:
        fail(f"row count {n_rows_raw} does not match expected reference {EXPECTED_ROWS}")
    log("")

    log("## Missing values, whole file (aggregate counts)")
    na = df.isna().sum()
    total_na = int(na.sum())
    log(f"- total NA cells: {total_na}")
    bad_na = na[na > 0]
    log(f"- columns with NA > 0: {'none' if bad_na.empty else bad_na.to_dict()}")
    log("")

    log("## Dtypes (all 33 columns)")
    for col, dtype in df.dtypes.items():
        log(f"- {col}: {dtype}")
    log("")

    # ------------------------------------------------------------------
    # Validation of Medu, Fedu, G3 — BEFORE any recoding
    # ------------------------------------------------------------------
    log("## Validation of Medu, Fedu, G3")
    validation_ok = True

    for col, allowed, desc in (
        ("Medu", set(range(0, 5)), "documented codes 0-4"),
        ("Fedu", set(range(0, 5)), "documented codes 0-4"),
    ):
        s = df[col]
        n_missing = int(s.isna().sum())
        # Check original values: int(3.5) would hide an invalid code as 3.
        observed = sorted(s.dropna().unique().tolist(), key=str)
        unexpected = sorted(s[s.notna() & ~s.isin(allowed)].unique().tolist(), key=str)
        log(f"- {col}: missing={n_missing}, observed codes={observed}, "
            f"allowed={sorted(allowed)} ({desc})")
        if n_missing > 0 or unexpected:
            validation_ok = False
            log(f"  UNEXPECTED: {col} has missing or unexpected values: "
                f"missing={n_missing}, unexpected={unexpected}")

    g3 = df["G3"]
    g3_missing = int(g3.isna().sum())
    g3_obs = sorted(int(v) for v in g3.dropna().unique())
    g3_out_of_range = sorted(v for v in g3_obs if not 0 <= v <= 20)
    g3_noninteger = int((g3.dropna() != g3.dropna().astype(int)).sum())
    n_g3_zero = int((g3 == 0).sum())
    log(f"- G3: missing={g3_missing}, observed values={g3_obs}")
    log(f"- G3: out-of-range (documented scale 0-20)={g3_out_of_range}, "
        f"non-integer={g3_noninteger}")
    log(f"- G3: rows with G3 == 0: {n_g3_zero} (computed from file) "
        f"— check vs expected reference {EXPECTED_G3_ZERO}: "
        f"{'PASS' if n_g3_zero == EXPECTED_G3_ZERO else 'FAIL'}")
    if g3_missing > 0 or g3_out_of_range or g3_noninteger > 0:
        validation_ok = False
        log("  UNEXPECTED: G3 has missing, non-integer or out-of-range values")
    if n_g3_zero != EXPECTED_G3_ZERO:
        validation_ok = False
        log(f"  UNEXPECTED: G3 == 0 count {n_g3_zero} != expected reference {EXPECTED_G3_ZERO}")
    log("")

    if not validation_ok:
        fail("missing or unexpected values detected in Medu, Fedu or G3")

    # ------------------------------------------------------------------
    # Descriptive statistics (computed from the file; full precision)
    # ------------------------------------------------------------------
    log("## Descriptive statistics (n, mean, sample SD ddof=1, min, quartiles, max)")
    stats_rows = []
    for col in STAT_COLUMNS:
        s = df[col].astype(float)
        stats_rows.append({
            "variable": col,
            "n": int(s.count()),
            "n_missing": int(s.isna().sum()),
            "mean": s.mean(),
            "std_sample": s.std(ddof=1),
            "min": s.min(),
            "q25": s.quantile(0.25),
            "median": s.quantile(0.50),
            "q75": s.quantile(0.75),
            "max": s.max(),
        })
        log(f"- {col}: n={stats_rows[-1]['n']}, mean={stats_rows[-1]['mean']!r}, "
            f"std_sample={stats_rows[-1]['std_sample']!r}, "
            f"min={stats_rows[-1]['min']!r}, max={stats_rows[-1]['max']!r}")
    stats = pd.DataFrame(stats_rows)
    RESULTS_WF.mkdir(parents=True, exist_ok=True)
    stats.to_csv(STATS_CSV, index=False, encoding="utf-8")
    log(f"- full-precision statistics written to: {STATS_CSV.relative_to(ROOT)}")
    log("(display rounding, 3 dp: " +
        ", ".join(f"{r['variable']}: mean={round(r['mean'], 3)}, "
                  f"sd={round(r['std_sample'], 3)}" for r in stats_rows) + ")")
    log("")

    # ------------------------------------------------------------------
    # Create parent_tertiary — only after successful validation
    # ------------------------------------------------------------------
    log("## Creation of parent_tertiary (after successful validation)")
    log("- Definition per plan.md: 1 if Medu == 4 OR Fedu == 4, else 0. No recoding "
        "of Medu/Fedu and no exclusions applied.")
    medu4 = df["Medu"] == 4
    fedu4 = df["Fedu"] == 4
    df["parent_tertiary"] = (medu4 | fedu4).astype(int)
    counts = df["parent_tertiary"].value_counts().sort_index()
    log(f"- parent_tertiary counts (aggregate): 0 -> {counts.get(0, 0)}, "
        f"1 -> {counts.get(1, 0)}, sum -> {int(counts.sum())}")
    log(f"- rows with Medu == 4: {int(medu4.sum())}; rows with Fedu == 4: {int(fedu4.sum())}; "
        f"rows with both: {int((medu4 & fedu4).sum())}")
    log("")

    # ------------------------------------------------------------------
    # Row-count reconciliation and prepared file
    # ------------------------------------------------------------------
    log("## Row-count reconciliation")
    log(f"- rows after original read: {n_rows_raw}")
    log("- filters applied: none; merges applied: none; drops applied: none "
        "(no row counts changed; reason: plan.md retains G3 == 0 and no exclusions)")
    log(f"- rows at write time: {len(df)} "
        f"({'PASS: unchanged' if len(df) == n_rows_raw else 'FAIL: changed'})")
    if len(df) != n_rows_raw:
        fail("row count changed during preparation")

    DERIVED_WF.mkdir(parents=True, exist_ok=True)
    df.to_csv(PREPARED_CSV, index=False, sep=";", encoding="utf-8")

    back = pd.read_csv(PREPARED_CSV, sep=";")
    log(f"- re-read {PREPARED_CSV.relative_to(ROOT)}: {back.shape[0]} rows x {back.shape[1]} columns")
    match = (
        back.shape[0] == n_rows_raw
        and (back["parent_tertiary"] == df["parent_tertiary"]).all()
    )
    log(f"- reconciliation vs original row count and derived values: "
        f"{'PASS' if match else 'FAIL'}")
    if not match:
        fail("prepared file does not reconcile with the original")
    log("")
    log("## Files produced")
    log(f"- {STATS_CSV.relative_to(ROOT)}")
    log(f"- {LOG_TXT.relative_to(ROOT)}")
    log(f"- {PREPARED_CSV.relative_to(ROOT)}")
    log("")
    log(f"# run finished: {datetime.now().isoformat(timespec='seconds')} — all checks PASSED")
    save_log()


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        save_log()
        raise
    except Exception as exc:
        log(f"UNEXPECTED FAILURE: {exc!r}")
        save_log()
        raise
