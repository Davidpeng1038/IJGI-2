"""Section S4, Table S7: level, inverse-distance and Gaussian-process correction of the relative error (cut-off 11 April 2023, nominal prices).

  python -m src.models outer_reference_nominal_2023-04-11
  python -m analyses.run_spatial_calibration

Every correction divides the prediction by 1 + e(x). Level: e is the mean relative error of the labels. IDW: mean of the labels weighted by 1/d^2
(d at least 50 m). GP: constant mean (the label mean), squared-exponential kernel plus noise, hyperparameters by maximum likelihood; coordinates in km.
Evaluation: all sales of the unit in months 0-37 that were not used as labels. Reduction: 1 - mean over units of the error after correction
/ mean over units of the error before it. Later sales: the source model is trained on all sales outside the unit, whatever their date.
"""
import warnings, numpy as np, pandas as pd
from sklearn.gaussian_process import GaussianProcessRegressor as GPR
from sklearn.gaussian_process.kernels import RBF, WhiteKernel, ConstantKernel as C
from src.config import *
from src.models import frame, vector, fit_predict
from src.roles import probe, month, cap_mask
from src.stage_a import unit
from src.io import save_table
from analyses.run_spatial import cells, _xy
warnings.filterwarnings("ignore"); CUT = "2023-04-11"; DRAWS = 20

def corrected(xl, el, x):
    lev = np.full(len(x), el.mean()); d2 = np.maximum(((x[:, None] - xl[None])**2).sum(2), .05**2); w = 1/d2; idw = (w @ el)/w.sum(1)
    v = max(el.var(), 1e-6); g = GPR(C(v/2, (1e-6, 10))*RBF(2., (.1, 20)) + WhiteKernel(v/2, (1e-6, 10)), random_state=0).fit(xl, el - el.mean()); return dict(level=lev, idw=idw, gp=el.mean() + g.predict(x))
def mare(e, c): return np.abs((1+e)/(1+c) - 1).mean()

def main():
    f = frame(); rows = []
    for u in f["units"]:
        x = unit(u); cells(u, 100); xy = _xy[u]/1000; T = np.datetime64(CUT); ev = np.flatnonzero((x["date"] >= T) & (x["date"] < month(CUT, 37))); P = probe(x["addr"], x["date"], T)
        e = vector(f"outer_reference_nominal_{CUT}", u, u)/x["y"] - 1; r_ = np.flatnonzero(f["hub"] == u); e2 = fit_predict("nominal", f["hub"] != u, r_)/x["y"] - 1
        def one(name, k, err, lab, test, draw=0): 
            for m, c in corrected(xy[lab], err[lab], xy[test]).items(): rows.append((name, k, u, draw, m, np.abs(err[test]).mean(), mare(err[test], c)))
        if len(P) == N_PROBE: one("before", 30, e, P, ev); one("leak", 30, e2, P, ev)
        for d in range(DRAWS):
            i = np.random.default_rng([SEED, 77, d, f["units"].index(u)]).permutation(ev)
            for k in (10, 30, 100):
                if len(ev) >= k + 30: one("random", k, e, i[:k], np.sort(i[k:]), d)
        print(u, len(ev), flush=True)
    R = pd.DataFrame(rows, columns="design labels hub draw method before after".split()); (ROOT/"output/spatial").mkdir(parents=True, exist_ok=True); G = R.groupby(["design", "labels", "method", "hub"])[["before", "after"]].mean().reset_index(); G.to_csv(OUT_SPATIAL/"spatial_calibration_by_unit.csv", index=False)
    m = G.groupby(["design", "labels", "method"])[["before", "after"]].mean(); m["n"] = G.groupby(["design", "labels", "method"]).hub.nunique(); m["reduction"] = 100*(1 - m.after/m.before); print(m.round(3).to_string()); out = []
    for d, k, n in (("before", 30, "Last labels before the cut-off, evaluated after it"), ("random", 10, "Random labels after the cut-off, no time gap"), ("random", 30, "Random labels after the cut-off, no time gap"), ("random", 100, "Random labels after the cut-off, no time gap"), ("leak", 30, "Last labels before the cut-off; source model sees later sales of other units")):
        out.append([n, k, int(m.loc[(d, k, "level"), "n"]), *[f"{m.loc[(d, k, q), 'reduction']:.1f}%" for q in ("level", "idw", "gp")]])
    save_table(pd.DataFrame(out, columns=["Label design", "Labels", "Units", "Level", "Inverse-distance weighting", "Gaussian process"]), "Table_S7_spatial_calibration", "Table S7. Reduction in the mean absolute relative error after calibration in withheld units, relative to the uncalibrated model (cut-off 11 April 2023, nominal prices). Random labels: means of 20 draws.", widths=[4, .8, .8, 1, 1.6, 1.3])
if __name__ == "__main__": main()
