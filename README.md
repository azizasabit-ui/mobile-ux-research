# The Effect of Mobile Application Interface Design on User Experience

**Authors:** Aziza Sabit, Les Akerke  |  **Paper:** [`paper/main.pdf`](paper/main.pdf) (4-page IEEE draft)  |  **License:** MIT

> **Status: pilot study (N = 3 participants, within-subject).** The numbers below show a *direction* of effect and validate a reproducible protocol. They are not confirmatory evidence; see [Limitations](#limitations).

## Research question and hypotheses

How does mobile application interface design affect task completion performance and user experience?

* **H0:** no difference in task completion time between the baseline and the improved interface.
* **H1:** the improved interface reduces task completion time (one-sided, paired).

Primary metric: task completion time (s). Guardrails: success rate >= 90%, error rate <= 10% (share of participants with at least one error), no critical UI errors, satisfaction must not decrease. Full design, variables and controls: [`METHODOLOGY_PASSPORT.md`](METHODOLOGY_PASSPORT.md). Entities, data flow, STRIDE threat model and formulas: [`docs/DOMAIN_MODEL.md`](docs/DOMAIN_MODEL.md).

## Quickstart (one command)

```bash
git clone https://github.com/azizasabit-ui/mobile-ux-research.git
cd mobile-ux-research
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

`run_all.py` (deterministic, seed 42) runs three steps and stops on the first failure:

1. `src/process_data.py` - raw JSONL -> `data/processed/metrics_summary.csv`
2. `src/analysis.py` - paired statistics, figures in `reports/figures/`, `results/paired_stats.csv`, LaTeX macros `paper/numbers.tex`
3. `tests/test_reproducibility.py` - checks that processed data, paper macros and recomputed statistics agree

**Docker:** `docker build -t mobile-ux-benchmark . && docker run --rm mobile-ux-benchmark` (same pipeline, Python 3.11.10).
**Notebook:** `pip install -r requirements-notebook.txt`, then open [`notebooks/01_data_analysis.ipynb`](notebooks/01_data_analysis.ipynb) (fully executed, with explanations; the last cell asserts agreement with the scripts).
**Paper:** `cd paper && sh build.sh` (needs a LaTeX distribution with `IEEEtran`; on Overleaf upload the `paper/` folder).

## Results

Evaluation trials only (warm-up excluded), N = 3 participants who used both interfaces.

| Metric | Baseline | Improved | Difference | Guardrail (B / I) |
|---|---:|---:|---:|:---:|
| Mean time +/- SD (s) | 28.2 +/- 2.9 | 20.4 +/- 0.8 | -7.9 s (-27.9%) | primary |
| Median time (s) | 28.1 | 20.1 | -8.0 | - |
| Task success (%) | 66.7 | 100.0 | +33.3 | fail / pass |
| Error prevalence (%) | 66.7 | 33.3 | -33.3 | fail / fail |
| Mean satisfaction (1-5) | 2.67 | 4.33 | +1.67 | - / pass |

**Paired inference for task time:** mean difference 7.9 s, t(2) = 4.77, one-sided p = 0.021 (two-sided 0.041), d_z = 2.76, 95% t-interval [0.8, 15.0] s. The exact sign-flip test cannot go below p = 0.125 at N = 3. Dropping any single participant leaves a positive mean difference (6.3-9.0 s).

![Participant-level results](reports/figures/fig_results.png)

*Left: paired task time per participant. Middle: guardrail metrics (dashed lines are thresholds). Right: paired satisfaction ratings.*

![Effect size](reports/figures/fig_effect.png)

*Time saved per participant and the mean difference with its 95% t-interval.*

![Power curves](reports/figures/fig_power.png)

*Power of the paired test vs. N: about 12 participants are needed for d_z = 0.8 at 80% power.*

## Limitations

* **N = 3**: very low power; the interval for the difference is wide and the exact permutation test cannot reach 0.05.
* **No counterbalancing recorded**: order and learning effects cannot be excluded; warm-up trials exist for one participant only.
* **Single task, device and OS**; participant characteristics not recorded; satisfaction is a single-item rating.
* **Critical UI errors were not logged**, so that guardrail cannot be evaluated; the 10% error guardrail is effectively "no participant may err" at this sample size.
* The improved interface is a bundle of changes, so the effect cannot be attributed to a single element.

## Data and ethics

`data/raw/test_run.jsonl` holds one record per trial with numeric participant IDs only (no names, demographics or device identifiers). `data/sample/sample_data.csv` is a small toy file used only by the smoke-test script `src/benchmark.py`; **all reported results come from `data/raw/test_run.jsonl`.**

## Repository structure

```text
mobile-ux-research/
├── README.md                    this file
├── METHODOLOGY_PASSPORT.md      design, variables, controls
├── docs/DOMAIN_MODEL.md         Mermaid domain model, STRIDE, formulas
├── run_all.py                   one-click reproduction
├── requirements.txt             pinned runtime dependencies
├── requirements-notebook.txt    notebook/test extras
├── Dockerfile  config.yaml  LICENSE
├── data/
│   ├── raw/test_run.jsonl       raw trial log (source of truth)
│   ├── processed/metrics_summary.csv
│   └── sample/sample_data.csv   toy data for src/benchmark.py
├── src/
│   ├── process_data.py          filtering, validation, summary, bootstrap CI
│   ├── analysis.py              paired statistics, figures, paper macros
│   └── benchmark.py             smoke test on the toy sample
├── tests/test_reproducibility.py
├── notebooks/01_data_analysis.ipynb
├── reports/figures/             generated plots (PNG + PDF)
├── results/                     benchmark_results.csv, paired_stats.csv
└── paper/                       main.tex, references.bib, main.pdf, figures
```
