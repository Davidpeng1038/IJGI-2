"""Section 4.1, Table 5: invariants, guard removal, false-release rates, power and monitoring."""
import pandas as pd
from scipy.stats import beta
from src.config import *
from src import synthetic as S
from src.io import save_table, DASH
def cell(p, n=100_000):
    """Rate with its Clopper-Pearson interval for n repetitions."""
    k = round(p*n); lo = 0. if k == 0 else beta.ppf(.025, k, n-k+1); hi = 1. if k == n else beta.ppf(.975, k+1, n-k); return f"{p:.4f} ({lo:.4f}–{hi:.4f})"
def main(quick=False):
    if not (quick and (DATA/"synthetic_invariants.csv").exists()):
        S.invariants().to_csv(DATA/"synthetic_invariants.csv", index=False); S.table5().to_csv(DATA/"synthetic_false_release.csv", index=False); S.power().to_csv(DATA/"synthetic_power.csv", index=False); S.monitoring().to_csv(DATA/"synthetic_monitoring.csv", index=False)
    print(pd.read_csv(DATA/"synthetic_invariants.csv").to_string(index=False)); t = pd.read_csv(DATA/"synthetic_false_release.csv")
    D = pd.DataFrame({"Scenario": t.scenario.str.replace("t3", "*t*_{3}"), "Rounds": t.rounds, "Labels per round": t.labels, "False-release rate (95% interval)": t.rate.map(cell), "Bound": [DASH if b != b else f"{b:.3f}" for b in t.bound.where(~t.scenario.str.contains("corrected"))]})
    save_table(D, "Table_05_false_release", "Table 5. False-release rates, with 95% Monte Carlo intervals, in the least favourable configuration (100,000 repetitions per scenario; *α* = 0.05; *t* quantile unless stated). A dash means that no bound applies because an assumption is violated or not established.", widths=[3.4, .8, 1.1, 1.2, .8])
if __name__ == "__main__": main()
