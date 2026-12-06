#!/usr/bin/env python3
"""
run_correction_tests.py
=======================
Regression tests for the two defects found by external review on 2026-11-26:

  Defect 1  validate() labelled G3 "integral" without testing integrality,
            so a fractional grade (10.5) passed validation and was truncated
            by astype(int) later.
  Defect 2  The interpretation unconditionally claimed "All quantities agree"
            and was written before the final failure exit, so a failed run
            could be presented as a successful one.

Each case runs the real script in its own temporary directory:

  T1  valid dataset                 -> must reproduce the verified numbers
  T2  copy with G3 = 10.5           -> must stop at validation, exit 1
  T3  forced consistency mismatch   -> must stop before figure/interpretation,
                                       save failure evidence, exit 4

Evidence (console output, produced files, exit codes) is copied to
results/autonomous_tests/<case>/ and summarised in SUMMARY.md.

The test does not modify the project, data/raw/, or any existing evidence.

Run:  .venv\\Scripts\\python.exe results\\autonomous_tests\\run_correction_tests.py
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = ROOT / "src" / "04_autonomous_analysis.py"
RAW = ROOT / "data" / "raw" / "student-por.csv"
PROJECT_OUT = ROOT / "results" / "autonomous"
EVID = HERE

PROMISED = [
    "04_run.log",
    "04_environment.txt",
    "04_available_models.csv",
    "04_model_calls.md",
    "04_validation_checks.txt",
    "04_sample_flow.csv",
    "04_group_descriptives.csv",
    "04_welch_test.csv",
    "04_internal_consistency_check.csv",
    "04_figure_g3_by_parent_tertiary.png",
    "04_implementation_choices.md",
    "04_interpretation.md",
    "04_completion_check.txt",
]

NUMERIC_FILES = [
    "04_group_descriptives.csv",
    "04_welch_test.csv",
    "04_internal_consistency_check.csv",
    "04_sample_flow.csv",
    "04_available_models.csv",
]

results: list[dict] = []


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_fractional(raw: bytes) -> bytes:
    """Return a copy of the CSV with exactly one G3 changed from 10 to 10.5."""
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8").split(nl)
    changed = 0
    out = []
    for i, line in enumerate(lines):
        if i == 0 or not line.strip():
            out.append(line)
            continue
        parts = line.split(";")
        if changed == 0 and parts[-1] == "10":
            parts[-1] = "10.5"
            changed += 1
            print(f"  [setup] changed G3 of data record {i} to 10.5")
        out.append(";".join(parts))
    if changed != 1:
        raise RuntimeError(f"expected exactly one G3=10 row, changed {changed}")
    return nl.join(out).encode("utf-8")


def build_tree(tmp: Path, raw_bytes: bytes) -> None:
    (tmp / "src").mkdir(parents=True)
    shutil.copy2(SCRIPT, tmp / "src" / SCRIPT.name)
    (tmp / "data" / "raw").mkdir(parents=True)
    (tmp / "data" / "raw" / "student-por.csv").write_bytes(raw_bytes)


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def snapshot(tmp: Path, case_dir: Path) -> None:
    for sub in ("results/autonomous", "data/derived/autonomous"):
        src = tmp / sub
        if not src.exists():
            continue
        dst = case_dir / sub
        dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.iterdir()):
            if f.is_file():
                shutil.copy2(f, dst / f.name)


def record(case: str, checks: list[tuple[str, bool, str]], tmp: Path,
           proc: subprocess.CompletedProcess, extra: dict) -> None:
    case_dir = EVID / case
    case_dir.mkdir(parents=True, exist_ok=True)
    snapshot(tmp, case_dir)
    (case_dir / "console.txt").write_text(
        f"command: {' '.join(proc.args)}\n"
        f"cwd: {tmp}\n"
        f"exit_code: {proc.returncode}\n"
        f"captured_utc: {now()}\n"
        + "=" * 78 + "\nSTDOUT/STDERR\n" + "=" * 78 + "\n"
        + proc.stdout + ("\n[STDERR]\n" + proc.stderr if proc.stderr.strip() else ""),
        encoding="utf-8")
    lines = [f"{case}", "=" * 78, f"temp_dir: {tmp}", f"exit_code: {proc.returncode}",
             f"script_sha256: {sha(SCRIPT)}", ""]
    for name, ok, detail in checks:
        lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    lines.append("")
    lines.append("extra:")
    for k, v in extra.items():
        lines.append(f"  {k} = {v}")
    (case_dir / "checks.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    all_ok = all(ok for _, ok, _ in checks)
    results.append({"case": case, "tmp": str(tmp), "exit": proc.returncode,
                    "ok": all_ok, "checks": checks, "extra": extra})
    print(f"  -> {'PASS' if all_ok else 'FAIL'} ({len(checks)} checks)")
    for name, ok, detail in checks:
        if not ok:
            print(f"     FAILED: {name}: {detail}")


# --------------------------------------------------------------------------
# T1 - valid dataset
# --------------------------------------------------------------------------
def case_t1() -> None:
    print("\n[T1] valid dataset")
    tmp = Path(tempfile.mkdtemp(prefix="t04_valid_"))
    build_tree(tmp, RAW.read_bytes())
    proc = run([sys.executable, str(tmp / "src" / SCRIPT.name)], tmp)
    out = tmp / "results" / "autonomous"

    checks = [("exit code 0", proc.returncode == 0, f"got {proc.returncode}")]
    for name in PROMISED:
        p = out / name
        checks.append((f"promised file {name}",
                       p.exists() and p.stat().st_size > 0,
                       f"exists={p.exists()}"))
    for name in NUMERIC_FILES:
        a, b = out / name, PROJECT_OUT / name
        checks.append((f"{name} identical to verified project output",
                       a.exists() and b.exists() and sha(a) == sha(b),
                       f"test={sha(a)[:16] if a.exists() else 'missing'} "
                       f"project={sha(b)[:16] if b.exists() else 'missing'}"))
    interp_path = out / "04_interpretation.md"
    interp = interp_path.read_text(encoding="utf-8") if interp_path.exists() else ""
    for token in ("12.9567", "11.4104", "+1.5463", "5.7868", "397.7811",
                  "[1.0210, 2.0716]", "supports the predicted positive association"):
        checks.append((f"interpretation contains {token}", token in interp, ""))

    record("T1_valid", checks, tmp, proc,
           {"note": "numbers compared byte-wise with results/autonomous"})


# --------------------------------------------------------------------------
# T2 - fractional G3
# --------------------------------------------------------------------------
def case_t2() -> None:
    print("\n[T2] fractional G3 (10.5)")
    tmp = Path(tempfile.mkdtemp(prefix="t04_fractional_"))
    raw = make_fractional(RAW.read_bytes())
    build_tree(tmp, raw)
    proc = run([sys.executable, str(tmp / "src" / SCRIPT.name)], tmp)
    out = tmp / "results" / "autonomous"
    val = out / "04_validation_checks.txt"
    vtxt = val.read_text(encoding="utf-8") if val.exists() else ""
    log = (out / "04_run.log").read_text(encoding="utf-8")

    checks = [
        ("exit code 1", proc.returncode == 1, f"got {proc.returncode}"),
        ("validation report written", val.exists(), ""),
        ("V05 FAIL recorded", "[FAIL] V05" in vtxt, ""),
        ("fractional value 10.5 reported", "10.5" in vtxt, ""),
        ("no derived dataset written",
         not (tmp / "data" / "derived" / "autonomous" /
              "student_por_analysis_sample.csv").exists(), ""),
        ("no welch output", not (out / "04_welch_test.csv").exists(), ""),
        ("no figure", not (out / "04_figure_g3_by_parent_tertiary.png").exists(), ""),
        ("no interpretation", not (out / "04_interpretation.md").exists(), ""),
        ("no manifest", not (out / "04_output_manifest.csv").exists(), ""),
        ("log records validation failure", "VALIDATION FAILED" in log, ""),
        ("no truncation message", "truncat" not in log.lower(), ""),
    ]
    record("T2_fractional_G3", checks, tmp, proc,
           {"mutation": "one G3 changed from 10 to 10.5"})
    if (EVID / "T2_fractional_G3").exists():
        shutil.copy2(tmp / "data" / "raw" / "student-por.csv",
                     EVID / "T2_fractional_G3" / "student-por_fractional.csv")


# --------------------------------------------------------------------------
# T3 - forced internal consistency failure
# --------------------------------------------------------------------------
def case_t3() -> None:
    print("\n[T3] forced internal consistency failure")
    tmp = Path(tempfile.mkdtemp(prefix="t04_consistency_"))
    build_tree(tmp, RAW.read_bytes())
    wrapper = tmp / "run_t3.py"
    wrapper.write_text(
        "import importlib.util, sys\n"
        "from pathlib import Path\n"
        "src = Path(__file__).resolve().parent / 'src' / '04_autonomous_analysis.py'\n"
        "spec = importlib.util.spec_from_file_location('a04', src)\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "sys.modules['a04'] = mod\n"
        "spec.loader.exec_module(mod)\n"
        "orig = mod.welch_from_scratch\n"
        "def fake(x1, x0):\n"
        "    r = orig(x1, x0)\n"
        "    r['mean1'] = r['mean1'] + 0.5\n"
        "    return r\n"
        "mod.welch_from_scratch = fake\n"
        "sys.exit(mod.main())\n",
        encoding="utf-8")
    proc = run([sys.executable, str(wrapper)], tmp)
    out = tmp / "results" / "autonomous"
    fail = out / "04_consistency_failure.txt"
    ftxt = fail.read_text(encoding="utf-8") if fail.exists() else ""
    cons = out / "04_internal_consistency_check.csv"
    ctxt = cons.read_text(encoding="utf-8") if cons.exists() else ""
    log = (out / "04_run.log").read_text(encoding="utf-8")

    checks = [
        ("exit code 4", proc.returncode == 4, f"got {proc.returncode}"),
        ("failure evidence written", fail.exists(), ""),
        ("failure file says FAILED", "RESULT: internal consistency check FAILED" in ftxt, ""),
        ("failure file names the quantity", "mean_G3_parent_tertiary_1" in ftxt, ""),
        ("consistency CSV kept as evidence", cons.exists(), ""),
        ("consistency CSV has a NO row", ",NO," in ctxt, ""),
        ("no figure", not (out / "04_figure_g3_by_parent_tertiary.png").exists(), ""),
        ("no interpretation", not (out / "04_interpretation.md").exists(), ""),
        ("no completion check", not (out / "04_completion_check.txt").exists(), ""),
        ("no manifest", not (out / "04_output_manifest.csv").exists(), ""),
        ("log records run failure", "RUN FAILED" in log, ""),
    ]
    record("T3_consistency_failure", checks, tmp, proc,
           {"fault_injection": "welch_from_scratch mean1 shifted by +0.5 in the check path only"})


# --------------------------------------------------------------------------
def main() -> int:
    print(f"project root : {ROOT}")
    print(f"script       : {SCRIPT}")
    print(f"script sha256: {sha(SCRIPT)}")
    print(f"raw sha256   : {sha(RAW)}")
    print(f"evidence dir : {EVID}")

    case_t1()
    case_t2()
    case_t3()

    ok = all(r["ok"] for r in results)
    lines = [
        "# Correction test summary",
        "",
        f"Generated: {now()}",
        f"Script under test: `src/04_autonomous_analysis.py` (sha256 `{sha(SCRIPT)}`)",
        f"Raw input: `data/raw/student-por.csv` (sha256 `{sha(RAW)}`)",
        "",
        "| Case | Temp directory | Exit code | Result |",
        "|---|---|---|---|",
    ]
    for r in results:
        lines.append(f"| {r['case']} | `{r['tmp']}` | {r['exit']} | "
                     f"{'PASS' if r['ok'] else 'FAIL'} |")
    lines += ["", "## Checks", ""]
    for r in results:
        lines.append(f"### {r['case']}")
        for name, good, detail in r["checks"]:
            lines.append(f"- [{'PASS' if good else 'FAIL'}] {name}"
                         + (f" — {detail}" if detail else ""))
        for k, v in r["extra"].items():
            lines.append(f"- note: {k} = {v}")
        lines.append("")
    lines.append(f"Overall: {'PASS' if ok else 'FAIL'}")
    (EVID / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n" + "=" * 78)
    print(f"OVERALL: {'PASS' if ok else 'FAIL'}")
    print(f"summary: {EVID / 'SUMMARY.md'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
