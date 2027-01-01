"""Step B1 on every role table used in the study -> data/role_separation.csv. Reads identifiers, addresses and dates only; no price and no model.

  python -m checks.check_roles

For each set of audits: number of role tables, and the number of records and addresses that occur in two roles, by pair of roles.
The same test stands at the start of Stage B (role_conflict in src/audit.py); this script counts the overlaps instead of stopping at the first one.
"""
import itertools, sys, numpy as np, pandas as pd
from src.config import *
from src.models import frame
from src.roles import assign
from src.stage_a import unit
from src.experiments import early_probe, random_probe

def overlap(a, P, V, E):
    """Shared (records, addresses) for P-V, V-V, P-E and V-E."""
    R = [("P", P), *[("V", v) for v in V], ("E", E)]; out = {}
    for (m, x), (n, y) in itertools.combinations(R, 2):
        k = f"{m}-{n}"; r, s = out.get(k, (0, 0)); out[k] = (r + len(np.intersect1d(x, y)), s + len(np.intersect1d(a[x], a[y])))
    return out

def main():
    U = frame()["units"]; short = dict(windows=((0, 6),), sealed=(6, 12)); back = lambda c, **k: str((pd.Timestamp(c) - pd.DateOffset(**k)).date())
    S = [("Audits, default schedule", CUTOFFS, [None], {}), ("Audits, probe ends 60 days earlier", CUTOFFS, [early_probe], {}), ("Audits, random probes (20 draws)", CUTOFFS, [random_probe(k) for k in range(20)], {}),
         ("Audits, six months of use", CUTOFFS, [None], short), ("Stage A, default schedule", [back(c, months=BACK) for c in CUTOFFS], [None], {}), ("Stage A, six months of use", sorted({back(c, years=k) for c in CUTOFFS for k in (1, 2, 3)}), [None], short)]
    rows = []
    for name, cuts, probes, kw in S:
        T, n = {}, 0
        for u in U:
            x = unit(u)
            for c in cuts:
                for f in probes:
                    n += 1
                    for k, (r, a) in overlap(x["addr"], *assign(x["addr"], x["date"], c, P=None if f is None else f(u, c), **kw)).items(): q = T.get(k, (0, 0)); T[k] = (q[0] + r, q[1] + a)
        rows.append(dict(audits=name, role_tables=n, **{f"{w}_{k.replace('-', '_')}": T.get(k, (0, 0))[i] for k in ("P-V", "V-V", "P-E", "V-E") for i, w in enumerate(("records", "addresses"))}))
    T = pd.DataFrame(rows); T.to_csv(DATA/"role_separation.csv", index=False); print(T.to_string(index=False)); bad = int(T.iloc[:, 2:].to_numpy().sum()); print("PASSED" if not bad else "FAILED"); sys.exit(bool(bad))
if __name__ == "__main__": main()
