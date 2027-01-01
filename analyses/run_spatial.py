"""Two supplementary spatial analyses (post hoc). Run from the repository root.

  python -m src.models outer_reference              (260 outer models; cached)
  python -m analyses.run_spatial                             (analyses 1 and 2)
  python -m src.models inner12_nominal_2018-04-11   (also 2019 and 2020; needed only for --short)
  python -m analyses.run_spatial --short                     (analysis 1 for the short-horizon releases of April 2021)

1. Address-level against development-level clustering in the release test. All variants use the same source models,
   Stage A settings (data/stage_a.csv), labels per round, sealed sets and thresholds; only the standard error and its
   degrees of freedom change, in the bias test and in gate Q. Grid cells of 100, 250 and 500 m stand in for
   developments. Cluster-robust: SE^2 = G/(G-1) * sum_g (sum_i r_i)^2 / k^2, with G-1 degrees of freedom.
   "+ roles": labels in a cell that already occurs in an earlier role are also removed from the validation windows.
2. Drift of each unit-date (Equation 6, deployment period) against the spacing and overlap of the hubs, the spatial
   autocorrelation of the errors, and the number of labels; and the spatial structure of the drift between units.
"""
import sys, numpy as np, pandas as pd
from scipy.stats import t as tdist, rankdata
from scipy.spatial import cKDTree
from src.config import *
from src import audit, experiments as X
from src.models import frame, vector
from src.stage_a import unit
from src.data import km

OUT = OUT_SPATIAL; OUT.mkdir(parents=True, exist_ok=True)
BASE = audit.round_stats
_xy = {}
def cells(u, size):
    """Grid cell of every sale of unit u (metres on a local plane)."""
    if u not in _xy:
        f = frame(); o = f["o"][f["hub"] == u]; la, lo = o.lat.to_numpy(), o.lon.to_numpy()
        _xy[u] = np.column_stack([lo*111320*np.cos(np.radians(23.7)), la*110574])
    c = np.floor(_xy[u]/size).astype(np.int64); return c[:, 0]*10_000_000 + c[:, 1]

def crse(r, g):
    """Cluster-robust standard error of a mean and the number of clusters."""
    _, i = np.unique(g, return_inverse=True); G = i.max() + 1; s = np.bincount(i, weights=r)
    return (np.sqrt(G/(G-1)*(s**2).sum())/len(r) if G > 1 else 0.0), G

def make_stats(lookup):
    """round_stats with the standard error clustered by lookup[address]; every address lies in one cell."""
    def f(y, p, addr, rho, q_level):
        s = BASE(y, p, addr, rho, q_level); e = p/y - 1; a = np.abs(e); g = np.array([lookup[x] for x in addr.tolist()])
        se, G = crse(e - e.mean(), g); q = float(tdist.ppf(1 - q_level, G-1)) if G > 1 else np.inf; sa, _ = crse(a - a.mean(), g)
        s.update(mare_ub=a.mean() + q*sa if G > 1 else np.inf, G=G, se_eq3=s["se"], q_eq3=s["q"]); s.update(se=se, q=q); return s
    return f

def drop_cells(case, cell):
    """Remove from each window the labels in cells used by the probe or an earlier window."""
    used = set(cell[case["P"]].tolist()); V = []
    for v in case["V"]:
        v = v[~np.isin(cell[v], list(used))]; used |= set(cell[v].tolist()); V.append(v)
    return dict(case, V=V)

VAR = [("Address, Equation (3) (as in the paper)", None, False), ("Address, cluster-robust", 0, False), ("100 m grid, cluster-robust", 100, False),
       ("250 m grid, cluster-robust", 250, False), ("500 m grid, cluster-robust", 500, False), ("100 m grid, cluster-robust + roles", 100, True), ("250 m grid, cluster-robust + roles", 250, True)]

def with_se(size, u, addr):
    if size is None: return BASE
    cell = addr if size == 0 else cells(u, size); return make_stats(dict(zip(addr.tolist(), cell.tolist())))

