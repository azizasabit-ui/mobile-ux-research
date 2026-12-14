#!/usr/bin/env python3
"""
Reproduce every number, table row and figure used in the paper and README.

Reads  : data/raw/test_run.jsonl   (same file used by src/process_data.py)
Writes : reports/figures/*.png|pdf, results/paired_stats.csv, paper/numbers.tex, paper/figures/*.pdf
Writes : paper/numbers.tex          (LaTeX macros, so the text never drifts from the data)
         paper/figures/fig_results.pdf  (vector figure)

Run from the repository root:  python src/analysis.py   (or: python run_all.py)
"""
import itertools
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAPER = ROOT / "paper"
RAW = ROOT / "data" / "raw" / "test_run.jsonl"
FIGDIR = ROOT / "reports" / "figures"
RESULTS = ROOT / "results"
for _d in (PAPER / "figures", FIGDIR, RESULTS):
    _d.mkdir(parents=True, exist_ok=True)

SEED, B = 42, 5000

# ---------- load + same filtering rules as src/process_data.py ----------
rows = [json.loads(l) for l in RAW.read_text(encoding="utf-8").splitlines() if l.strip()]
raw = pd.DataFrame(rows)
n_raw = len(raw)
n_warm = int((raw.run_type == "warmup").sum())
df = raw[raw.run_type == "evaluation"].copy()
df = df[(df.task_time_seconds > 0) & (df.task_success.isin([0, 1])) &
        (df.error_count >= 0) & (df.satisfaction.between(1, 5)) &
        (df.interface.isin(["baseline", "improved"]))]

base = df[df.interface == "baseline"].set_index("user_id").sort_index()
impr = df[df.interface == "improved"].set_index("user_id").sort_index()
assert list(base.index) == list(impr.index), "design must be fully paired"
N = len(base)
tb, ti = base.task_time_seconds.to_numpy(), impr.task_time_seconds.to_numpy()
d = tb - ti

# ---------- descriptive ----------
def boot_ci(x):
    rng = np.random.default_rng(SEED)
    m = [rng.choice(x, size=len(x), replace=True).mean() for _ in range(B)]
    return np.percentile(m, 2.5), np.percentile(m, 97.5)

bl, bu = boot_ci(tb)
il, iu = boot_ci(ti)

# ---------- inference ----------
t1 = stats.ttest_rel(tb, ti, alternative="greater")
t2 = stats.ttest_rel(tb, ti)
se = d.std(ddof=1) / np.sqrt(N)
tc = stats.t.ppf(0.975, N - 1)
ci_lo, ci_hi = d.mean() - tc * se, d.mean() + tc * se
dz = d.mean() / d.std(ddof=1)
rel = d.mean() / tb.mean()
r_pair = np.corrcoef(tb, ti)[0, 1]
# exact one-sided sign-flip permutation p (= Wilcoxon exact for N = 3)
obs = d.mean()
p_perm = np.mean([(np.array(s) * d).mean() >= obs - 1e-12
                  for s in itertools.product([1, -1], repeat=N)])

