"""Step 2 (workflow): Welch two-sample analysis of G3 by parent_tertiary.

Input : data/derived/workflow/student_por_prepared.csv (approved sample;
        G3 == 0 rows retained — the sample is NOT re-filtered).
Method: per plan.md — group sizes, means, sample SDs (ddof = 1);
        difference = mean(group 1) - mean(group 0); Welch's two-sample
        t-test; two-sided 95% CI for the mean difference (unequal
        variances). Manual Welch calculation cross-checked against
        scipy.stats.ttest_ind(equal_var=False).

Outputs:
  results/workflow/02_group_summary.csv
  results/workflow/02_welch_test.csv
  results/workflow/02_group_means_figure.png
  results/workflow/02_welch_log.txt   (run log; addition flagged to user)

No LLM calls are made by this script. Full precision is retained in all
calculations; rounding is applied only for display. The run log is written
explicitly as UTF-8, including when execution fails.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import scipy.stats as st

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "derived" / "workflow" / "student_por_prepared.csv"
RESULTS_WF = ROOT / "results" / "workflow"
SUMMARY_CSV = RESULTS_WF / "02_group_summary.csv"
TEST_CSV = RESULTS_WF / "02_welch_test.csv"
FIGURE_PNG = RESULTS_WF / "02_group_means_figure.png"
LOG_TXT = RESULTS_WF / "02_welch_log.txt"

SEED = 42
np.random.seed(SEED)

CONF = 0.95

log_lines: list[str] = []


def log(msg: str = "") -> None:
    print(msg)
    log_lines.append(msg)


def save_log() -> None:
    """Write the accumulated log explicitly as UTF-8 (safe to call on failure)."""
    RESULTS_WF.mkdir(parents=True, exist_ok=True)
    LOG_TXT.write_text("\n".join(log_lines) + "\n", encoding="utf-8")


def main() -> None:
    log("# Step 2 log — 02_welch_g3.py")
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
    # Load prepared dataset — approved sample, nothing dropped
    # ------------------------------------------------------------------
    df = pd.read_csv(INPUT, sep=";")
    n_rows = len(df)
    log("## Sample (no filters, no merges, no drops applied)")
    log(f"- {INPUT.relative_to(ROOT)}: {n_rows} rows x {df.shape[1]} columns")
    log("- G3 == 0 rows retained per plan.md (no exclusions).")
    pt_counts = df["parent_tertiary"].value_counts().sort_index()
    log(f"- parent_tertiary counts: 0 -> {pt_counts.get(0, 0)}, "
        f"1 -> {pt_counts.get(1, 0)}, sum -> {int(pt_counts.sum())}")
    n_g3_zero = int((df["G3"] == 0).sum())
    log(f"- rows with G3 == 0 present in analysis sample: {n_g3_zero}")
    log("")

    g1 = df.loc[df["parent_tertiary"] == 1, "G3"].astype(float)
    g0 = df.loc[df["parent_tertiary"] == 0, "G3"].astype(float)
    n1, n0 = len(g1), len(g0)

    # ------------------------------------------------------------------
    # Group summary — full precision; computed from data
    # ------------------------------------------------------------------
    m1, m0 = g1.mean(), g0.mean()
    s1, s0 = g1.std(ddof=1), g0.std(ddof=1)
    mean_diff = m1 - m0  # direction per plan.md: group 1 minus group 0

    log("## Group summary (computed from data)")
    log(f"- parent_tertiary = 1: n={n1}, mean={m1!r}, sample SD (ddof=1)={s1!r}")
    log(f"- parent_tertiary = 0: n={n0}, mean={m0!r}, sample SD (ddof=1)={s0!r}")
    log(f"- mean difference (1 - 0) = {mean_diff!r}")
    log("")

    summary = pd.DataFrame([
        {"group": "parent_tertiary=1", "n": n1, "mean_G3": m1, "std_sample": s1},
        {"group": "parent_tertiary=0", "n": n0, "mean_G3": m0, "std_sample": s0},
        {"group": "difference_1_minus_0", "n": n1 + n0, "mean_G3": mean_diff,
         "std_sample": np.nan},
    ])
    log("(display rounding, 3 dp: n1={0}, m1={1}, s1={2}, n0={3}, m0={4}, s0={5}, "
        "diff={6})".format(n1, round(m1, 3), round(s1, 3), n0, round(m0, 3),
                           round(s0, 3), round(mean_diff, 3)))
    log("")

    # ------------------------------------------------------------------
    # Welch test — manual calculation
    # ------------------------------------------------------------------
    a = s1 ** 2 / n1          # variance of group-1 mean
    b = s0 ** 2 / n0          # variance of group-0 mean
    se = np.sqrt(a + b)
    t_stat = mean_diff / se
    df_welch = (a + b) ** 2 / (a ** 2 / (n1 - 1) + b ** 2 / (n0 - 1))
    p_two_sided = 2.0 * st.t.sf(abs(t_stat), df=df_welch)
    t_crit = st.t.ppf(1 - (1 - CONF) / 2, df=df_welch)
    ci_low = mean_diff - t_crit * se
    ci_high = mean_diff + t_crit * se

    log("## Welch test — manual calculation")
    log(f"- standard error of the difference: {se!r}")
    log(f"- t statistic: {t_stat!r}")
    log(f"- Welch degrees of freedom: {df_welch!r}")
    log(f"- two-sided p-value: {p_two_sided!r}")
    log(f"- two-sided {int(CONF*100)}% CI for the mean difference (1 - 0): "
        f"[{ci_low!r}, {ci_high!r}] (t critical value {t_crit!r})")
    log("")

    # ------------------------------------------------------------------
    # Cross-check against library routine
    # ------------------------------------------------------------------
    res = st.ttest_ind(g1, g0, equal_var=False, alternative="two-sided")
    lib_t, lib_p = float(res.statistic), float(res.pvalue)
    lib_ci = res.confidence_interval(confidence_level=CONF)
    lib_low, lib_high = float(lib_ci.low), float(lib_ci.high)

    tol = 1e-9
    checks = {
        "t_statistic": np.isclose(t_stat, lib_t, rtol=0, atol=tol),
        "p_value": np.isclose(p_two_sided, lib_p, rtol=0, atol=tol),
        "ci_low": np.isclose(ci_low, lib_low, rtol=0, atol=tol),
        "ci_high": np.isclose(ci_high, lib_high, rtol=0, atol=tol),
    }
    log("## Cross-check: manual Welch vs scipy.stats.ttest_ind(equal_var=False)")
    log(f"- library t statistic: {lib_t!r} | match: {checks['t_statistic']}")
    log(f"- library two-sided p-value: {lib_p!r} | match: {checks['p_value']}")
    log(f"- library {int(CONF*100)}% CI: [{lib_low!r}, {lib_high!r}] "
        f"| match low: {checks['ci_low']}, match high: {checks['ci_high']}")
    all_match = all(checks.values())
    log(f"- overall cross-check: {'PASS (agreement to <= 1e-9)' if all_match else 'FAIL'}")
    log("")
    if not all_match:
        log("CROSS-CHECK FAILURE: manual Welch calculation does not agree with "
            "the library routine; stopping with non-zero exit status.")
        save_log()
        raise SystemExit(1)

    # Write the group summary only after a successful cross-check, so a failed
    # cross-check leaves the failure log as the only saved output.
    summary.to_csv(SUMMARY_CSV, index=False, encoding="utf-8")
    log(f"- full-precision summary written to: {SUMMARY_CSV.relative_to(ROOT)}")
    log("")

    test_out = pd.DataFrame({
        "quantity": ["mean_difference", "std_error", "t_statistic", "df_welch",
                     "p_value_two_sided", "t_critical", "ci95_low", "ci95_high",
                     "library_t_statistic", "library_p_value",
                     "library_ci95_low", "library_ci95_high"],
        "value": [mean_diff, se, t_stat, df_welch, p_two_sided, t_crit,
                  ci_low, ci_high, lib_t, lib_p, lib_low, lib_high],
    })
    test_out.to_csv(TEST_CSV, index=False, encoding="utf-8")
    log(f"- full-precision test results written to: {TEST_CSV.relative_to(ROOT)}")
    log("")

    # ------------------------------------------------------------------
    # Figure — individual group CIs vs the Welch CI for the difference
    # ------------------------------------------------------------------
    ci_g1_half = float(st.t.ppf(0.975, df=n1 - 1) * s1 / np.sqrt(n1))
    ci_g0_half = float(st.t.ppf(0.975, df=n0 - 1) * s0 / np.sqrt(n0))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.6))

    ax1.errorbar([0, 1], [m0, m1], yerr=[ci_g0_half, ci_g1_half],
                 fmt="o", capsize=5, color="#1f77b4")
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels([f"parent_tertiary=0\n(n={n0})",
                         f"parent_tertiary=1\n(n={n1})"])
    ax1.set_ylabel("G3 (final Portuguese grade, 0-20)")
    ax1.set_title("Individual group means\nwith 95% CIs for each group mean")
    ax1.set_xlim(-0.6, 1.6)
    ax1.grid(alpha=0.3, axis="y")

    ax2.errorbar([0], [mean_diff], yerr=[[mean_diff - ci_low], [ci_high - mean_diff]],
                 fmt="o", capsize=5, color="#d62728")
    ax2.axhline(0, color="black", linewidth=1, linestyle="--")
    ax2.set_xticks([0])
    ax2.set_xticklabels([f"difference (1 - 0)\nWelch, df={df_welch:.1f}"])
    ax2.set_ylabel("Difference in mean G3 (grade points)")
    ax2.set_title("Welch two-sided 95% CI\nfor the mean difference")
    ax2.set_xlim(-0.6, 0.6)
    ax2.grid(alpha=0.3, axis="y")

    fig.suptitle(
        "G3 by parent_tertiary (Portuguese dataset, n=649, G3=0 rows retained)\n"
        "Left panels: 95% CIs for individual group means. Right: 95% CI for their difference.\n"
        "Interval overlap must not be used to assess significance.",
        fontsize=9)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(FIGURE_PNG, dpi=150)
    plt.close(fig)
    log(f"- figure written to: {FIGURE_PNG.relative_to(ROOT)}")
    log("- figure distinguishes individual-group-mean CIs (left) from the "
        "Welch CI for the difference (right); no significance assessment "
        "by interval overlap.")
    log("")
    log("## Files produced")
    log(f"- {SUMMARY_CSV.relative_to(ROOT)}")
    log(f"- {TEST_CSV.relative_to(ROOT)}")
    log(f"- {FIGURE_PNG.relative_to(ROOT)}")
    log(f"- {LOG_TXT.relative_to(ROOT)}")
    log("")
    log(f"# run finished: {datetime.now().isoformat(timespec='seconds')} — "
        f"cross-check {'PASSED' if all_match else 'FAILED'}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        save_log()
        raise
    except Exception as exc:  # unexpected failure: still preserve the log
        log(f"UNEXPECTED FAILURE: {exc!r}")
        save_log()
        raise
    else:
        save_log()
