"""Real-data experiments behind Tables 6-9 and S18 and Figures 2-5."""
import numpy as np, pandas as pd
from .config import *
from .models import frame, vector
from .roles import assign, probe, cap_mask, month
from .audit import stage_b, check, m_min, factor
from .stage_a import unit, imitate, largest_drift, rules_from, stage_a, d_pred, MIN_V

DRIFT = {"d_pred": "d_pred", "d90": "d90", "median": "d_median", "zero": None}

def make_case(u, cut, p, P=None):
    x = unit(u); P, V, E = assign(x["addr"], x["date"], cut, P=P)
    day = x["date"].astype("datetime64[D]").astype(int); end = [int((month(cut, b)).astype("datetime64[D]").astype(int)) - 1 for _, b in WINDOWS]
    return dict(addr=x["addr"], day=day, y=x["y"], p=p, P=P, V=V, ends=end, E=E, hub=u, cut=cut)

def sealed(case, c=1.0):
    e = case["p"][case["E"]]/c/case["y"][case["E"]] - 1
    return (float(e.mean()), float(np.abs(e).mean())) if len(e) else (np.nan, np.nan)

def audits(price, A, variant="reference", probes=None):
    """All rules and drift settings at every unit-date. E is opened only after the decisions of a unit-date are logged."""
    dec, rnd, ud, logs, viol = [], [], [], [], 0
    for _, a in A[A.price == price].iterrows():
        u, cut = a.hub, a.cutoff; p = vector(f"outer_{variant}_{price}_{cut}", u, u); x = unit(u)
        case = make_case(u, cut, p, None if probes is None else probes(u, cut)); res = {}
        kw = dict(method=a.method, shrink=a.shrink, rho=a.rho)
        for dn, col in DRIFT.items():
            d = 0.0 if col is None else a[col]
            for delta in (.10, .15, .20):
                bad = not np.isfinite(d); r = stage_b(case, d if not bad else 9.0, None if bad else m_min(d, a.sigma, delta), **kw)
                res[dn, delta] = r
        mm = m_min(0, a.sigma)
        res["one_round"] = stage_b(case, 0.0, mm, rounds=1, alpha=ALPHA/J, gates=False, **kw)
        res["bias_only"] = stage_b(case, 0.0, mm, gates=False, **kw)
        # ----- decisions are complete; the sealed set is opened below this line -----
        full = len(case["P"]) >= N_PROBE; b0, m0 = sealed(case); cP = factor(a.method, float((p[case["P"]]/x["y"][case["P"]] - 1).mean()), a.shrink) if len(case["P"]) else np.nan
        b1, m1 = sealed(case, cP) if full else (np.nan, np.nan); allv = np.concatenate(case["V"]); ten = allv[:N_CHECK]
        chk = float((p[ten]/cP/x["y"][ten] - 1).mean()) if full and len(ten) == N_CHECK else np.nan
        s = dict(P=case["P"], V=case["V"], E=case["E"], e=p/x["y"] - 1)
        base = dict(price=price, cutoff=cut, hub=u)
        rel = lambda r: r["rounds"][-1]["c"] if r["decision"] == "Release" else np.nan
        row = dict(base, n_probe=len(case["P"]), n_sealed=len(case["E"]), n_eligible=len(allv), n_window1=len(case["V"][0]), bias_raw=b0, mare_raw=m0, bias_cal=b1, mare_cal=m1,
                   check10=chk, d90=a.d90, d_pred=a.d_pred, drift_max=largest_drift(s, a.method, a.shrink) if full and len(case["E"]) else np.nan)
        for k in ("one_round", "bias_only", ("zero", .10)):
            r = res[k]; n = k if isinstance(k, str) else "dmva"
            row[f"rel_{n}"] = r["decision"] == "Release"; row[f"code_{n}"] = r["code"] or "Release"; row[f"bias_{n}"] = sealed(case, rel(r))[0] if r["decision"] == "Release" else np.nan
            short = len(case["V"][len(r["rounds"])]) if r["code"] == "O2" and full else 0      # collected, but too few to test
            row[f"labels_{n}"] = len(case["P"]) + sum(q["k"] for q in r["rounds"]) + short
        ud.append(row)
        for k, r in res.items():
            r["log"].append(("read", "E", case["E"])); viol += bool(check(case, r["log"]))
            if isinstance(k, str): continue
            dec.append(dict(base, drift=k[0], delta=k[1], decision=r["decision"], code=r["code"], bias=sealed(case, rel(r))[0] if r["decision"] == "Release" else np.nan, n_sealed=len(case["E"])))
            for q in r["rounds"]:
                b = sealed(case, q["c"])[0]; d = 0. if DRIFT[k[0]] is None else a[DRIFT[k[0]]]; h = q["q"]*q["se"] + d
                rnd.append(dict(base, drift=k[0], delta=k[1], d=d, n_sealed=len(case["E"]), sealed_bias=b, covered=abs(q["b"] - b) <= h, change=b - q["b"], **{z: q[z] for z in ("round", "b", "se", "q", "keff", "k", "mare", "mare_ub", "slope", "spearman", "U", "Q", "S", "c")}))
            if k == ("zero", .10) or k == ("d90", .10):
                logs.append(dict(base, drift=k[0], decision=r["decision"], code=r["code"], events=[[e[0], e[1] if e[0] != "rules" else {a_: (None if v is None else float(v)) for a_, v in e[1].items()}, (len(e[2]) if e[0] == "read" else e[2] if len(e) > 2 else None)] for e in r["log"]]))
    return pd.DataFrame(ud), pd.DataFrame(dec), pd.DataFrame(rnd), logs, viol, len(res)*len(ud)

