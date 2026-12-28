"""Section 4.5, Table 8: use limited to months 6-12."""
import numpy as np, pandas as pd
from src.config import *
from src.io import save_table, DASH
def main():
    S = pd.read_csv(DATA/"short_horizon.csv"); rows, raw = [], []
    for act in (0, 100):
        for ix, n in (("regional", "regional index"), ("national", "national index"), ("none", "no index updating")):
            x = S[(S["index"] == ix) & (S.active == act) & np.isclose(S.delta, .20)]; e = x[x.drift.notna()]; k = int((e.drift > e.d).sum()); r = x[x.decision == "Release"]; ev = r[r.n_use >= MIN_EVAL]; mis = int((ev.bias.abs() > TAU).sum())
            tag = ("primary, " if ix == "regional" else "") + "fixed in advance" if act == 0 else "post hoc"; b = int((x.d < TAU).sum())
            rows.append([f"{'All units' if act == 0 else 'Active markets'}, {n} ({tag})", len(x), f"{x.d.min():.2f}–{x.d.max():.2f} ({x.d.median():.2f})", b, f"{k}/{len(e)} ({100*k/len(e):.1f}%)", len(r), f"{mis}/{len(ev)}" if len(ev) else DASH]); raw.append((act, ix, len(x), x.d.min(), x.d.max(), x.d.median(), b, k, len(e), len(r), mis, len(ev)))
    pd.DataFrame(raw, columns="active index audits d_min d_max d_median d_below_tau exceeded evaluable released miscalibrated released_evaluable".split()).to_csv(DATA/"table8.csv", index=False); S[S.decision == "Release"].to_csv(DATA/"short_horizon_releases.csv", index=False)
    save_table(pd.DataFrame(rows, columns=["Setting", "Audits", "Bound *d*: range (median)", "*d* < *τ*", "Exceeded", "Released", "Miscal."]), "Table_08_short_horizon", "Table 8. Short-horizon setting: validation in months 0–6, use in months 6–12, one round, *δ* = *τ* = 0.20. Exceeded: unit-dates in which the drift between validation and use was larger than the bound (nominal rate 5%), among those with enough labels. Miscal.: miscalibrated among evaluable releases.", widths=[3.3, .8, 1.6, .8, 1.3, .9, .9])
if __name__ == "__main__": main()
