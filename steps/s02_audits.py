"""Stage A, all audits, ablation, short horizon and robustness -> data/*.csv."""
import json, numpy as np, pandas as pd
from src.config import *
from src.stage_a import stage_a
from src import experiments as X
def main():
    A = pd.concat([stage_a(p, c) for p in PRICES for c in CUTOFFS]); A.to_csv(DATA/"stage_a.csv", index=False); print("  Stage A done", flush=True)
    U, D, R, L = [], [], [], []; bad = tot = 0
    for p in PRICES:
        u, d, r, l, v, n = X.audits(p, A); U.append(u); D.append(d); R.append(r); L += l; bad += v; tot += n
    pd.concat(U).to_csv(DATA/"unit_dates.csv", index=False); pd.concat(D).to_csv(DATA/"decisions.csv", index=False); pd.concat(R).to_csv(DATA/"rounds.csv", index=False)
    LOG.mkdir(parents=True, exist_ok=True)
    with open(LOG/"decision_log.jsonl", "w") as f: f.writelines(json.dumps(x, default=float) + "\n" for x in L)
    pd.DataFrame([(tot, bad)], columns=["real_data_audits_checked", "violations"]).to_csv(DATA/"checker_real_data.csv", index=False); print(f"  audits done: {tot} checked, {bad} violations", flush=True)
    pd.concat([X.horizon(p) for p in PRICES]).to_csv(DATA/"drift_by_gap.csv", index=False)
    G, pairs = X.clusters(); pd.DataFrame({"hub": list(G), "cluster": list(G.values())}).to_csv(DATA/"clusters.csv", index=False); pd.DataFrame(pairs, columns=["hub_a", "hub_b"]).to_csv(DATA/"overlapping_pairs.csv", index=False)
    X.short_horizon().to_csv(DATA/"short_horizon.csv", index=False)
    V = [("Reference run", "reference", None), ("No source sales within 10 km of the hub", "no10km", None), ("No business density", "nodens", None), ("No city, district or hub identifiers", "noids", None),
         ("Probe ends 60 days before the cut-off", "reference", X.early_probe)] + [(f"Random probe, draw {k+1}", "reference", X.random_probe(k)) for k in range(20)]
    W = []
    for n, v, pr in V:
        u = X.audits("nominal", A, v, pr)[0]; u.insert(0, "variant", n); W.append(u); print("  robustness:", n, flush=True)
    pd.concat(W).to_csv(DATA/"robustness.csv", index=False)
if __name__ == "__main__": main()