RULES = [("uncal", "Release all, uncalibrated"), ("cal", "Release all after 30-label calibration"), ("probe", "Single-round probe (30 + 10 labels)"),
         ("one_round", "One round with DMVA-sized V and sampling margin"), ("bias_only", "Several rounds, bias gate only"), ("dmva", "DMVA (bias, Q and S gates)")]
def outcome(ud):
    """Release indicator and miscalibration per rule on unit-dates with at least 30 sealed labels."""
    x = ud[ud.n_sealed >= MIN_EVAL].reset_index(drop=True); R, M, L = {}, {}, {}
    for k, _ in RULES:
        if k == "uncal": r, b, l = np.ones(len(x), bool), x.bias_raw, 0*x.n_probe
        elif k == "cal": r, b, l = x.n_probe >= N_PROBE, x.bias_cal, x.n_probe
        elif k == "probe": r, b, l = x.check10.abs() <= TAU, x.bias_cal, x.n_probe + N_CHECK*x.check10.notna()
        else: r, b, l = x[f"rel_{k}"], x[f"bias_{k}"], x[f"labels_{k}"]
        R[k], M[k], L[k] = np.asarray(r, bool), np.asarray(r, bool) & (b.abs() > TAU).to_numpy(), float(np.median(l))
    return x, pd.DataFrame(R), pd.DataFrame(M), L

_w = {}
def boot_units(groups, stat, n=N_BOOT, seed=7):
    """Percentile interval; `stat` maps (weights, units) sums to a statistic. groups: label per row."""
    g, inv = np.unique(groups, return_inverse=True); W = np.random.default_rng([SEED, seed]).multinomial(len(g), np.full(len(g), 1/len(g)), n)
    v = stat(lambda col: W @ np.bincount(inv, weights=np.asarray(col, float), minlength=len(g))); v = v[np.isfinite(v)]
    return tuple(np.quantile(v, [.025, .975]))

def diff(R, M, a, b, groups):
    """Difference of miscalibrated shares, rule a minus rule b, in percentage points."""
    with np.errstate(all="ignore"):
        s = lambda f: 100*(f(M[a])/f(R[a]) - f(M[b])/f(R[b])); lo, hi = boot_units(groups, s)
    return float(100*(M[a].sum()/R[a].sum() - M[b].sum()/R[b].sum())), float(lo), float(hi)

def clusters():
    f = frame(); U = f["units"]; G = {u: u for u in U}; pairs = []
    for i, a in enumerate(U):
        for j in range(i+1, len(U)):
            if (f["K"][j][f["hub"] == a] <= 10).any() or (f["K"][i][f["hub"] == U[j]] <= 10).any():
                pairs.append((a, U[j])); x, y = G[a], G[U[j]]; G = {k: x if v == y else v for k, v in G.items()}
    return G, pairs

