"""Checks of the error control (post hoc): Tables S15, S16 and S17 of the Supplementary Materials. Run from the repository root.

  python -m src.models outer_reference        (260 outer models, about 8 min on 2 cores; cached)
  python -m analyses.run_error_control                 (everything, about 4 min)
  python -m analyses.run_error_control S15 S16         (selected parts: S15, S16, S17, short; S15 needs no models)

S15  Miscalibrated releases per audit and per release for every rule (d = 0), with bootstrap intervals over units.
S16  Exceedance of the drift bounds by cut-off date and by size of the bound, with Clopper-Pearson intervals. Last column: unit-dates at which
     D - d is larger than 1.645 standard errors of D (Equation 6). SE(D)^2 is the sum of the squared address-clustered standard errors of the
     sealed mean and of the mean of the window that gives the maximum. The calibration factor is taken as fixed.
S17  Upper confidence bounds for the mean on the side of overvaluation. The lower side always keeps the t quantile q, and no correction lowers q.
       bootstrap-t   minus the a-quantile of (m* - m)/se*                         (a = alpha/J)
       Hall          inverse of g(T) = T + G T^2/3 + G^2 T^3/27 + G/(6n), G the sample skewness, evaluated at the t quantile
       Chebyshev     sqrt(1/a - 1), applied to the estimated standard error
     Rates: for every unit-date with at least 200 validation labels, the real relative errors are rescaled by a constant to a mean of exactly
     +0.20 or +0.10, and samples of k labels are drawn independently. Decisions: all audits with d = 0 are repeated with each bound in the bias
     test. Gate Q keeps the t quantile; the bootstrap resamples whole addresses and uses address-clustered standard errors.
short  The two releases of the short-horizon setting (Section 4.5; active markets, regional index, April 2021) with each bound. The labels, the
     drift bound d and the validation mean come from output/spatial/short_horizon_clustering.csv; the calibration factor follows from that mean.
"""
import sys, numpy as np, pandas as pd
from scipy.stats import beta, t as tdist
from src.config import *
from src import audit, experiments as X
from src.io import save_table, DASH, num

OUT = ROOT/"output/error_control"; A1 = ALPHA/J; Z = 1.645
r = lambda n: pd.read_csv(DATA/f"{n}.csv")
def cp(k, n): return 100*k/n, (0. if k == 0 else 100*beta.ppf(.025, k, n-k+1)), (100. if k == n else 100*beta.ppf(.975, k+1, n-k))

# ------------------------------------------------------------------------------------------------ Table S15
def s15():
    U = r("unit_dates"); raw = []
    for p in PRICES:
        x, R, M, _ = X.outcome(U[U.price == p])
        for k, n in X.RULES + [("observe", "Always *Observe*")]:
            if k == "observe": raw.append(dict(price=p, rule=k, name=n, audits=len(x), released=0, miscalibrated=0, per_audit=0.)); continue
            one = np.ones(len(x)); a = X.boot_units(x.hub, lambda f: 100*f(M[k])/f(one))
            with np.errstate(all="ignore"): b = X.boot_units(x.hub, lambda f: 100*f(M[k])/f(R[k]))
            raw.append(dict(price=p, rule=k, name=n, audits=len(x), released=int(R[k].sum()), miscalibrated=int(M[k].sum()), per_audit=100*M[k].mean(), per_audit_low=a[0], per_audit_high=a[1], per_release=100*M[k].sum()/R[k].sum(), per_release_low=b[0], per_release_high=b[1]))
    T = pd.DataFrame(raw); T.to_csv(OUT/"two_error_rates.csv", index=False); T = T.set_index(["price", "rule"]); rows = []
    ci = lambda v, l, h: DASH if not np.isfinite(v) else "0" if not np.isfinite(l) else f"{v:.1f} ({l:.1f}–{h:.1f})"
    for k in T.loc["nominal"].index:
        row = [T.loc[("nominal", k), "name"]]
        for p in PRICES: a = T.loc[(p, k)]; row += [f"{a.miscalibrated}/{a.released}", ci(a.per_audit, a.per_audit_low, a.per_audit_high), ci(a.per_release, a.per_release_low, a.per_release_high)]
        rows.append(row)
    save_table(pd.DataFrame(rows, columns=["Rule", "Nominal: miscal./released", "Per audit, % (95% interval)", "Per release, % (95% interval)", "Deflated: miscal./released", "Per audit, % (95% interval) ", "Per release, % (95% interval) "]), "Table_S15_two_error_rates",
               "Table S15. Two error rates per release rule (119 audits per price variable; *d* = 0). Miscal.: miscalibrated releases. Per audit: miscalibrated releases divided by all audits. Per release: miscalibrated releases divided by releases. Percentile intervals from 10,000 bootstrap resamples of units. Post hoc analysis.", widths=[2.6, 1.1, 1.5, 1.5, 1.1, 1.5, 1.5])

