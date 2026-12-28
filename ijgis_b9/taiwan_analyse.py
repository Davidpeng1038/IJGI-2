"""Summaries of the Taiwan identifier ablation. usage: python taiwan_analyse.py <housing_clean.csv> <cache> <out>"""
import sys, os, glob, numpy as np, pandas as pd
SRC, CACHE, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
o = pd.read_csv(SRC, parse_dates=["date"]); y = o.unit_price.to_numpy(float); hub = o.hub.to_numpy(); U = sorted(o.hub.unique()); CUT = pd.Timestamp("2023-04-11")
past = (o.date < CUT).to_numpy(); r2 = lambda a, p: 1-((a-p)**2).sum()/((a-a.mean())**2).sum()
V = ["full", "no_hub", "no_district", "no_city", "no_ids", "no_density", "neither", "neither_xy"]
units = []; rows = []
def rk(a): return pd.Series(a).rank().to_numpy()
for f in sorted(glob.glob(f"{CACHE}/*.npy")):
    n = os.path.basename(f)[:-4]; enc, rest = n.split("_", 1); s = int(rest[-1]); rest = rest[:-2]
    d = next(k for k in ("louo_future", "louo", "random", "address", "block") if rest.endswith("_"+k)); v = rest[:-len(d)-1]
    p = np.load(f).astype(float); m = np.isfinite(p); base = np.array([y[(hub != u) & (past if d == "louo_future" else True)].mean() for u in U])
    R = []
    for u, b0 in zip(U, base):
        i = m & (hub == u); e = p[i]-y[i]; B, W = e.mean(), e.var()
        R.append(dict(encoding=enc, variant=v, design=d, seed=s, hub=u, n=i.sum(), r2=r2(y[i], p[i]), level_share=B*B/(B*B+W), mae_cut=1-np.abs(e-B).mean()/np.abs(e).mean(),
                      rel_bias=(p[i]/y[i]-1).mean(), mape=np.abs(p[i]/y[i]-1).mean(), mape_base=np.abs(b0/y[i]-1).mean(), spearman=np.corrcoef(rk(p[i]), rk(y[i]))[0, 1]))
    q = pd.DataFrame(R); units.append(q)
    rows.append(dict(encoding=enc, variant=v, design=d, seed=s, pooled_r2=r2(y[m], p[m]), mape=np.abs(p[m]/y[m]-1).mean(), mean_unit_r2=q.r2.mean(), median_unit_r2=q.r2.median(), fail=(q.r2 <= 0).sum(),
                     fail_union=((q.r2 <= 0) | (q.mape >= q.mape_base)).sum(), level_share_med=q.level_share.median(), mae_cut=q.mae_cut.mean(), spearman=q.spearman.mean(), mean_abs_bias=q.rel_bias.abs().mean()))
T = pd.DataFrame(rows); X = pd.concat(units); T.to_csv(f"{OUT}/taiwan_ablation_runs.csv", index=False); X.to_csv(f"{OUT}/taiwan_ablation_units.csv", index=False)
g = T.groupby(["encoding", "design", "variant"]).mean(numeric_only=True).drop(columns="seed"); print(g.round(3).to_string())
T.groupby(["encoding", "design", "variant"]).agg({c: ["min", "max"] for c in ("pooled_r2", "mean_unit_r2", "fail")}).to_csv(f"{OUT}/taiwan_seed_ranges.csv")
# verdicts: average R2 over seeds; kappa and changed units against the full model; paired bootstrap over units
def verdict(v, d, enc="native"): return X[(X.variant == v) & (X.design == d) & (X.encoding == enc)].groupby("hub").r2.mean().reindex(U)
out = []; rng = np.random.default_rng(3); W = rng.integers(0, 26, (10000, 26))
for d in ("louo", "louo_future"):
    a = verdict("full", d); fa = a <= 0
    for v in V:
        b = verdict(v, d)
        if b.isna().all(): continue
        fb = b <= 0; po = (fa == fb).mean(); pe = fa.mean()*fb.mean()+(1-fa.mean())*(1-fb.mean()); dd = (b-a).to_numpy()
        out.append(dict(design=d, variant=v, fail=fb.sum(), changed=(fa != fb).sum(), kappa=(po-pe)/(1-pe) if pe < 1 else np.nan, median_diff=np.median(dd), lo=np.quantile(np.median(dd[W], 1), .025), hi=np.quantile(np.median(dd[W], 1), .975), units_better=(dd > 0).sum()))
K = pd.DataFrame(out); K.to_csv(f"{OUT}/taiwan_verdicts.csv", index=False); print(K.round(3).to_string())
print(X[(X.design == "louo") & X.variant.isin(["full", "no_ids", "no_density", "neither"]) & (X.encoding == "native")].groupby(["hub", "variant"]).agg(r2=("r2", "mean"), bias=("rel_bias", "mean")).unstack().round(2).to_string())
