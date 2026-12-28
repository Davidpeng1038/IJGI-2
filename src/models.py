"""Source models. Every model withholds whole units; all fits are cached in cache/."""
import sys, os, itertools, warnings, numpy as np, pandas as pd, lightgbm as lgb
from multiprocessing import Pool
from .config import *
from .data import load, km

IDS = ["city", "district", "hub"]
DENS = ["dens500", "dens1000", "dens1500"]
NUM = ["hub_km", "day", "land", "main_area", "floor", "bedrooms", "living", "age", "parking"]
warnings.filterwarnings("ignore")
_g = {}
def frame():
    if not _g:
        o, h = load(); X = o[NUM[:1]+NUM[2:]+DENS].astype("float64").copy()
        X["day"] = (o.date - pd.Timestamp("2012-08-01")).dt.days.astype(float)
        for c in IDS: X[c] = pd.factorize(o[c], sort=True)[0]
        X = X[NUM+DENS+IDS]
        K = np.array([km(h.lat[u], h.lon[u], o.lat, o.lon) for u in h.index])
        _g.update(o=o, h=h, X=X, hub=o.hub.to_numpy(), date=o.date.to_numpy(), K=K, units=list(h.index))
    return _g

def fit_predict(price, train_mask, rows, drop=()):
    """Fit on unit prices (raw scale; identifiers as native categories) and predict `rows`."""
    f = frame(); X = f["X"][[c for c in f["X"].columns if c not in drop]]
    y = f["o"].unit_price.to_numpy(float); idx = f["o"].idx.to_numpy()
    if price == "deflated": y = y / idx
    m = lgb.LGBMRegressor(**LGB)
    m.fit(X[train_mask], y[train_mask], categorical_feature=[c for c in IDS if c in X.columns])
    if len(rows) == 0: return np.empty(0, "float32")          # no sale of the withheld units in the window
    p = m.predict(X.iloc[rows])
    return (p * idx[rows] if price == "deflated" else p).astype("float32")

def shift(t, m): return np.datetime64(pd.Timestamp(t) + pd.DateOffset(months=m))

def needed(u, t, ahead):
    """Rows of unit u used around date t: the year before t, the last probe, and `ahead` months after."""
    from .roles import probe
    f = frame(); r = np.flatnonzero(f["hub"] == u); d = f["date"][r]; a = f["o"].address.to_numpy()[r]
    t = np.datetime64(pd.Timestamp(t)); keep = (d >= shift(t, -14)) & (d < shift(t, ahead))
    for end in (t, t - np.timedelta64(60, "D")): keep[probe(a, d, end)] = True
    return r[keep]

VARIANTS = {"reference": {}, "no10km": {}, "nodens": {"drop": DENS}, "noids": {"drop": IDS}}

def job(a):
    """One model. outer: (kind, price, t, h); inner: (ahead, price, t, h, g)."""
    f = frame(); kind, price, t, *held = a; T = np.datetime64(pd.Timestamp(t))
    outer = isinstance(kind, str); kw = VARIANTS[kind] if outer else {}
    tr = (f["date"] < T) & ~np.isin(f["hub"], held)
    if kind == "no10km": tr &= f["K"][f["units"].index(held[0])] > 10
    rows = np.concatenate([needed(u, t, 37 if outer else kind) for u in held])
    assert not np.isin(f["hub"][tr], held).any() and f["date"][tr].max() < T   # Table 3, paths 4 and 5
    return a, rows.astype("int32"), fit_predict(price, tr, rows, **kw)

def tasks():
    f = frame(); U = f["units"]; out = {}
    for v in VARIANTS:
        for p in PRICES if v == "reference" else ("nominal",):
            for c in CUTOFFS: out[f"outer_{v}_{p}_{c}"] = [(v, p, c, h) for h in U]
    pairs = list(itertools.combinations(U, 2))
    for p in PRICES:
        for c in CUTOFFS:
            t = str((pd.Timestamp(c) - pd.DateOffset(months=BACK)).date()); out[f"inner37_{p}_{t}"] = [(37, p, t, *x) for x in pairs]
    for y in range(2016, 2023):
        out[f"inner12_nominal_{y}-04-11"] = [(12, "nominal", f"{y}-04-11", *x) for x in pairs]
    return out

def run(procs=None, only=""):
    CACHE.mkdir(exist_ok=True)
    todo = {k: v for k, v in tasks().items() if k.startswith(only) and not (CACHE/f"{k}.npz").exists()}
    if not todo: return print("models: all predictions cached")
    import time; frame(); procs = procs or max(1, (os.cpu_count() or 2))
    with Pool(procs) as P:
        for k, js in todo.items():
            s = time.time(); r = P.map(job, js, chunksize=1)
            tmp = CACHE/f"{k}.tmp.npz"
            np.savez_compressed(tmp, key=np.array(["|".join(a[3:]) for a, _, _ in r]), n=np.array([len(x) for _, x, _ in r]),
                                rows=np.concatenate([x for _, x, _ in r]), pred=np.concatenate([x for _, _, x in r]))
            tmp.rename(CACHE/f"{k}.npz"); print(f"models: {k}: {len(js)} fits in {time.time()-s:.0f} s", flush=True)

_c = {}
def preds(name):
    """{key: (rows, predictions)} of one cached task."""
    if name not in _c:
        z = np.load(CACHE/f"{name}.npz"); e = np.cumsum(z["n"])[:-1]
        _c[name] = dict(zip(z["key"].tolist(), zip(np.split(z["rows"], e), np.split(z["pred"], e))))
    return _c[name]

def vector(name, key, u):
    """Predictions for unit u aligned with its rows (NaN where not predicted)."""
    f = frame(); rows, p = preds(name)[key]; out = np.full(len(f["hub"]), np.nan); out[rows] = p
    return out[f["hub"] == u]

if __name__ == "__main__":
    run(only=sys.argv[1] if len(sys.argv) > 1 else "")