M = {  # macro name -> formatted value
    "N": f"{N}", "NRaw": f"{n_raw}", "NWarm": f"{n_warm}", "NEval": f"{len(df)}",
    "BaseMean": f"{tb.mean():.1f}", "ImprMean": f"{ti.mean():.1f}",
    "BaseSD": f"{tb.std(ddof=1):.1f}", "ImprSD": f"{ti.std(ddof=1):.1f}",
    "BaseMed": f"{np.median(tb):.1f}", "ImprMed": f"{np.median(ti):.1f}",
    "BaseCILo": f"{bl:.1f}", "BaseCIHi": f"{bu:.1f}",
    "ImprCILo": f"{il:.1f}", "ImprCIHi": f"{iu:.1f}",
    "MeanDiff": f"{d.mean():.1f}", "SDDiff": f"{d.std(ddof=1):.1f}",
    "RelRed": f"{100*rel:.1f}",
    "TStat": f"{t1.statistic:.2f}", "DF": f"{N-1}",
    "Pone": f"{t1.pvalue:.3f}", "Ptwo": f"{t2.pvalue:.3f}",
    "DiffCILo": f"{ci_lo:.1f}", "DiffCIHi": f"{ci_hi:.1f}",
    "Dz": f"{dz:.2f}", "RPair": f"{r_pair:.2f}", "Pperm": f"{p_perm:.3f}",
    "BaseSucc": f"{100*base.task_success.mean():.1f}",
    "ImprSucc": f"{100*impr.task_success.mean():.1f}",
    "BaseErrPrev": f"{100*(base.error_count>0).mean():.1f}",
    "ImprErrPrev": f"{100*(impr.error_count>0).mean():.1f}",
    "BaseErrMean": f"{base.error_count.mean():.2f}",
    "ImprErrMean": f"{impr.error_count.mean():.2f}",
    "BaseSat": f"{base.satisfaction.mean():.2f}",
    "ImprSat": f"{impr.satisfaction.mean():.2f}",
    "MedDiff": f"{np.median(tb)-np.median(ti):.1f}",
    "SuccDiff": f"{100*(impr.task_success.mean()-base.task_success.mean()):.1f}",
    "ErrPrevDiff": f"{100*((base.error_count>0).mean()-(impr.error_count>0).mean()):.1f}",
    "ErrMeanDiff": f"{base.error_count.mean()-impr.error_count.mean():.2f}",
    "SatDiff": f"{impr.satisfaction.mean()-base.satisfaction.mean():.2f}",
}

# ---------- leave-one-out robustness ----------
loo = [np.delete(d, k).mean() for k in range(N)]
M["LooMin"] = f"{min(loo)+1e-9:.1f}"
M["LooMax"] = f"{max(loo)+1e-9:.1f}"

# ---------- planning: participants needed (paired, one-sided alpha=.05, power=.80) ----------
def n_needed(dz, power=0.80, alpha=0.05):
    for n in range(3, 500):
        pw = 1 - stats.nct.cdf(stats.t.ppf(1 - alpha, n - 1), n - 1, dz * np.sqrt(n))
        if pw >= power:
            return n
for tag, v in (("A", 0.5), ("B", 0.8), ("C", 1.0), ("D", 1.5)):
    M[f"NPow{tag}"] = f"{n_needed(v)}"
M["PowObs"] = f"{100*(1 - stats.nct.cdf(stats.t.ppf(0.95, N-1), N-1, dz*np.sqrt(N))):.0f}"
M["PowSmall"] = f"{100*(1 - stats.nct.cdf(stats.t.ppf(0.95, N-1), N-1, 0.8*np.sqrt(N))):.0f}"

# ---------- exact paired tests for secondary metrics (discordant-pair sign tests) ----------
def sign_p(pos, neg):
    n = pos + neg
    return 1.0 if n == 0 else float(stats.binomtest(pos, n, 0.5, alternative="greater").pvalue)
ds_succ = impr.task_success.to_numpy() - base.task_success.to_numpy()
ds_err = (base.error_count.to_numpy() > 0).astype(int) - (impr.error_count.to_numpy() > 0).astype(int)
ds_sat = impr.satisfaction.to_numpy() - base.satisfaction.to_numpy()
M["PSucc"] = f"{sign_p(int((ds_succ>0).sum()), int((ds_succ<0).sum())):.2f}"
M["PErr"] = f"{sign_p(int((ds_err>0).sum()), int((ds_err<0).sum())):.2f}"
M["PSat"] = f"{sign_p(int((ds_sat>0).sum()), int((ds_sat<0).sum())):.3f}"

# ---------- power-curve figure ----------
fig2, ax2 = plt.subplots(figsize=(3.4, 2.05))
ns = np.arange(3, 31)
styles = {0.5: ("-", "o"), 0.8: ("--", "s"), 1.0: ("-.", "^"), 1.5: (":", "D")}
cols = {0.5: "#555555", 0.8: "#0B5CAD", 1.0: "#B22222", 1.5: "#2E7D32"}
for dzv, (ls, mk) in styles.items():
    pw = [1 - stats.nct.cdf(stats.t.ppf(0.95, n - 1), n - 1, dzv * np.sqrt(n)) for n in ns]
    ax2.plot(ns, pw, ls=ls, color=cols[dzv], lw=1.1, marker=mk, ms=2.4, markevery=3, label=f"$d_z={dzv}$")