# ------------------------------------------------------------------------------------------------ Table S16
def clustered_se(e, g):
    """Address-clustered standard error of a mean."""
    _, i = np.unique(g, return_inverse=True); G = i.max() + 1
    return np.sqrt(G/(G-1)*(np.bincount(i, weights=e - e.mean())**2).sum())/len(e) if G > 1 else np.inf

def drift_se():
    """Drift statistic of Equation (6) and its standard error at every unit-date."""
    from src.models import vector
    from src.stage_a import MIN_V
    out = []
    for _, a in r("stage_a").iterrows():
        c = X.make_case(a.hub, a.cutoff, vector(f"outer_reference_{a.price}_{a.cutoff}", a.hub, a.hub)); e = c["p"]/c["y"] - 1; E = c["E"]
        if len(c["P"]) < N_PROBE or len(E) < MIN_EVAL: continue
        C, best = c["P"], (-1., np.nan); s0 = clustered_se(e[E], c["addr"][E])
        for v in c["V"]:
            f = audit.factor(a.method, e[C].mean(), a.shrink)
            if len(v) >= MIN_V: best = max(best, (abs(e[E].mean() - e[v].mean())/f, np.hypot(s0, clustered_se(e[v], c["addr"][v]))/f))
            C = np.concatenate([C, v])
        out.append(dict(price=a.price, cutoff=a.cutoff, hub=a.hub, d90=a.d90, drift=best[0], se=best[1]))
    return pd.DataFrame(out)

def s16():
    D = drift_se(); D["exceeded"] = D.drift > D.d90; D["beyond"] = D.drift - D.d90 > Z*D.se; D.to_csv(OUT/"drift_exceedance_by_unit_date.csv", index=False)
    u = r("unit_dates"); u = u[(u.n_probe >= N_PROBE) & (u.n_sealed >= MIN_EVAL)].merge(D, on=["price", "cutoff", "hub"], suffixes=("", "_new")); assert len(u) == len(D) and np.allclose(u.drift_max, u.drift)
    rows = []; add = lambda n, g, k, m, z: rows.append([n, g, f"{k}/{m}", "{:.1f}% ({:.1f}–{:.1f}%)".format(*cp(k, m)), z])
    for p in PRICES:
        x = D[D.price == p]
        for c in CUTOFFS: y = x[x.cutoff == c]; add(f"90th percentile, {p} prices", f"April {c[:4]}", int(y.exceeded.sum()), len(y), int(y.beyond.sum()))
        add(f"90th percentile, {p} prices", "All cut-off dates", int(x.exceeded.sum()), len(x), int(x.beyond.sum()))
    S = r("short_horizon"); S = S[(S.active == 0) & np.isclose(S.delta, .2) & S.drift.notna()]
    for ix, n in (("regional", "regional index (primary)"), ("national", "national index"), ("none", "no index updating")):
        x = S[S["index"] == ix]; e = x.drift > x.d
        for g, m in (("All", x.d > -1), ("*d* < *τ*", x.d < TAU), ("*d* ≥ *τ*", x.d >= TAU)): add(f"Six months of use, {n}", g, int(e[m].sum()), int(m.sum()), DASH)
    T = pd.DataFrame(rows, columns=["Bound", "Unit-dates", "Exceeded", "Rate (95% interval)", "Excess beyond 1.645 standard errors"])
    save_table(T, "Table_S16_exceedance", "Table S16. Exceedance of drift bounds by cut-off date and by size of the bound. Nominal rates: 10% for the 90th percentile and 5% for the bound with six months of use. Clopper–Pearson intervals, which ignore dependence between unit-dates. Last column: unit-dates at which the drift exceeded the bound by more than 1.645 of its own standard errors, clustered by address. Post hoc analysis.", widths=[2.6, 1.3, .9, 1.6, 1.4])
    print(T.to_string(index=False))