def clustering():
    A = pd.read_csv(DATA/"stage_a.csv"); rows = []
    for _, a in A.iterrows():
        u, cut = a.hub, a.cutoff; p = vector(f"outer_reference_{a.price}_{cut}", u, u); case = X.make_case(u, cut, p); kw = dict(method=a.method, shrink=a.shrink, rho=a.rho); mm = audit.m_min(0, a.sigma)
        for name, size, roles in VAR:
            audit.round_stats = with_se(size, u, case["addr"]); c = drop_cells(case, cells(u, size)) if roles else case
            for rule, gates in (("bias", False), ("dmva", True)):
                r = audit.stage_b(c, 0.0, mm, gates=gates, **kw); rel = r["decision"] == "Release"; z = r["rounds"][0] if r["rounds"] else {}
                rows.append(dict(price=a.price, cutoff=cut, hub=u, variant=name, rule=rule, n_sealed=len(case["E"]), release=rel, code=r["code"], bias=X.sealed(case, r["rounds"][-1]["c"])[0] if rel else np.nan,
                                 rounds=len(r["rounds"]), k1=z.get("k", np.nan), se1=z.get("se", np.nan), G1=z.get("G", np.nan), ratio1=z["se"]/z["se_eq3"] if "se_eq3" in z else np.nan))
    audit.round_stats = BASE; R = pd.DataFrame(rows); R.to_csv(OUT/"clustering_decisions.csv", index=False)
    key = ["price", "cutoff", "hub", "rule"]; ref = R[R.variant == VAR[0][0]].set_index(key); out = []
    for p in PRICES:
        for rule in ("bias", "dmva"):
            for name, _, _ in VAR:
                x = R[(R.price == p) & (R.rule == rule) & (R.variant == name) & (R.n_sealed >= MIN_EVAL)]; b = ref.release.reindex(pd.MultiIndex.from_frame(x[key])).to_numpy(bool); r = x.release.to_numpy(bool); m = int((x.bias.abs() > TAU).sum()); n = int(r.sum())
                out.append(dict(price=p, rule=rule, variant=name, unit_dates=len(x), released=n, miscalibrated=m, share_pct=100*m/n if n else np.nan, NB2=n - 3*m, lost=int((b & ~r).sum()), gained=int((~b & r).sum()), median_se_ratio=x.ratio1.median(), median_clusters=x.G1.median(), median_labels=x.k1.median(), tested=int(x.k1.notna().sum())))
    T = pd.DataFrame(out); T.to_csv(OUT/"clustering_summary.csv", index=False); print(T.round(2).to_string(index=False))

def moran(e, xy, k=8):
    n = len(e)
    if n < 50: return np.nan
    j = cKDTree(xy + np.random.default_rng(0).normal(0, .01, xy.shape)).query(xy, k+1)[1][:, 1:]; z = e - e.mean(); return float((z*z[j].mean(1)).sum()/(z**2).sum())

def spatial_drift():
    f = frame(); U = f["units"]; h = f["h"]; D = np.array([km(h.lat[a], h.lon[a], h.lat[U].to_numpy(), h.lon[U].to_numpy()) for a in U]); np.fill_diagonal(D, np.inf)
    near = (f["K"] <= 10).sum(0) >= 2; S = pd.DataFrame(dict(hub=U, nearest_km=D.min(1), overlap=[near[f["hub"] == u].mean() for u in U])).set_index("hub"); print(f"sales within 10 km of two or more hubs: {100*near.mean():.1f}%")
    A = pd.read_csv(DATA/"stage_a.csv").set_index(["price", "cutoff", "hub"]); rows = []
    for (p, cut, u), a in A.iterrows():
        q = vector(f"outer_reference_{p}_{cut}", u, u); c = X.make_case(u, cut, q); e = q/c["y"] - 1; v = np.concatenate(c["V"])
        if len(c["P"]) < N_PROBE or len(c["E"]) < MIN_EVAL: continue
        cells(u, 100); cP = audit.factor(a.method, e[c["P"]].mean(), a.shrink); w = np.clip(e[v], *np.quantile(e[v], [.01, .99]))
        rows.append(dict(price=p, cutoff=cut, hub=u, drift=X.largest_drift(dict(P=c["P"], V=c["V"], E=c["E"], e=e), a.method, a.shrink), signed=(e[c["E"]].mean() - e[v].mean())/cP, labels=len(v), moran=moran(w, _xy[u][v]), nearest_km=S.nearest_km[u], overlap=S.overlap[u]))
    R = pd.DataFrame(rows); R.to_csv(OUT/"drift_covariates.csv", index=False); rng = np.random.default_rng([SEED, 41]); out = []
    R["log_labels"] = np.log(R.labels); rk = rankdata
    for p in PRICES:
        x = R[R.price == p].copy()
        for y in ("drift", "signed"):
            x["y"] = x[y] - x.groupby("cutoff")[y].transform("mean"); m = x.groupby("hub")[["y", "nearest_km", "overlap", "moran", "log_labels"]].mean().dropna()
            for c in ("nearest_km", "overlap", "moran", "log_labels"):
                ry, rc, rl = rk(m.y), rk(m[c]), rk(m.log_labels); r = np.corrcoef(ry, rc)[0, 1]; perm = np.array([np.corrcoef(rng.permutation(ry), rc)[0, 1] for _ in range(9999)]); pv = (1 + (np.abs(perm) >= abs(r) - 1e-12).sum())/10000
                if c == "log_labels": pr = ppv = np.nan
                else:
                    res = lambda z: z - np.polyval(np.polyfit(rl, z, 1), rl); a_, b_ = res(ry), res(rc); pr = np.corrcoef(a_, b_)[0, 1]; perm = np.array([np.corrcoef(rng.permutation(a_), b_)[0, 1] for _ in range(9999)]); ppv = (1 + (np.abs(perm) >= abs(pr) - 1e-12).sum())/10000
                out.append(dict(price=p, drift="absolute (Equation 6)" if y == "drift" else "signed", covariate=c, units=len(m), spearman=r, p=pv, partial_given_labels=pr, p_partial=ppv))
    C = pd.DataFrame(out); C.to_csv(OUT/"drift_correlations.csv", index=False); print(C.round(3).to_string(index=False)); out = []
    bins = ((0, 20), (20, 50), (50, 100), (100, 500))
    for p in PRICES:                                   # do near units drift together? signed drift, cut-off means removed
        x = R[R.price == p].copy(); x["y"] = x.signed - x.groupby("cutoff").signed.transform("mean"); Z = x.pivot(index="hub", columns="cutoff", values="y").reindex(U).to_numpy(); n = len(U)
        ok = np.isfinite(Z); Z0 = np.where(ok, Z, 0); cnt = ok.astype(float) @ ok.T; prod = np.where(cnt > 0, Z0 @ Z0.T/np.maximum(cnt, 1), np.nan)
        s2 = np.nanmean(Z**2); iu = np.triu_indices(n, 1); d = D[iu]; binned = lambda M: np.array([np.nanmean(M[iu][(d >= lo) & (d < hi)])/s2 for lo, hi in bins])
        o = binned(prod); P = np.array([binned(prod[np.ix_(q, q)]) for q in (rng.permutation(n) for _ in range(9999))])
        for k, (lo, hi) in enumerate(bins): out.append(dict(price=p, km_from=lo, km_to=hi, pairs=int(((d >= lo) & (d < hi)).sum()), correlation=o[k], p_one_sided=(1 + (P[:, k] >= o[k] - 1e-12).sum())/10000))
        out.append(dict(price=p, km_from=np.nan, km_to=np.nan, pairs=len(x), correlation=1 - x.y.var(ddof=0)/x.signed.var(ddof=0), p_one_sided=np.nan))
    C = pd.DataFrame(out); C.to_csv(OUT/"drift_between_units.csv", index=False); print(C.round(3).to_string(index=False)); print("rows without km: share of the variance of signed drift explained by the cut-off date")

