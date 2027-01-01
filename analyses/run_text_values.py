"""Numbers that appear only in the text of the manuscript -> output/text_values.csv.

  python -m src.models outer_reference     (260 outer models; cached)
  python -m analyses.run_text_values
"""
import numpy as np, pandas as pd
from scipy.stats import beta
from src.config import *
from src import audit, data, experiments as X
from src.models import frame, vector
from src.data import km
from analyses.run_spatial import moran, cells, _xy

R = []
def put(sec, what, v): R.append((sec, what, v)); print(f"{sec:6s} {what}: {v}", flush=True)
def cp(k, n): return f"{k}/{n} = {100*k/n:.1f}% ({0 if k == 0 else 100*beta.ppf(.025, k, n-k+1):.1f} to {100 if k == n else 100*beta.ppf(.975, k+1, n-k):.1f})"
r = lambda n: pd.read_csv(DATA/f"{n}.csv")
A, U, S, D, W = r("stage_a"), r("unit_dates"), r("short_horizon"), r("decisions"), r("robustness")
SHARED = ["Taipei", "Nangang", "Banqiao", "Taichung", "Zuoying", "Hsinchu", "Miaoli", "Tainan", "Songshan", "Songzhu", "Kaohsiung", "Gangshan", "Keelung", "Yilan", "Hualien", "Taitung", "Pingtung", "Yingge"]

# 3.3
p = np.linspace(0, 1, 100001); rho = A.rho.max(); put("3.3", "largest understatement of SE by Equation (3), % of the correct value", round(100*(1 - np.sqrt((1+p*rho)/(1+2*p/(1+p)*rho))).max(), 2))
# 3.7
f = frame(); h = f["h"]; o = f["o"]; n = o.hub.value_counts()
put("3.7", "hubs with corrected coordinates", ", ".join(h.index[h.note != "as recorded"])); put("3.7", "sales in the 18 shared areas", int(n[SHARED].sum())); put("3.7", "sales in the 8 added units", int(n.drop(SHARED).sum())); put("3.7", "sales per unit, range", f"{n.min()} to {n.max()}")
hub_i = np.array([f["units"].index(x) for x in f["hub"]]); put("3.8", "share of sales not assigned to the nearest hub, %", round(100*(f["K"].argmin(0) != hub_i).mean(), 2)); second = np.argsort(f["K"], axis=0)[1] == hub_i; put("3.8", "share assigned to the second-nearest hub, %", round(100*second.mean(), 2))
raw_dms, raw_tn = data.DMS_HUBS, data.TAINAN_HSR; d = pd.read_csv(RAW/"housing_price_raw.csv", encoding="utf-8-sig", low_memory=False); t = d.loc[data.clean_name(d["Station Name"]) == "Tainan"].iloc[0]
data.DMS_HUBS, data.TAINAN_HSR = (), (t["Latitude1"], t["Longitude1"]); o2, *_ = data.build(); put("3.7", "sales and units without the coordinate corrections", f"{len(o2)} sales, {o2.hub.nunique()} units"); data.DMS_HUBS, data.TAINAN_HSR = raw_dms, raw_tn
# 4.1
put("4.1", "real-data audits checked, violations", r("checker_real_data").iloc[0].tolist())
# 4.2
put("4.2", "d90 range (all, nominal, deflated)", [(round(x.min(), 3), round(x.max(), 3)) for x in (A.d90, A.d90[A.price == "nominal"], A.d90[A.price == "deflated"])])
put("4.2", "source units in Stage A by cut-off", A.groupby("cutoff").n_source.agg(["min", "max"]).to_dict("index")); put("4.2", "d_pred undefined (of 260); smallest and largest value", (int(A.d_pred.isna().sum()), round(A.d_pred.min(), 3), round(A.d_pred.max(), 3))); put("4.2", "audits with d90 < 0.20", int((A.d90 < .2).sum()))
# 4.3
u = U[(U.n_probe >= N_PROBE) & (U.n_sealed >= MIN_EVAL)]
for p_ in PRICES:
    x = u[u.price == p_]; e = x.drift_max > x.d90; put("4.3", f"{p_}: d90 exceeded", cp(int(e.sum()), len(x))); put("4.3", f"{p_}: d90 exceeded by cut-off", e.groupby(x.cutoff).sum().to_dict()); q = x[x.d_pred.notna()]; put("4.3", f"{p_}: d_pred exceeded", cp(int((q.drift_max > q.d_pred).sum()), len(q))); put("4.3", f"{p_}: smallest d_pred at these unit-dates", round(q.d_pred.min(), 3))
# 4.4
for p_ in PRICES:
    x, Re, M, L = X.outcome(U[U.price == p_]); nb = lambda k: (lambda g: g(Re[k]) - 3*g(M[k]))
    for a, b in (("dmva", "probe"),):
        lo, hi = X.boot_units(x.hub, lambda g: nb(a)(g) - nb(b)(g)); put("4.4", f"{p_}: NB(2) of DMVA minus probe", f"{(Re[a].sum()-3*M[a].sum()) - (Re[b].sum()-3*M[b].sum())} ({lo:.0f} to {hi:.0f})")
    put("4.4", f"{p_}: labels, DMVA / probe", round(L["dmva"]/L["probe"], 2)); put("4.4", f"{p_}: miscalibrated share, DMVA minus bias gate only (pp)", [round(v, 1) for v in X.diff(Re, M, "dmva", "bias_only", x.hub)])