# ------------------------------------------------------------------------------------------------ Table S17
BOUNDS = ("t", "bootstrap_t", "hall", "chebyshev"); LABEL = dict(t="*t* quantile (as specified)", bootstrap_t="Bootstrap-*t*", hall="Hall’s transformation", chebyshev="Chebyshev factor")
CHEB = np.sqrt(1/A1 - 1)

def hall(skew, n, q):
    """Multiplier h such that mean + h*se is Hall's upper bound; the t quantile replaces the normal one."""
    x = -q/np.sqrt(n); g = np.where(np.abs(skew) < 1e-8, 1e-8, skew)
    return -np.sqrt(n)*3/g*(np.cbrt(1 + g*(x - g/(6*n))) - 1)

def multipliers(x, W, q):
    """Upper-side multiplier of every bound for each row (sample) of x. W: resampling counts, k by B."""
    k = x.shape[1]; m = x.mean(1); c = x - m[:, None]; s = x.std(1, ddof=1)
    a = c @ W/k; v = (c**2) @ W/k - a**2; t = a/np.sqrt(np.maximum(v, 1e-300)/(k-1)); g = (c**3).mean(1)/((c**2).mean(1))**1.5
    return m, s/np.sqrt(k), dict(t=np.full(len(x), q), bootstrap_t=np.maximum(q, -np.quantile(t, A1, axis=1)), hall=np.maximum(q, hall(g, k, q)), chebyshev=np.full(len(x), max(q, CHEB)))

def rates(price, reps=4000, B=1999, ks=(100, 300)):
    from src.models import vector, frame
    out = []
    for i, cut in enumerate(CUTOFFS):
        for j, u in enumerate(frame()["units"]):
            c = X.make_case(u, cut, vector(f"outer_reference_{price}_{cut}", u, u)); v = np.concatenate(c["V"])
            if len(v) < 200: continue
            e = c["p"][v]/c["y"][v]; w = e/e.mean(); rng = np.random.default_rng([SEED, 17, PRICES.index(price), i, j]); row = dict(price=price, cutoff=cut, hub=u, labels=len(v))
            for k in ks:
                q = float(tdist.ppf(1 - A1, k-1)); W = rng.multinomial(k, np.full(k, 1/k), B).T.astype(float); m, se, H = multipliers(w[rng.integers(0, len(w), (reps, k))], W, q)
                for mean, tag in ((1 + TAU, "at_tau"), (1.10, "at_half_tau")):      # errors rescaled to a mean of +0.20 and +0.10; the multipliers do not change
                    b, s = mean*m - 1, mean*se; low = -b + q*s <= TAU
                    for n in BOUNDS: row[f"{n}_k{k}_{tag}"] = float((low & (b + H[n]*s <= TAU)).mean())
                    if tag == "at_tau": row[f"factor_k{k}"] = float(np.quantile((TAU - b)/(q*s), 1 - A1))      # multiple of q that would give the nominal rate
            out.append(row)
    return pd.DataFrame(out)

