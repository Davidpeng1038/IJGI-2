"""Sections 4.2-4.3: Figure 3, Table 6 and Figure 4."""
import numpy as np, pandas as pd
from scipy.stats import beta
from src.config import *
from src.audit import m_min
from src.io import plt, save_fig, save_table, num, pct, DASH
def cp(k, n): return (0 if k == 0 else beta.ppf(.025, k, n-k+1)), (1 if k == n else beta.ppf(.975, k+1, n-k))
def figure3():
    g = pd.read_csv(DATA/"drift_by_gap.csv"); A = pd.read_csv(DATA/"stage_a.csv"); fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3)); fig.subplots_adjust(.085, .16, .985, .9, .25)
    s = g.assign(a=g.change.abs()).groupby(["price", "gap"]).agg(n=("a", "size"), mean_change=("change", "mean"), sd_change=("change", "std"), median_abs=("a", "median"), p90_abs=("a", lambda x: x.quantile(.9))).reset_index(); s.to_csv(DATA/"figure3a.csv", index=False)
    for p, c, m in (("nominal", ORANGE, "o"), ("deflated", BLUE, "s")):
        t = s[s.price == p]; a.plot(t.gap, t.p90_abs, "-", marker=m, color=c, lw=1.6, ms=5, label=f"{p.title()}, 90th percentile"); a.plot(t.gap, t.median_abs, ls=(0, (5, 2)), marker=m, color=c, lw=1.6, ms=4.5, mfc="white", label=f"{p.title()}, median")
    for y, l in ((TAU, r"$\tau$"), (DELTA, r"$\delta$")): a.axhline(y, color="k", ls=":", lw=.8); a.text(31.4, y+.003, l, ha="right", va="bottom", fontsize=9)
    a.set(xlim=(4.8, 31.5), ylim=(0, max(.38, s.p90_abs.max()*1.3)), xticks=range(6, 31, 6), xlabel="Months between validation and use", ylabel="Absolute change in bias"); a.legend(frameon=False, fontsize=7.5, loc="upper left", handlelength=3); a.set_title("(a) Observed drift by horizon", loc="left", weight="bold", fontsize=9.5)
    lo, hi = A.d90.min(), A.d90.max(); b.axvspan(lo, hi, color="#DDDDDD", lw=0)
    for d, c in ((.10, ORANGE), (.15, GREEN), (.20, BLUE)): x = np.linspace(0, d-.0039, 400); b.semilogy(x, [m_min(v, .28, d) for v in x], color=c, lw=1.8, label=rf"$\delta$ = {d:.2f}"); b.axvline(d, color=c, ls=":", lw=.8)
    b.text(max(.204, lo), 6e4, "estimated 90th-\npercentile statistic", fontsize=7.5, va="top"); b.set(xlim=(0, max(.4, hi+.01)), ylim=(10, 1e5), xlabel="Drift bound $d$", ylabel="Effective labels per round"); b.legend(frameon=False, fontsize=8, loc="lower right"); b.set_title("(b) Labels required by Equation (5)", loc="left", weight="bold", fontsize=9.5); save_fig(fig, "Figure_03_drift_and_labels")
def table6():
    D = pd.read_csv(DATA/"decisions.csv"); R = pd.read_csv(DATA/"rounds.csv"); out, raw = [], []
    for k, l in (("d_pred", "*d̂*_{pred}"), ("d90", "*d̂*_{0.90}"), ("median", "Median"), ("zero", "0 (ignored)")):
        for d in (.10, .20):
            row = [l, f"{d:.2f}"]
            for p in PRICES:
                x = D[(D.price == p) & (D.drift == k) & np.isclose(D.delta, d)]; e = x[(x.decision == "Release") & (x.n_sealed >= MIN_EVAL)]; n = int((x.decision == "Release").sum()); mis = int((e.bias.abs() > TAU).sum()); r = R[(R.price == p) & (R.drift == k) & np.isclose(R.delta, d) & (R.n_sealed >= MIN_EVAL)]; ok = len(r) >= 10
                cov, dr = (100*r.covered.mean(), 100*r.change.mean()) if ok else (np.nan, np.nan); row += [n, f"{mis}/{len(e)}" if len(e) else DASH, f"{cov:.1f}%" if ok else DASH, num(dr)]; raw.append((p, k, d, n, mis, len(e), len(r), cov, dr))
            out.append(row)
    pd.DataFrame(raw, columns="price drift_bound delta released miscalibrated evaluable rounds coverage_pct drift_pp".split()).to_csv(DATA/"table6.csv", index=False)
    C = ["Released", "Miscal.", "Coverage", "Drift (pp)"]; t = pd.DataFrame(out, columns=["Drift bound *d*", "*δ*"] + [f"{p.title()}: {c}" for p in PRICES for c in C])
    save_table(t, "Table_06_drift_bounds", "Table 6. Releases and coverage by drift bound and detection target (130 unit-dates per price variable). Miscal.: absolute bias above 0.20 among releases with at least 30 sealed labels. Coverage: share of tested rounds in which *b̂*_{j} ± (*q*_{j}*SE*_{j} + *d*) contains the bias in the sealed period. Drift: mean change in bias from validation to sealed period, in percentage points (pp). A dash means fewer than ten rounds or no evaluable release.", widths=[1.2, .7] + [1]*8)
def figure4():
    u = pd.read_csv(DATA/"unit_dates.csv"); u = u[(u.n_probe >= N_PROBE) & (u.n_sealed >= MIN_EVAL)]; fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.2), sharex=True, sharey=True); fig.subplots_adjust(.085, .15, .985, .91, .08); X, Y, out = u.d90.max()*1.1, u.drift_max.max()*1.18, []
    for a, p, t in zip(ax, PRICES, ("(a) Nominal prices", "(b) Index-deflated prices")):
        x = u[u.price == p]; e = x.drift_max > x.d90; a.plot([0, X], [0, X], "k-", lw=.9)
        for m, k, c, l in ((~e, "o", BLUE, "not exceeded"), (e, "^", ORANGE, "exceeded")): a.plot(x.d90[m], x.drift_max[m], k, color=c, ms=5, mec="white", mew=.4, label=f"Statistic {l} ({m.sum()})", clip_on=False)
        a.set(xlim=(0, X), ylim=(0, Y), xlabel="90th-percentile statistic from Stage A"); a.set_title(t, loc="left", weight="bold", fontsize=9.5); h, l = a.get_legend_handles_labels(); a.legend(h[::-1], l[::-1], frameon=False, fontsize=8, loc="upper left")
        q = x[x.d_pred.notna()]; f = q.drift_max > q.d_pred; lo, hi = cp(e.sum(), len(x)); out.append((p, "d90", int(e.sum()), len(x), 100*e.mean(), 100*lo, 100*hi, int(e[x.cutoff < "2022"].sum()))); lo, hi = cp(f.sum(), len(q)); out.append((p, "d_pred", int(f.sum()), len(q), 100*f.mean(), 100*lo, 100*hi, int(f[q.cutoff < "2022"].sum())))
    ax[0].set_ylabel("Largest drift in the deployment period"); pd.DataFrame(out, columns="price statistic exceeded unit_dates rate_pct ci_low ci_high exceeded_2019_2021".split()).to_csv(DATA/"h2_test.csv", index=False); save_fig(fig, "Figure_04_h2_test")
def main(): figure3(); table6(); figure4()
if __name__ == "__main__": main()
