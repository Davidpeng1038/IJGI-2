"""Two checks of the error-control assumptions, run from the root of the IJGI-2 repository.

  python -m src.models outer_reference_nominal      (fits the 130 outer models, about 3 min; cached)
  python check_A3_and_monitoring.py

1. Assumption A3 with real relative errors. For every unit-date with at least 200 validation labels,
   the errors are rescaled by a constant so that their mean is exactly +tau or -tau, and Equation (2)
   (d = 0, one round at level alpha/J) is applied to random samples of k labels.
2. The monitoring rule at a bias of exactly +tau or -tau, with the normal and with the t quantile.
Samples are drawn independently, so correlation within addresses or developments is not included.
"""
import os, sys
import numpy as np, pandas as pd
from scipy.stats import norm, skew, t as tdist
sys.path.insert(0, os.getcwd())
from src.config import TAU, ALPHA, J, CUTOFFS, OUT_SPATIAL
from src.experiments import make_case
from src.models import vector, frame

rng = np.random.default_rng(20261229)
a, reps, rows = ALPHA / J, 8000, []
for cut in CUTOFFS:
    for u in frame()["units"]:
        p = vector(f"outer_reference_nominal_{cut}", u, u)
        c = make_case(u, cut, p); v = np.concatenate(c["V"])
        if len(v) < 200: continue
        e = p[v] / c["y"][v] - 1
        r = dict(cutoff=cut, hub=u, labels=len(v), skewness=skew(e))
        for k in (30, 100, 300):
            q = tdist.ppf(1 - a, k - 1)
            for s, n in ((1, "plus"), (-1, "minus")):
                w = (1 + e) * (1 + s * TAU) / (1 + e.mean()) - 1
                x = w[rng.integers(0, len(w), (reps, k))]
                r[f"k{k}_{n}_tau"] = (np.abs(x.mean(1)) + q * x.std(1, ddof=1) / k**.5 <= TAU).mean()
        rows.append(r)
R = pd.DataFrame(rows); R.to_csv(OUT_SPATIAL/"check_A3_by_unit_date.csv", index=False)
print(f"{len(R)} unit-dates; right-skewed: {(R.skewness > 0).sum()}; median skewness {R.skewness.median():.1f}")
print(f"nominal false-release rate per round: {a:.4f}")
print(R.filter(like="_tau").agg(["mean", "median", "max"]).T.round(4).to_string())
print("share of unit-dates above the nominal rate:")
print((R.filter(like="_tau") > a).mean().round(3).to_string())

T, nw, am, sigma, n = 24, 30, .05, .245, 200_000
print("\nmonitoring: probability of any suspension when the bias is exactly at the tolerance")
for name, q in (("normal quantile", norm.ppf(1 - am / (2 * T))), ("t quantile", tdist.ppf(1 - am / (2 * T), nw - 1))):
    for bias in (TAU, -TAU):
        b = bias + sigma / nw**.5 * rng.standard_normal((n, T))
        se = sigma * np.sqrt(rng.chisquare(nw - 1, (n, T)) / (nw - 1)) / nw**.5
        print(f"  {name}, bias {bias:+.2f}: {(np.abs(b) - q * se > TAU).any(1).mean():.4f} (nominal {am})")
