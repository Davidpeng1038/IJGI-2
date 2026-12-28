"""Section 4.4, Table 7 and Figure 5: ablation of release rules."""
import numpy as np, pandas as pd
from src.config import *
from src import experiments as X
from src.io import plt, save_fig, save_table, num, DASH
def main():
    U = pd.read_csv(DATA/"unit_dates.csv"); O = {p: X.outcome(U[U.price == p]) for p in PRICES}; rows, raw, dif = [], [], []
    for k, n in X.RULES:
        L = [int(round(O[p][3][k])) for p in PRICES]; r = [n.replace(" V ", " *V* ").replace("Q and S", "*Q* and *S*"), f"{min(L)}–{max(L)}" if min(L) != max(L) else str(L[0])]
        for p in PRICES: _, R, M, _ = O[p]; m, t = int(M[k].sum()), int(R[k].sum()); nb = t - m - 2*m; r += [f"{t-m}/{m}", f"{100*m/t:.1f}%" if t else DASH, num(nb, 0)]; raw.append((p, k, O[p][3][k], t-m, m, 100*m/t if t else np.nan, nb))
        rows.append(r)
    rows.append(["Always *Observe*", DASH, "0/0", DASH, "0", "0/0", DASH, "0"])
    pd.DataFrame(raw, columns="price rule median_labels correct miscalibrated share_pct NB2".split()).to_csv(DATA/"table7.csv", index=False); G = pd.read_csv(DATA/"clusters.csv", index_col="hub").cluster
    for p in PRICES:
        x, R, M, _ = O[p]
        for a, b in (("cal", "uncal"), ("dmva", "probe")):
            for w, g in (("units", x.hub), ("clusters", x.hub.map(G))): dif.append((p, a, b, w, *X.diff(R, M, a, b, g)))
        n = int(R.dmva.sum()); s = x[(x.n_probe >= N_PROBE) & x.check10.notna()]; s = s.loc[s.check10.abs().sort_values(kind="stable").index[:n]]; dif.append((p, "smallest_check10", "same number as dmva", "count of miscalibrated", int((s.bias_cal.abs() > TAU).sum()), n, np.nan))
    pd.DataFrame(dif, columns="price rule_a rule_b resampled difference_pp ci_low ci_high".split()).to_csv(DATA/"rule_differences.csv", index=False); N = len(O["nominal"][0])
    save_table(pd.DataFrame(rows, columns=["Rule", "Labels", "Nominal", "Share", "*NB*(2)", "Deflated", "Share ", "*NB*(2) "]), "Table_07_ablation", f"Table 7. Release rules on common evaluation sets ({N} unit-dates per price variable; *d* = 0). Entries are correct/miscalibrated releases; share: miscalibrated share of releases; *NB*(2): net benefit at a loss ratio of 2. Labels: median per unit-date; ranges span the two price variables.", widths=[3.2, 1, 1, .9, .9, 1, .9, .9])
    T = ["Release all, uncalibrated", "Release all after\n30-label calibration", "Single-round probe\n(30 + 10 labels)", "One round with\nsampling margin", "Several rounds,\nbias gate", "DMVA (bias, $Q$\nand $S$ gates)"]
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.2), sharex=True, sharey=True); fig.subplots_adjust(.2, .235, .985, .91, .07)
    for a, p, t in zip(ax, PRICES, ("(a) Nominal prices", "(b) Index-deflated prices")):
        _, R, M, _ = O[p]; m = np.array([M[k].sum() for k, _ in X.RULES]); n = np.array([R[k].sum() for k, _ in X.RULES]); y = range(6); a.barh(y, n-m, .62, color=BLUE, label="Absolute bias at most 0.20"); a.barh(y, m, .62, left=n-m, color="white", ec=ORANGE, hatch="////", lw=1.1, label="Miscalibrated")
        for i in y: a.text(n[i]+2, i, f"{100*m[i]/n[i]:.1f}%" if n[i] else "–", va="center", fontsize=8)
        a.set(yticks=list(y), xticks=range(0, 126, 25), xlim=(0, 140), xlabel="Releases"); a.set_yticklabels(T, fontsize=8); a.set_title(t, loc="left", weight="bold", fontsize=9.5)
    ax[0].invert_yaxis(); h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=8.5); save_fig(fig, "Figure_05_release_rules")
if __name__ == "__main__": main()