def patched(bound, B=1999):
    """round_stats with the corrected multiplier on the upper side of the bias test."""
    base = audit.round_stats
    def f(y, p, addr, rho, q_level):
        s = base(y, p, addr, rho, q_level)
        if bound == "t" or not s["se"] > 1e-12 or not np.isfinite(s["q"]): return s
        e = p/y - 1; n = len(e); q = s["q"]
        if bound == "chebyshev": h = np.sqrt(1/q_level - 1)
        elif bound == "hall": c = e - e.mean(); h = float(hall(np.array([(c**3).mean()/(c**2).mean()**1.5]), s["keff"], q)[0])
        else:
            _, i = np.unique(addr, return_inverse=True); G = i.max() + 1; c = e - e.mean(); S = np.bincount(i, weights=c); N = np.bincount(i).astype(float)
            W = np.random.default_rng([SEED, 18, n, int(1e6*abs(e.mean()))]).multinomial(G, np.full(G, 1/G), B).astype(float); nb = W @ N; m = W @ S/nb
            v = (W @ S**2 - 2*m*(W @ (S*N)) + m**2*(W @ N**2))*G/(G-1); h = -float(np.quantile(m/(np.sqrt(np.maximum(v, 1e-300))/nb), q_level))
        h = max(q, h); s["q"] = max(q, (max(abs(s["b"]) + q*s["se"], s["b"] + h*s["se"]) - abs(s["b"]))/s["se"]); return s      # U = max of the two sides; gate Q unchanged
    return f

def decisions():
    from src.models import vector
    base = audit.round_stats; out = []
    for _, a in r("stage_a").iterrows():
        c = X.make_case(a.hub, a.cutoff, vector(f"outer_reference_{a.price}_{a.cutoff}", a.hub, a.hub))
        for b in BOUNDS:
            audit.round_stats = patched(b)
            try: q = audit.stage_b(c, 0.0, audit.m_min(0, a.sigma), method=a.method, shrink=a.shrink, rho=a.rho)
            finally: audit.round_stats = base
            rel = q["decision"] == "Release"; out.append(dict(price=a.price, cutoff=a.cutoff, hub=a.hub, bound=b, release=rel, code=q["code"], bias=X.sealed(c, q["rounds"][-1]["c"])[0] if rel else np.nan, n_sealed=len(c["E"])))
    return pd.DataFrame(out)