def horizon(price):
    """Figure 3a: change in bias between months 0-6 and later three-month windows (candidate fitted on the probe)."""
    out = []; A = pd.read_csv(DATA/"stage_a.csv"); A = A[A.price == price]
    for _, a in A.iterrows():
        x = unit(a.hub); p = vector(f"outer_reference_{price}_{a.cutoff}", a.hub, a.hub); e = p/x["y"] - 1; P = probe(x["addr"], x["date"], np.datetime64(a.cutoff))
        if len(P) < N_PROBE: continue
        c = factor(a.method, e[P].mean(), a.shrink); d = x["date"]; at = lambda m: month(a.cutoff, int(m)) + np.timedelta64(15 if m % 1 else 0, "D")
        first = (d >= at(0)) & (d < at(6))
        for gap in range(6, 31, 3):
            w = (d >= at(gap+1.5)) & (d < at(gap+4.5))
            if first.sum() >= 30 and w.sum() >= 30: out.append(dict(price=price, cutoff=a.cutoff, hub=a.hub, gap=gap, change=(e[w].mean()-e[first].mean())/c))
    return pd.DataFrame(out)

# ---------------------------------------------------------------- Section 4.5, short horizon
REGION = {**dict.fromkeys("Taipei Nangang Banqiao Songshan Keelung Yilan Hsinchu Yingge Taoyuan".split() + ["Fu Jen University", "Daan Forest Park"], "North"),
          **dict.fromkeys(["Miaoli", "Taichung", "Songzhu", "Wenxin Forest Park", "Changhua", "Yunlin"], "Central"),
          **dict.fromkeys(["Chiayi", "Tainan", "Gangshan", "Zuoying", "Kaohsiung", "Central Park", "Pingtung"], "South"), "Hualien": "East", "Taitung": "East"}
class Regional:
    """Rolling hedonic index: log price on attributes, hub effects and quarter dummies over four quarters; the last step is chained.
    Quarters with fewer than 30 sales by other units in the region take the growth of the national index."""
    ROLL, LAG, MIN = 4, 2, 30
    def __init__(self):
        f = frame(); o = f["o"]; self.U = f["units"]; q = pd.PeriodIndex(o.date, freq="Q").map(lambda p: p.ordinal).to_numpy(); self.q0 = q.min(); q = q - self.q0; self.T = q.max() + 1
        X = np.column_stack([np.log(o.main_area), np.log(o.land), o.age, o.age**2/100, o.floor, o.bedrooms.clip(0, 10), o.living.clip(0, 10), o.hub_km, o.parking]); X = (X - X.mean(0))/X.std(0)
        y = np.log(o.unit_price.to_numpy()); y = y - y.mean(); self.S = {}; self.k = X.shape[1]
        for u in self.U:
            for t in range(self.T):
                m = (f["hub"] == u) & (q == t); Z = np.column_stack([X[m], np.ones(m.sum()), y[m]]); self.S[u, t] = Z.T @ Z
        from .data import index_table
        n = index_table(); n = n.reindex(range(self.q0, self.q0+self.T)); self.nat = np.log(n.bfill().ffill().to_numpy()); self.memo = {}
    def levels(self, h, out):
        key = (REGION[h], frozenset(x for x in out if REGION[x] == REGION[h]))
        if key in self.memo: return self.memo[key]
        us = [u for u in self.U if REGION[u] == key[0] and u not in key[1]]; L = np.zeros(self.T); k = self.k; g = len(us)
        for t in range(1, self.T):
            n = lambda s: sum(self.S[u, s][k, k] for u in us); step = self.nat[t] - self.nat[t-1]
            if us and min(n(t), n(t-1)) >= self.MIN:
                w = list(range(max(0, t-self.ROLL+1), t+1)); D = k + g + len(w) - 1; A = np.zeros((D, D)); b = np.zeros(D)
                for iu, u in enumerate(us):
                    for iw, s in enumerate(w):
                        Z = self.S[u, s]; idx = [*range(k), k+iu] ; B = np.zeros((k+1, k+1)); B = Z[:k+1, :k+1]; A[np.ix_(idx, idx)] += B; b[idx] += Z[:k+1, k+1]
                        if iw: j = k+g+iw-1; A[j, idx] += B[k]; A[idx, j] += B[k]; A[j, j] += B[k, k]; b[j] += Z[k, k+1]
                c = np.linalg.lstsq(A + 1e-8*np.eye(D), b, rcond=None)[0]; tail = np.r_[0, c[k+g:]]; step = tail[-1] - tail[-2]
            L[t] = L[t-1] + step
        self.memo[key] = L; return L
    def ratio(self, h, out, dates, cut):
        L = self.levels(h, out); i = lambda d: np.clip(pd.PeriodIndex(d, freq="Q").map(lambda p: p.ordinal).to_numpy() - self.q0 - self.LAG, 0, self.T-1)
        return np.where(dates < np.datetime64(cut), 1.0, np.exp(L[i(dates)] - L[i(pd.DatetimeIndex([cut]))[0]]))