ax2.axhline(0.8, color="#999999", lw=0.7, ls="-")
ax2.axvline(3, color="#999999", lw=0.7, ls=":")
ax2.text(3.4, 0.05, "pilot $N=3$", fontsize=6.5, color="#444444")
ax2.set_xlabel("Participants $N$ (paired design)"); ax2.set_ylabel("Power")
ax2.set_ylim(0, 1.02); ax2.set_xlim(2, 30)
ax2.legend(frameon=False, loc="lower right", ncol=2, handlelength=2.2, columnspacing=1.0)
ax2.grid(alpha=0.25, lw=0.4)
for sp in ("top", "right"):
    ax2.spines[sp].set_visible(False)
for _p in (PAPER / "figures" / "fig_power.pdf", FIGDIR / "fig_power.pdf"):
    fig2.savefig(_p, bbox_inches="tight", pad_inches=0.02)
fig2.savefig(FIGDIR / "fig_power.png", dpi=220, bbox_inches="tight", pad_inches=0.02)

# ---------- per-participant table rows ----------
rows_tex = []
for k, u in enumerate(base.index):
    rows_tex.append(
        f"P{u} & {tb[k]:.1f} & {ti[k]:.1f} & {d[k]:.1f} & "
        f"{int(base.task_success.iloc[k])}/{int(impr.task_success.iloc[k])} & "
        f"{int(base.error_count.iloc[k])}/{int(impr.error_count.iloc[k])} & "
        f"{int(base.satisfaction.iloc[k])}/{int(impr.satisfaction.iloc[k])}")
(PAPER / "tab_participants.tex").write_text(" \\\\\n".join(rows_tex) + "%\n", encoding="utf-8")

lines = ["% AUTO-GENERATED by analysis/make_results.py -- do not edit by hand."]
for k, v in M.items():
    lines.append(f"\\newcommand{{\\num{k}}}{{{v}}}")
(PAPER / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

# ---------- figure (vector PDF, 3 panels, full text width) ----------
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 7.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.8,
    "axes.linewidth": 0.6, "pdf.fonttype": 42, "ps.fonttype": 42,
})
C_B, C_I = "#555555", "#0B5CAD"   # grey vs blue; also differ in marker/hatch (B/W safe)
fig, ax = plt.subplots(1, 3, figsize=(7.16, 1.95), gridspec_kw={"wspace": 0.42})

# (a) paired task time
a = ax[0]
for k, u in enumerate(base.index):
    a.plot([0, 1], [tb[k], ti[k]], "-", color="#999999", lw=0.9, zorder=1)
    a.annotate(f"P{u}", (-0.07, tb[k]), fontsize=6.3, va="center", ha="right", color="#333333")
a.scatter(np.zeros(N), tb, marker="o", s=22, color=C_B, zorder=3, label="Baseline")
a.scatter(np.ones(N), ti, marker="s", s=22, color=C_I, zorder=3, label="Improved")
a.plot([-0.08, 0.08], [tb.mean()] * 2, color=C_B, lw=1.6, zorder=2)
a.plot([0.92, 1.08], [ti.mean()] * 2, color=C_I, lw=1.6, zorder=2)
a.set_xlim(-0.4, 1.3); a.set_xticks([0, 1]); a.set_xticklabels(["Baseline", "Improved"])
a.set_ylabel("Task completion time (s)"); a.set_ylim(15, 35)
a.set_title("(a) Paired task time", loc="left", fontsize=7.5)
a.grid(axis="y", alpha=0.25, lw=0.4)

