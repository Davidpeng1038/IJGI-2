"""Section S6.3, Table S18: robustness of the comparison (nominal prices, d = 0)."""
import pandas as pd
from src.config import *
from src import experiments as X
from src.io import save_table, num
def main():
    W = pd.read_csv(DATA/"robustness.csv"); rows, raw, dr = [], [], []
    for n, w in W.groupby("variant", sort=False):
        x, R, M, _ = X.outcome(w); sh = {k: 100*M[k].sum()/R[k].sum() for k in ("uncal", "cal", "probe", "dmva")}
        if n.startswith("Random"): dr.append((n, sh["dmva"], sh["probe"]))
        if n.startswith("Random") and n != "Random probe, draw 1": continue
        n = "Probe at random from the preceding 12 months (one draw)" if n.startswith("Random") else n; d, lo, hi = X.diff(R, M, "dmva", "probe", x.hub); raw.append((n, len(x), *sh.values(), d, lo, hi)); rows.append([n, len(x), *[f"{v:.1f}%" for v in sh.values()], f"{num(d, 1, True)} ({num(lo, 1, True)} to {num(hi, 1, True)})"])
    pd.DataFrame(raw, columns="variant unit_dates release_all calibrated probe dmva difference ci_low ci_high".split()).to_csv(DATA/"table_s18.csv", index=False); pd.DataFrame(dr, columns=["draw", "dmva_share", "probe_share"]).to_csv(DATA/"random_probe_draws.csv", index=False)
    save_table(pd.DataFrame(rows, columns=["Variant", "Unit-dates", "Release all", "Calibrated", "Probe", "DMVA", "Difference"]), "Table_S18_robustness", "Table S18. Robustness of the comparison (nominal prices, *d* = 0). Columns 3–6: miscalibrated share of releases. Last column: DMVA minus single-round probe, percentage points, with 95% bootstrap interval over units.", widths=[3, .9, 1, 1, .9, .9, 1.9])
if __name__ == "__main__": main()
