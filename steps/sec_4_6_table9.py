"""Section 4.6, Table 9: outcome with drift ignored and later performance after 30-label calibration."""
import pandas as pd
from src.config import *
from src.io import save_table
def main():
    u = pd.read_csv(DATA/"unit_dates.csv"); u = u[(u.n_probe >= N_PROBE) & (u.n_sealed >= MIN_EVAL)].copy(); u["g"] = u.code_dmva.replace({"O3": "O34", "O4": "O34"}); rows, raw = [], []
    for g, n, act in (("Release", "*Release*", "Use for a limited period with monitoring; state that drift was ignored"), ("O2", "O2: too few labels", "Collect sales from different projects, or value manually"), ("O34", "O3 or O4: no improvement, or round limit", "Stop level calibration; reconsider the model")):
        c = []
        for p in PRICES: x = u[(u.price == p) & (u.g == g)]; v = (len(x), x.hub.nunique(), x.n_eligible.median(), 100*(x.bias_cal.abs() > TAU).mean(), x.mare_cal.mean()); c.append(v); raw.append((p, g, *v))
        a, b = c; rows.append([n, f"{a[0]} / {b[0]}", f"{a[1]} / {b[1]}", f"{a[2]:.0f} / {b[2]:.0f}", f"{a[3]:.1f}% / {b[3]:.1f}%", f"{a[4]:.2f} / {b[4]:.2f}", act])
    pd.DataFrame(raw, columns="price outcome unit_dates units labels_median miscalibrated_pct MARE".split()).to_csv(DATA/"table9.csv", index=False)
    save_table(pd.DataFrame(rows, columns=["Outcome", "Unit-dates", "Units", "Labels", "Miscalibrated", "MARE", "Suggested action"]), "Table_09_observe", "Table 9. Outcome of the audit with drift ignored (*d* = 0, *δ* = 0.10) and later performance of the same model after 30-label calibration (nominal / deflated prices). Labels: median number of eligible labels in the validation windows. Miscalibrated: share with absolute bias above 0.20 in the sealed period. MARE: mean absolute relative error.", widths=[2, 1, .9, 1.2, 1.5, 1.1, 2.4])
if __name__ == "__main__": main()