# (b) guardrails
b = ax[1]
x = np.arange(2); w = 0.34
sb = [100 * base.task_success.mean(), 100 * (base.error_count > 0).mean()]
si = [100 * impr.task_success.mean(), 100 * (impr.error_count > 0).mean()]
b.bar(x - w / 2, sb, w, color="#BBBBBB", edgecolor=C_B, hatch="///", lw=0.6, label="Baseline")
b.bar(x + w / 2, si, w, color="#8DB6E2", edgecolor=C_I, lw=0.6, label="Improved")
b.plot([-0.5, 0.5], [90, 90], "--", color="#B22222", lw=0.9)
b.plot([0.5, 1.5], [10, 10], "--", color="#B22222", lw=0.9)
b.set_xticks(x); b.set_xticklabels(["Task success", "Error prevalence"])
b.set_ylabel("Participants (%)"); b.set_ylim(0, 112); b.set_xlim(-0.55, 1.55)
b.set_title("(b) Guardrail metrics", loc="left", fontsize=7.5)
b.grid(axis="y", alpha=0.25, lw=0.4)
b.legend(loc="upper right", frameon=False, handlelength=1.2, bbox_to_anchor=(1.02, 1.04))

# (c) satisfaction paired (small horizontal jitter so tied ratings stay visible)
c = ax[2]
jit = {1: -0.05, 2: 0.0, 3: 0.05}
for k, u in enumerate(base.index):
    c.plot([0 + jit[u], 1 + jit[u]], [base.satisfaction.iloc[k], impr.satisfaction.iloc[k]], "-", color="#999999", lw=0.9, zorder=1)
c.scatter([0 + jit[u] for u in base.index], base.satisfaction, marker="o", s=22, color=C_B, zorder=3)
c.scatter([1 + jit[u] for u in base.index], impr.satisfaction, marker="s", s=22, color=C_I, zorder=3)
c.set_xlim(-0.35, 1.35); c.set_xticks([0, 1]); c.set_xticklabels(["Baseline", "Improved"])
c.set_ylim(1, 5.4); c.set_yticks([1, 2, 3, 4, 5]); c.set_ylabel("Satisfaction (1--5)")
c.set_title("(c) Satisfaction rating", loc="left", fontsize=7.5)
c.grid(axis="y", alpha=0.25, lw=0.4)

for s in ("top", "right"):
    for q in ax:
        q.spines[s].set_visible(False)
for _p in (PAPER / "figures" / "fig_results.pdf", FIGDIR / "fig_results.pdf"):
    fig.savefig(_p, bbox_inches="tight", pad_inches=0.02)
fig.savefig(FIGDIR / "fig_results.png", dpi=220, bbox_inches="tight", pad_inches=0.02)
print("OK  N =", N, "| raw rows:", n_raw, "| warmup:", n_warm)
for k, v in M.items():
    print(f"  {k:12s} {v}")


# ---------- effect-size figure: mean paired difference with 95% t-interval ----------
fig3, ax3 = plt.subplots(figsize=(3.6, 2.2))
ax3.axvline(0, color="#999999", lw=0.8, ls="--")
ax3.errorbar([d.mean()], [0], xerr=[[d.mean() - ci_lo], [ci_hi - d.mean()]], fmt="s", color=C_I,
             ms=6, capsize=4, lw=1.6, label=r"mean difference, 95% $t$-interval")
ax3.scatter(d, np.full(N, 0.18), marker="o", s=22, color=C_B, zorder=3, label="individual participants")
for k, u in enumerate(base.index):
    ax3.annotate(f"P{u}", (d[k], 0.18), textcoords="offset points", xytext=(0, 5), ha="center", fontsize=6.5)
ax3.set_yticks([]); ax3.set_ylim(-0.25, 0.45)
ax3.set_xlabel("Time saved with improved interface (s)")
ax3.set_xlim(-2, 17)
ax3.legend(frameon=False, loc="upper right", fontsize=6.3, bbox_to_anchor=(1.02, 1.12))
for sp in ("top", "right", "left"):
    ax3.spines[sp].set_visible(False)
ax3.grid(axis="x", alpha=0.25, lw=0.4)
for _p in (FIGDIR / "fig_effect.pdf",):
    fig3.savefig(_p, bbox_inches="tight", pad_inches=0.02)
fig3.savefig(FIGDIR / "fig_effect.png", dpi=220, bbox_inches="tight", pad_inches=0.02)

# ---------- machine-readable statistics ----------
pd.DataFrame(
    [{"statistic": k, "value": v} for k, v in M.items()]
).to_csv(RESULTS / "paired_stats.csv", index=False)
print("wrote results/paired_stats.csv, reports/figures/*.png|pdf, paper/numbers.tex")
