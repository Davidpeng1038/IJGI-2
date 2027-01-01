"""Section 3.9, Table 4: settings; the last three rows come from Stage A."""
import pandas as pd
from src.config import *
from src.io import save_table
def main():
    A = pd.read_csv(DATA/"stage_a.csv"); m = A.method.value_counts(); name = {"level": "Level in {}", "eb": "empirical Bayes in {}", "none": "none in {}"}; cal = ", ".join(name[k].format(m[k]) for k in ("level", "eb", "none") if m.get(k, 0)); cal = cal[0].upper() + cal[1:]
    R = [["Tolerance *τ*", f"{TAU:.2f}", "Probe threshold in [11]"], ["Detection target *δ*", f"{DELTA:.2f}", "Sensitivity: 0.15 and 0.20"], ["Error levels *α*, *η*", f"{ALPHA}, {ETA}", "*α*_{j} = *α*/*J*"], ["Rounds *J*; stopping fraction *ε*", f"{J}; {EPS:.0%}", "Mean absolute relative error as the loss"],
         ["Gate *Q*", f"Upper limit of the mean absolute relative error at most {Q_MAX}", "Demonstration value"], ["Gate *S*", f"Slope in [{SLOPE_LO}, {SLOPE_HI}] and Spearman correlation at least {RHO_MIN:.2f}", "Demonstration value"], ["Probe *P*", f"{N_PROBE} labels, at most {CAP} per address", "Most recent before *t*_{0}"],
         ["Validation windows", "Months 0–6, 6–12 and 12–18; at most 2 labels per address", "Late if incomplete at the end of the window"], ["Sealed set *E*", f"Months {SEALED[0]}–{SEALED[1]}; at least {MIN_EVAL} labels to be evaluable", "Addresses new to the unit since the probe"], ["Pseudo cut-off *t*_{0}′", f"{BACK} months before *t*_{{0}}", "Same schedule as in deployment"],
         ["Calibration *m*_{cal}", f"{cal} of {len(A)} audits", "None, level or empirical Bayes; lowest error in the imitated deployment"], ["Drift statistic", "*d̂*_{0.90}", "Sensitivity: *d̂*_{pred}, the median, and 0"],
         ["*σ*_{w}; *ρ*_{c}", f"{A.sigma.min():.2f}–{A.sigma.max():.2f}; {A.rho.min():.2f}–{A.rho.max():.2f}", f"Medians over source units; range over {len(A)} audits"]]
    save_table(pd.DataFrame(R, columns=["Setting", "Value", "Note"]), "Table_04_settings", "Table 4. Settings of the run. The upper part was carried over unchanged from an earlier run (R6); the lower part was estimated in Stage A from source units only.", widths=[1.2, 2, 1.8])
if __name__ == "__main__": main()