def s17():
    N = pd.concat([rates(p) for p in PRICES]); N.to_csv(OUT/"tail_calibration_by_unit_date.csv", index=False); D = decisions(); D.to_csv(OUT/"decisions_by_bound.csv", index=False)
    z = D[(D.bound == "t") & (D.price == "nominal")].set_index(["cutoff", "hub"]).release; o = r("unit_dates"); o = o[o.price == "nominal"].set_index(["cutoff", "hub"]).rel_dmva; assert (z == o.reindex(z.index)).all()
    three = lambda x: 1 - (1 - x)**J; f = lambda v: "<0.1%" if v < .001 else f"{100*v:.1f}%"; rows, summ = [], []
    for p in PRICES:
        x = N[N.price == p]
        for b in BOUNDS: summ.append(dict(price=p, bound=b, unit_dates=len(x), **{f"{h}_k{k}": g(x[f"{b}_k{k}_at_tau"]).mean() for h, g in (("one_round", lambda s: s), ("three_rounds", three)) for k in (100, 300)}, **{f"passed_k{k}": x[f"{b}_k{k}_at_half_tau"].mean() for k in (100, 300)}, max_one_round_k100=x[f"{b}_k100_at_tau"].max(), max_one_round_k300=x[f"{b}_k300_at_tau"].max()))
        print(p, len(x), "unit-dates; multiple of the t quantile needed with 100 labels: median %.2f, largest %.2f" % (x.factor_k100.median(), x.factor_k100.max()))
    S = pd.DataFrame(summ); S.to_csv(OUT/"tail_calibration_summary.csv", index=False); print(S.round(4).to_string(index=False)); S = S[S.price == "nominal"].set_index("bound"); D = D[D.n_sealed >= MIN_EVAL]
    for b in BOUNDS:
        s = S.loc[b]; row = [LABEL[b], *[f(s[c]) for c in ("one_round_k100", "one_round_k300", "three_rounds_k100", "three_rounds_k300", "passed_k100", "passed_k300")]]
        for p in PRICES:
            x = D[(D.price == p) & (D.bound == b)]; t = D[(D.price == p) & (D.bound == "t")]; row.append(f"{int(x.release.sum())} ({int((x.bias.abs() > TAU).sum())})")
            print(p, b, "released", int(x.release.sum()), "lost", int((t.release.to_numpy() & ~x.release.to_numpy()).sum()), "gained", int((~t.release.to_numpy() & x.release.to_numpy()).sum()))
        rows.append(row)
    rows.append(["Nominal rate", f(A1), f(A1), "5.0%", "5.0%", DASH, DASH, DASH, DASH])
    save_table(pd.DataFrame(rows, columns=["Upper confidence bound", "Bias +0.20: one round, 100 labels", "One round, 300 labels", "Three rounds, 100 labels", "Three rounds, 300 labels", "Bias +0.10: passed, 100 labels", "Passed, 300 labels", "DMVA releases, nominal", "DMVA releases, deflated"]), "Table_S17_tail_calibration",
               "Table S17. Tail calibration with real relative errors (nominal prices, 81 unit-dates with at least 200 validation labels) and its effect on DMVA decisions. Bias +0.20: mean false-release rate at the tolerance, with *d* = 0; the values for three rounds assume independent rounds. Bias +0.10: mean share of candidates that pass the bias test in one round. DMVA releases: number released with *d* = 0, miscalibrated in brackets (119 unit-dates). Post hoc analysis.", widths=[2, 1.2, 1, 1, 1, 1.2, 1, 1, 1])
    print(pd.DataFrame(rows).to_string(index=False, header=False))

def short(cut="2021-04-11"):
    from src.models import vector
    from src.stage_a import unit
    T = pd.read_csv(OUT_SPATIAL/"short_horizon_clustering.csv"); T = T[(T["index"] == "regional") & T.variant.str.startswith("Address, Equation (3)") & (T.decision == "Release")]; reg = X.Regional(); out = []
    for _, a in T.iterrows():
        x = unit(a.hub); p = vector(f"outer_reference_nominal_{cut}", a.hub, a.hub)*reg.ratio(a.hub, {a.hub}, x["date"], cut); v = X.assign(x["addr"], x["date"], cut, windows=((0, 6),), sealed=(6, 12))[1][0][:int(a.k)]
        y, q, g = x["y"][v], p[v], x["addr"][v]; c = (q/y).mean()/(1 + a.b); m = len(v)/len(np.unique(g)); s = (q/c/y - 1).std(ddof=1); ke = (s/a.se)**2; rho = (len(v)/ke - 1)/(m - 1)      # rho_c of the audit, from its standard error
        for b in BOUNDS:
            z = patched(b)(y, q/c, g, rho, ALPHA); out.append(dict(hub=a.hub, labels=len(v), d=a.d, bound=b, mean=z["b"], se=z["se"], U=abs(z["b"]) + z["q"]*z["se"] + a.d))
            if b == "t": assert abs(out[-1]["U"] - a.U) < 1e-6
    S = pd.DataFrame(out); S["release"] = S.U <= TAU; S.to_csv(OUT/"short_horizon_bounds.csv", index=False); print(S.round(3).to_string(index=False))

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); todo = sys.argv[1:] or ["S15", "S16", "S17", "short"]
    for n, f in (("S15", s15), ("S16", s16), ("S17", s17), ("short", short)):
        if n in todo: print(f"=== {n}", flush=True); f()