def national_ratio(dates, cut):
    from .data import lagged_index
    return np.where(dates < np.datetime64(cut), 1.0, lagged_index(dates)/lagged_index(pd.DatetimeIndex([cut]))[0])

def short_horizon():
    """Validation in months 0-6, use in months 6-12, one round, d = d_pred pooled over three past 12-month market periods."""
    W, SE = ((0, 6),), (6, 12); reg = Regional(); U = frame()["units"]; out = []; memo = {}
    def summary(u, t, p, held, index):
        d = unit(u)["date"]; r = 1.0 if index == "none" else national_ratio(d, t) if index == "national" else reg.ratio(u, held, d, t)
        return imitate(u, t, p*r, windows=W, sealed=SE)
    for index in ("regional", "national", "none"):
        for cut in CUTOFFS:
            past = [str((pd.Timestamp(cut) - pd.DateOffset(years=k)).date()) for k in (1, 2, 3)]
            for h in U:
                S = []
                for t in past:
                    for g in U:
                        if g == h: continue
                        key = f"{h}|{g}" if U.index(h) < U.index(g) else f"{g}|{h}"
                        s = summary(g, t, vector(f"inner12_nominal_{t}", key, g), {h, g}, index)
                        if s["ok"]: S.append(s)
                t = summary(h, cut, vector(f"outer_reference_nominal_{cut}", h, h), {h}, index)
                for active in (0, 50, 100, 200):
                    T = [s for s in S if len(s["V"][0]) >= active]
                    if len(t["V"][0]) < active: continue
                    if len(T) < 5: continue
                    r = rules_from(T); d = d_pred(r["D"]); x = unit(h); p = (t["e"] + 1)*x["y"]
                    case = dict(addr=x["addr"], day=x["date"].astype("datetime64[D]").astype(int), y=x["y"], p=p, P=t["P"], V=t["V"], ends=[int(month(cut, 6).astype("datetime64[D]").astype(int)) - 1], E=t["E"])
                    for delta in (.15, .20):
                        q = stage_b(case, d if np.isfinite(d) else 9., m_min(d, r["sigma"], delta, rounds=1) if np.isfinite(d) else None, method=r["method"], shrink=r["shrink"], rho=r["rho"], rounds=1)
                        q["log"].append(("read", "E", t["E"])); assert not check(case, q["log"])
                        z = q["rounds"][-1] if q["rounds"] else {}
                        out.append(dict(index=index, active=active, delta=delta, cutoff=cut, hub=h, n_source=len(T), d=d, eligible=len(t["V"][0]), n_use=len(t["E"]), decision=q["decision"], code=q["code"], U=z.get("U", np.nan), labels=z.get("k", np.nan),
                                        drift=largest_drift(t, r["method"], r["shrink"]) if t["ok"] else np.nan, bias=sealed(case, z["c"])[0] if q["decision"] == "Release" else np.nan))
        print(f"  short horizon: {index} index done", flush=True)
    return pd.DataFrame(out)

def early_probe(u, cut):
    x = unit(u); return probe(x["addr"], x["date"], np.datetime64(cut) - np.timedelta64(60, "D"))

def random_probe(draw):
    """30 labels at random from the 12 months before the cut-off, at most two per address."""
    def f(u, cut):
        x = unit(u); i = np.flatnonzero((x["date"] >= month(cut, -12)) & (x["date"] < np.datetime64(cut)))
        rng = np.random.default_rng([SEED, draw, frame()["units"].index(u), int(cut[:4])]); i = rng.permutation(i); i = i[cap_mask(x["addr"][i])][:N_PROBE]
        return np.sort(i)
    return f