# 4.5
s = S[(S["active"] == 0) & np.isclose(S.delta, .2)]; e = s[(s["index"] == "regional") & s.drift.notna()]; put("4.5", "primary: bound exceeded", cp(int((e.drift > e.d).sum()), len(e)))
for a, b, l in ((0, 100, "fewer than 100"), (100, 10**9, "at least 100")): z = e[(e.eligible >= a) & (e.eligible < b)]; put("4.5", f"95th percentile of drift, {l} eligible labels (n = {len(z)})", round(z.drift.quantile(.95), 3))
g = S[S.active > 0]; c = g[g.decision == "Release"].groupby(["index", "active", "delta"]); put("4.5", "settings with releases (of 18) and largest number", (len(c), int(c.size().max()))); put("4.5", "releases", g[g.decision == "Release"][["index", "active", "delta", "cutoff", "hub", "labels", "U", "bias"]].round(3).values.tolist())
for ix in ("regional", "national", "none"): z = S[(S.active == 100) & np.isclose(S.delta, .2) & (S["index"] == ix) & S.drift.notna()]; put("4.5", f"active markets, {ix}: bound exceeded", cp(int((z.drift > z.d).sum()), len(z)))
# 4.6
u = u.assign(g=u.code_dmva.replace({"O3": "O34", "O4": "O34"}))
for p_ in PRICES:
    x = u[u.price == p_]; mis = x.bias_cal.abs() > TAU; a, b = x.g == "O34", x.g == "Release"; st = lambda f_: 100*(f_(mis & a)/f_(a) - f_(mis & b)/f_(b)); 
    with np.errstate(all="ignore"): lo, hi = X.boot_units(x.hub, st)
    put("4.6", f"{p_}: miscalibrated share, O3/O4 minus released (pp)", f"{100*(mis[a].mean()-mis[b].mean()):.1f} ({lo:.1f} to {hi:.1f})")
x = U[U.price == "nominal"]; z = x[x.cutoff == "2023-04-11"]; put("4.6", "April 2023, nominal: codes", z.code_dmva.value_counts().to_dict()); 
for k in ("Release", "O2", "O3", "O4"): put("4.6", f"April 2023, nominal: {k}", z.hub[z.code_dmva == k].tolist())
put("4.6", "April 2023: released, miscalibrated", (int(z.rel_dmva.sum()), int((z.bias_dmva.abs() > TAU).sum()))); put("4.6", "one-sided 95% upper limit with no miscalibrated release", round(100*(1-.05**(1/z.rel_dmva.sum())), 1))
put("4.6", "released, miscalibrated by cut-off", x[x.n_sealed >= MIN_EVAL].groupby("cutoff").apply(lambda q: (int(q.rel_dmva.sum()), int((q.bias_dmva.abs() > TAU).sum()))).to_dict())
# 4.7
W30 = W[W.n_sealed >= MIN_EVAL]
for v in W30.variant.unique()[:5]: z = W30[W30.variant == v]; put("4.7", f"{v}: mean absolute bias, uncalibrated / calibrated, %", (round(100*z.bias_raw.abs().mean(), 1), round(100*z.bias_cal.abs().mean(), 1)))
put("4.7", "pairs of overlapping units", len(r("overlapping_pairs"))); put("4.7", "cluster sizes", r("clusters").cluster.value_counts().tolist()); dr = r("random_probe_draws"); put("4.7", "mean share over random draws, DMVA / probe", (len(dr), round(dr.dmva_share.mean(), 1), round(dr.probe_share.mean(), 1)))
rd = r("rule_differences"); put("4.7", "bootstrap of clusters", rd[rd.resampled == "clusters"].round(1).values.tolist()); put("4.4", "bootstrap of units", rd[rd.resampled != "clusters"].round(1).values.tolist())
I, L = [], []
for _, a in A[A.price == "nominal"].iterrows():
    q = vector(f"outer_reference_nominal_{a.cutoff}", a.hub, a.hub); c = X.make_case(a.hub, a.cutoff, q); e = q[c["E"]]/c["y"][c["E"]] - 1
    if len(e) < MIN_EVAL: continue
    cells(a.hub, 100); I.append(moran(e, _xy[a.hub][c["E"]])); L.append(e.mean()**2/(e**2).mean())
I = np.array(I); I = I[np.isfinite(I)]; put("4.7", f"Moran's I of errors in the sealed period, {len(I)} unit-dates: median, range", (round(np.median(I), 2), round(I.min(), 2), round(I.max(), 2))); put("4.7", f"level component of the mean squared error, {len(L)} unit-dates: median, %", round(100*np.median(L), 1))
pd.DataFrame(R, columns=["section", "quantity", "value"]).to_csv(ROOT/"output/text_values.csv", index=False, encoding="utf-8-sig")
