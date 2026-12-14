#!/usr/bin/env python3
"""One-click reproduction of every number and figure in the paper.

    python run_all.py

Steps (all deterministic, seed = 42):
  1. src/process_data.py        raw JSONL -> data/processed/metrics_summary.csv
  2. src/analysis.py            paired statistics, figures (reports/figures/), paper/numbers.tex
  3. tests/test_reproducibility.py   checks that the processed data, the paper macros and the
                                     recomputed statistics agree
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    ["src/process_data.py"],
    ["src/analysis.py"],
    ["tests/test_reproducibility.py"],
]

for step in STEPS:
    print(f"\n=== python {' '.join(step)} ===", flush=True)
    result = subprocess.run([sys.executable, *step], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"FAILED: {' '.join(step)}")

print("\nAll steps finished. Figures: reports/figures/   Statistics: results/paired_stats.csv   Paper numbers: paper/numbers.tex")
