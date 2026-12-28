"""Identifier ablation, Taiwan: fit all designs and store out-of-fold predictions.
usage: python taiwan_fit.py <housing_clean.csv> <cache dir> <variant,...|all> [seeds] [encoding] [designs] [colsample]
Encoding is native or ordinal; colsample is the share of predictors drawn per tree (1 = default)."""
import sys, os, time, numpy as np, pandas as pd, lightgbm as lgb
from multiprocessing import Pool
SRC, CACHE = sys.argv[1], sys.argv[2]; COLS = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
os.makedirs(CACHE, exist_ok=True)
IDS = ["city", "district", "hub"]; DENS = ["dens500", "dens1000", "dens1500"]
BASE = ["hub_km", "day", "land", "main_area", "floor", "bedrooms", "living", "age", "parking"]
XY = ["x", "y"]
VARIANTS = {"full": BASE+DENS+IDS, "no_hub": BASE+DENS+["city", "district"], "no_district": BASE+DENS+["city", "hub"],
            "no_city": BASE+DENS+["district", "hub"], "no_ids": BASE+DENS, "no_density": BASE+IDS, "neither": BASE,
            "neither_xy": BASE+XY}
CUT = pd.Timestamp("2023-04-11")
def load():
    o = pd.read_csv(SRC, parse_dates=["date"]); o["day"] = (o.date - pd.Timestamp("2012-08-01")).dt.days.astype(float)
    lat0 = np.deg2rad(23.7); o["x"] = 6371*np.deg2rad(o.lon)*np.cos(lat0); o["y"] = 6371*np.deg2rad(o.lat)
    for c in IDS: o[c+"_name"] = o[c]; o[c] = pd.factorize(o[c], sort=True)[0]
    return o
o = load(); y = o.unit_price.to_numpy(float); hub = o.hub.to_numpy(); past = (o.date < CUT).to_numpy()
block = pd.factorize(np.floor(o.x).astype(int).astype(str)+"_"+np.floor(o.y).astype(int).astype(str))[0]
def folds(design, seed):
    r = np.random.default_rng(1000+seed)
    if design == "random": return r.permutation(len(o)) % 5
    g = o.address.to_numpy() if design == "address" else block
    k = g.max()+1; return (r.permutation(k) % 5)[g]
def job(a):
    v, design, seed, enc, k = a; cols = VARIANTS[v]
    if design in ("random", "address", "block"): f = folds(design, seed); te = f == k; tr = ~te
    elif design == "louo": te = hub == k; tr = ~te
    elif design == "louo_future": te = (hub == k) & ~past; tr = (hub != k) & past
    cat = [c for c in IDS if c in cols] if enc == "native" else []
    m = lgb.LGBMRegressor(n_estimators=300, learning_rate=.1, num_leaves=31, colsample_bytree=COLS, random_state=seed, n_jobs=1, verbosity=-1, deterministic=True, force_row_wise=True)
    m.fit(o.loc[tr, cols], y[tr], categorical_feature=cat); i = np.flatnonzero(te)
    return i, m.predict(o.loc[i, cols]).astype("float32")
if __name__ == "__main__":
    vs = list(VARIANTS) if sys.argv[3] == "all" else sys.argv[3].split(",")
    seeds = [int(s) for s in (sys.argv[4] if len(sys.argv) > 4 else "0,1").split(",")]; enc = sys.argv[5] if len(sys.argv) > 5 else "native"
    designs = (sys.argv[6] if len(sys.argv) > 6 else "louo,random,address,block,louo_future").split(",")
    with Pool(2) as P:
        for d in designs:
            for v in vs:
                for s in seeds:
                    fn = f"{CACHE}/{enc}_{v}_{d}_{s}.npy"
                    if os.path.exists(fn): continue
                    t = time.time(); p = np.full(len(o), np.nan, "float32")
                    for i, q in P.imap_unordered(job, [(v, d, s, enc, k) for k in range(26 if "louo" in d else 5)]): p[i] = q
                    np.save(fn, p); print(fn, f"{time.time()-t:.0f}s", flush=True)
