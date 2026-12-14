"""Consistency checks between raw data, processed summary, paper macros and figures.

Run with `python tests/test_reproducibility.py` (used by run_all.py) or `pytest tests/`.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "test_run.jsonl"
SUMMARY = ROOT / "data" / "processed" / "metrics_summary.csv"
NUMBERS = ROOT / "paper" / "numbers.tex"


def _paper_numbers():
    text = NUMBERS.read_text(encoding="utf-8")
    return dict(re.findall(r"\\newcommand\{\\num(\w+)\}\{([^}]*)\}", text))


def _evaluation_pairs():
    rows = [json.loads(line) for line in RAW.read_text(encoding="utf-8").splitlines() if line.strip()]
    df = pd.DataFrame(rows)
    df = df[df["run_type"] == "evaluation"]
    base = df[df.interface == "baseline"].set_index("user_id").sort_index()
    impr = df[df.interface == "improved"].set_index("user_id").sort_index()
    return base, impr


def test_design_is_fully_paired():
    base, impr = _evaluation_pairs()
    assert list(base.index) == list(impr.index)
    assert len(base) >= 2


def test_processed_summary_matches_paper_tables():
    num = _paper_numbers()
    s = pd.read_csv(SUMMARY).set_index("interface")
    assert round(s.loc["baseline", "mean_task_time_seconds"], 1) == float(num["BaseMean"])
    assert round(s.loc["improved", "mean_task_time_seconds"], 1) == float(num["ImprMean"])
    assert round(100 * s.loc["baseline", "task_success_rate"], 1) == float(num["BaseSucc"])
    assert round(100 * s.loc["improved", "task_success_rate"], 1) == float(num["ImprSucc"])
    assert round(100 * s.loc["baseline", "error_rate"], 1) == float(num["BaseErrPrev"])
    assert round(100 * s.loc["improved", "error_rate"], 1) == float(num["ImprErrPrev"])
    assert round(s.loc["baseline", "mean_satisfaction"], 2) == float(num["BaseSat"])
    assert round(s.loc["improved", "mean_satisfaction"], 2) == float(num["ImprSat"])


def test_paired_t_test_matches_paper():
    num = _paper_numbers()
    base, impr = _evaluation_pairs()
    tb, ti = base.task_time_seconds.to_numpy(), impr.task_time_seconds.to_numpy()
    res = stats.ttest_rel(tb, ti, alternative="greater")
    d = tb - ti
    assert round(res.statistic, 2) == float(num["TStat"])
    assert round(res.pvalue, 3) == float(num["Pone"])
    assert round(d.mean() / d.std(ddof=1), 2) == float(num["Dz"])


def test_figures_exist():
    for name in ("fig_results.png", "fig_results.pdf", "fig_effect.png", "fig_power.png"):
        assert (ROOT / "reports" / "figures" / name).exists(), name
    assert (ROOT / "paper" / "figures" / "fig_results.pdf").exists()


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {t.__name__}: {exc!r}")
    print(f"\n{len(tests) - failed}/{len(tests)} checks passed")
    sys.exit(1 if failed else 0)
