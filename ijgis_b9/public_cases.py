"""California and US homicide: refit with independent code.
usage: python public_cases.py <California_housing.csv> <counties-10m.json> <NAT.csv> <out dir>"""
import os, sys, json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.ensemble import RandomForestRegressor
import shapely
from shapely.geometry import Polygon, MultiPolygon
CA, ATL, NAT, OUT = sys.argv[1:5]
r2 = lambda y, p: 1-((y-p)**2).sum()/((y-y.mean())**2).sum()
def counties():
    t = json.load(open(ATL)); s, o = np.array(t["transform"]["scale"]), np.array(t["transform"]["translate"])
    arcs = [np.cumsum(np.array(a), 0)*s+o for a in t["arcs"]]
    ring = lambda ix: np.concatenate([arcs[i] if i >= 0 else arcs[~i][::-1] for i in ix])
    G = {}
    for g in t["objects"]["counties"]["geometries"]:
        if str(g["id"])[:2] != "06": continue
        ps = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"]
        G[g["properties"]["name"]] = MultiPolygon([Polygon(ring(p[0]), [ring(h) for h in p[1:]]) for p in ps]).buffer(0)
    return G
def mk(kind, seed):
    if kind == "lgb": return lgb.LGBMRegressor(n_estimators=300, learning_rate=.1, num_leaves=31, random_state=seed, n_jobs=1, verbosity=-1)
    return RandomForestRegressor(100, min_samples_leaf=1, max_features=1/3, random_state=seed, n_jobs=1)
def oof(X, y, f, kind, seed, cat):
    p = np.empty(len(y))
    for k in np.unique(f):
        m = mk(kind, seed); kw = dict(categorical_feature=cat) if kind == "lgb" and cat else {}
        m.fit(X[f != k], y[f != k], **kw); p[f == k] = m.predict(X[f == k])
    return p
def summary(y, p, u, ev):
    rows = []
    for g in ev:
        m = u == g; e = p[m]-y[m]; B, W = e.mean(), e.var()
        rows.append((r2(y[m], p[m]), B*B/(B*B+W), 1-np.abs(e-B).mean()/np.abs(e).mean()))
    a = np.array(rows); k = np.isin(u, ev)
    return dict(pooled_r2=r2(y[k], p[k]), mean_unit_r2=a[:, 0].mean(), fail=int((a[:, 0] <= 0).sum()), units=len(ev), level_share_median=np.median(a[:, 1]), mae_cut_mean=a[:, 2].mean())
out = []
c = pd.read_csv(CA); G = counties(); names = sorted(G); pts = shapely.points(c.longitude, c.latitude)
D = np.stack([shapely.distance(G[n], pts) for n in names]); c["county"] = np.array(names)[D.argmin(0)]   # coastal points: nearest county
c = c[(c.median_house_value < 500000) & c.total_bedrooms.notna()].reset_index(drop=True); n = c.county.value_counts(); ev = sorted(n[n >= 120].index)
print("California rows", len(c), "counties >=120:", len(ev), "rows in them", c.county.isin(ev).sum())
for scope in ("evaluated",):
    d = c[c.county.isin(ev)].reset_index(drop=True); y = d.median_house_value.to_numpy(float); u = d.county.to_numpy()
    d["ocean"] = pd.factorize(d.ocean_proximity)[0]; d["cid"] = pd.factorize(d.county, sort=True)[0]
    base = ["housing_median_age", "total_rooms", "total_bedrooms", "population", "households", "median_income", "ocean"]
    for v, cols, cat in (("with county id", base+["cid"], ["ocean", "cid"]), ("without county id", base, ["ocean"])):
        for kind in ("lgb", "rf"):
            for s in (0, 1) if kind == "lgb" else (0,):
                f = np.random.default_rng(s).permutation(len(d)) % 5
                for des, ff in (("random", f), ("leave-one-unit-out", d.cid.to_numpy())):
                    out.append(dict(case="California", predictors=v, learner=kind, seed=s, design=des, **summary(y, oof(d[cols], y, ff, kind, s, cat), u, ev)))
if not os.path.exists(NAT): pd.DataFrame(out).to_csv(f"{OUT}/public_cases.csv", index=False); sys.exit("Homicide file not found: only California was run. See README.")
h = pd.read_csv(NAT); vc = h.STATE_NAME.value_counts(); ev = sorted(vc[vc >= 30].index); h["sid"] = pd.factorize(h.STATE_NAME)[0]
for yr in (60, 70, 80, 90):
    b = [f"{a}{yr}" for a in ("RD", "PS", "UE", "DV", "MA", "DNL", "BLK", "FH")]+[f"{a}{yr-1}" for a in ("MFIL", "FP", "GI")]; y = h[f"HR{yr}"].to_numpy(float)
    for v, cols, cat in (("with state id", b+["sid"], ["sid"]), ("without state id", b, [])):
        for kind in ("lgb", "rf") if yr == 90 else ("lgb",):
            for s in (0, 1) if kind == "lgb" else (0,):
                f = np.random.default_rng(s).permutation(len(h)) % 5
                for des, ff in (("random", f), ("leave-one-unit-out", h.sid.to_numpy())):
                    out.append(dict(case=f"Homicide 19{yr}", predictors=v, learner=kind, seed=s, design=des, **summary(y, oof(h[cols], y, ff, kind, s, cat), h.STATE_NAME.to_numpy(), ev)))
o = pd.DataFrame(out); o.to_csv(f"{OUT}/public_cases.csv", index=False)
print(o.groupby(["case", "predictors", "learner", "design"], sort=False)[["pooled_r2", "mean_unit_r2", "fail", "units", "level_share_median", "mae_cut_mean"]].mean().round(3).to_string())