def short(cut="2021-04-11"):
    """Active markets, regional / national / no index, delta = tau: decisions under each standard error."""
    reg = X.Regional(); U = frame()["units"]; past = [str((pd.Timestamp(cut) - pd.DateOffset(years=k)).date()) for k in (1, 2, 3)]; out = []
    def summ(u, t, p, held, ix):
        d = unit(u)["date"]; r = 1.0 if ix == "none" else X.national_ratio(d, t) if ix == "national" else reg.ratio(u, held, d, t); return X.imitate(u, t, p*r, windows=((0, 6),), sealed=(6, 12))
    for ix in ("regional", "national", "none"):
        for h in U:
            t = summ(h, cut, vector(f"outer_reference_nominal_{cut}", h, h), {h}, ix)
            if len(t["V"][0]) < 100: continue
            S = [summ(g, s, vector(f"inner12_nominal_{s}", f"{h}|{g}" if U.index(h) < U.index(g) else f"{g}|{h}", g), {h, g}, ix) for s in past for g in U if g != h]; S = [s for s in S if s["ok"] and len(s["V"][0]) >= 100]
            r = X.rules_from(S); d = X.d_pred(r["D"])
            if not d < TAU: continue
            x = unit(h); p = (t["e"] + 1)*x["y"]; end = int(X.month(cut, 6).astype("datetime64[D]").astype(int)) - 1
            case = dict(addr=x["addr"], day=x["date"].astype("datetime64[D]").astype(int), y=x["y"], p=p, P=t["P"], V=t["V"], ends=[end], E=t["E"])
            for name, size, roles in VAR:
                audit.round_stats = with_se(size, h, case["addr"]); c = drop_cells(case, cells(h, size)) if roles else case
                q = audit.stage_b(c, d, audit.m_min(d, r["sigma"], TAU, rounds=1), method=r["method"], shrink=r["shrink"], rho=r["rho"], rounds=1); z = q["rounds"][-1] if q["rounds"] else {}
                out.append(dict(index=ix, hub=h, variant=name, d=d, decision=q["decision"], code=q["code"], **{k: z.get(k, np.nan) for k in ("k", "G", "b", "se", "U", "Q", "S")}))
    audit.round_stats = BASE; R = pd.DataFrame(out); R.to_csv(OUT/"short_horizon_clustering.csv", index=False)
    k = R[R.decision == "Release"][["index", "hub"]].drop_duplicates(); print(R.merge(k, on=["index", "hub"]).round(3).to_string(index=False))

if __name__ == "__main__":
    if "--short" in sys.argv: short()
    else: clustering(); spatial_drift()
