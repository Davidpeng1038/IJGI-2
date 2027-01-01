"""Analyses added in v3.5: bound exceedance by overlap (Section 4.3), loss ratios and label cost (Section 4.4).
Run from the repository root: python -m checks.check_additions. Reads only data/unit_dates.csv and data/clusters.csv."""
import numpy as np, pandas as pd
U = pd.read_csv("data/unit_dates.csv"); G = pd.read_csv("data/clusters.csv")
G["linked"] = G.groupby("cluster").hub.transform("size") > 1
rng = np.random.default_rng(20261230)
for price in ("nominal", "deflated"):
    x = U[(U.price == price) & U.drift_max.notna() & U.d90.notna() & (U.n_probe >= 30) & (U.n_sealed >= 30)].merge(G, on="hub")
    x["ex"] = x.drift_max > x.d90
    m = x.groupby("hub").agg(ex=("ex", "sum"), n=("ex", "size"), linked=("linked", "first"))
    rate = lambda q: q.ex.sum() / q.n.sum()
    a, b = m[~m.linked], m[m.linked]; diff = rate(a) - rate(b); L = m.linked.to_numpy()
    perm = np.array([rate(m[~p]) - rate(m[p]) for p in (rng.permutation(L) for _ in range(9999))])
    pv = (1 + (np.abs(perm) >= abs(diff) - 1e-12).sum()) / 10000
    boot = [rate(a.iloc[rng.integers(0, len(a), len(a))]) - rate(b.iloc[rng.integers(0, len(b), len(b))]) for _ in range(10000)]
    print(f"{price}: stand-alone {a.ex.sum()}/{a.n.sum()}, overlapping {b.ex.sum()}/{b.n.sum()}, difference {100*diff:.1f} pp, "
          f"95% bootstrap {np.round(100*np.percentile(boot, [2.5, 97.5]), 1)}, permutation p = {pv:.4f}")
    y = U[(U.price == price) & (U.n_sealed >= 30)]
    full = y.n_probe >= 30; T = pd.Series(True, index=y.index)
    R = dict(uncalibrated=(T, y.bias_raw), calibrated=(full, y.bias_cal), probe=(full & (y.check10.abs() <= .2), y.bias_cal),
             one_round=(y.rel_one_round.astype(bool), y.bias_one_round), bias_only=(y.rel_bias_only.astype(bool), y.bias_bias_only), dmva=(y.rel_dmva.astype(bool), y.bias_dmva))
    C = {k: (int((r & (e.abs() <= .2)).sum()), int((r & (e.abs() > .2)).sum())) for k, (r, e) in R.items()}; C["observe"] = (0, 0)
    print("  correct/miscalibrated releases (Table 7):", C)
    w = np.arange(0, 5.0001, .001); best = [max(C, key=lambda k: C[k][0] - o * C[k][1]) for o in w]; s = 0
    for i in range(1, len(w) + 1):
        if i == len(w) or best[i] != best[s]: print(f"  best rule for loss ratio {w[s]:.3f} to {w[i-1]:.3f}: {best[s]}"); s = i
    print(f"  labels per correct release: DMVA {y.labels_dmva.sum()/C['dmva'][0]:.0f}, probe {40*full.sum()/C['probe'][0]:.0f}")
