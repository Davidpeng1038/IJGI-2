"""Section 4.1: random-input tests, guard removal, false-release simulation, power and monitoring."""
import numpy as np, pandas as pd
from scipy.stats import norm, t as tdist
from .config import *
from .audit import stage_b, check, m_min, GUARDS

FAULTS = ("late", "record", "address", "sealed", "probe_sealed", "size", "se", "probe")

def random_case(rng, fault=None):
    mmin = rng.uniform(20, 60); rho = rng.uniform(0, .6); nv = int(mmin * rng.uniform(1.7, 2.4)) + 4
    sizes = [N_PROBE] + [nv]*J + [60]; n = sum(sizes); addr = np.empty(n, int); day = np.empty(n, int); a0 = 0; pos = 0; R = []
    for r, k in enumerate(sizes):                                      # one or two labels per address
        two = rng.random(k) < .35; a = a0 + np.cumsum(~np.r_[False, two[1:] & ~two[:-1]]); a0 = a[-1] + 1
        idx = np.arange(pos, pos+k); addr[idx] = a; pos += k; R.append(idx)
        day[idx] = np.sort(rng.integers(-300, 0, k) if r == 0 else rng.integers(183*(r-1), 183*r, k) if r <= J else rng.integers(550, 1100, k))
    level = rng.normal(0, .25); drift = np.r_[0, rng.normal(0, .06, J+1)]
    y = np.exp(rng.normal(11.5, .55, n)); e = level + np.repeat(drift, sizes) + rng.normal(0, rng.uniform(.08, .22), n)
    p = y * np.clip(1 + e, .2, None)
    P, *V, E = R; V = [v.copy() for v in V]; ends = [183*(j+1) - 1 for j in range(J)]; j = rng.integers(J); m = max(1, int(mmin//8))
    if fault == "late": day[V[j][:m]] = ends[j] + rng.integers(1, 90, m)
    if fault == "record": V[j][:m] = (P if j == 0 else V[j-1])[:m]
    if fault == "address": addr[V[j][:m]] = addr[(P if j == 0 else V[j-1])[:m]]
    if fault == "sealed": E = E.copy(); E[:m] = V[j][:m]           # wrong role table: V records also sealed
    if fault == "probe_sealed": E = np.r_[P[:m], E]                  # wrong role table: P records also sealed
    if fault == "size": V[j] = V[j][:max(2, int(mmin*.5))]
    if fault == "se": p[V[j]] = y[V[j]] * 1.02
    if fault == "probe": P = P[:rng.integers(3, N_PROBE)]
    return dict(addr=addr, day=day, y=y, p=p, P=P, V=V, ends=ends, E=E), mmin, rho

def run_one(rng, fault, off=()):
    c, m, rho = random_case(rng, fault)
    if fault == "se":                                                  # constant ratio also after calibration
        for v in c["V"]: c["p"][v] = c["y"][v] * 1.02
        c["p"][c["P"]] = c["y"][c["P"]] * 1.02
    r = stage_b(c, d=float(rng.choice([0, .02])), mmin=m, rho=rho, method=str(rng.choice(["none", "level", "eb"])), shrink=.9, gates=bool(rng.random() < .5), off=off)
    r["log"].append(("read", "E", c["E"]))
    return r, check(c, r["log"])

def invariants(n=20_000, n_off=4_000):
    rng = np.random.default_rng(SEED); rows = []
    k = dict(Release=0, Observe=0); viol = core = 0; by = {}
    for i in range(n):
        f = None if rng.random() < .5 else str(rng.choice(FAULTS)); r, b = run_one(rng, f)
        k[r["decision"]] += 1; viol += bool(b); core += any(not s.startswith("(vi)") for s in b); by[f or "none"] = by.get(f or "none", 0) + (r["decision"] == "Release")
    rows.append(("None (complete program)", n, k["Release"], k["Observe"], viol, core))
    FAULT = dict(roles="probe_sealed")                                 # fault injected to test a safeguard; otherwise the one of the same name
    for off in [(g,) for g in GUARDS] + [("roles", "record"), ("roles", "address"), ("roles", "sealed"), ("roles", "record", "address")]:
        k = dict(Release=0, Observe=0); viol = core = 0
        for i in range(n_off):
            r, b = run_one(rng, FAULT.get(off[0], off[0]) if len(off) == 1 else off[1], off); k[r["decision"]] += 1; viol += bool(b); core += any(not s.startswith("(vi)") for s in b)
        rows.append((" + ".join(off), n_off, k["Release"], k["Observe"], viol, core))
    return pd.DataFrame(rows, columns=["safeguard_disabled", "inputs", "release", "observe", "inputs_with_violation", "inputs_violating_i_to_v"])

def false_release(rng, reps=100_000, rounds=3, k=100, sigma=.245, normal=False, drift=0., bound=0., within=None, project=None, heavy=False,
                  exceed=None, alpha=ALPHA, tau=TAU, chunk=10_000):
    """Least favourable configuration: |deployment bias| at tau, drift towards zero, gates off, all rounds executed."""
    a = alpha/rounds; hit = 0
    for s in range(0, reps, chunk):
        n = min(chunk, reps - s); shape = (n, rounds, k)
        z = rng.standard_normal(shape, dtype=np.float32) if not heavy else (rng.standard_t(3, shape)/np.sqrt(3)).astype(np.float32)
        ke = k
        if within is not None:
            rho, corrected = within; u = np.repeat(rng.standard_normal((n, rounds, k//2), dtype=np.float32), 2, axis=2)
            z = np.sqrt(rho)*u + np.sqrt(1-rho)*z; ke = k/(1+rho) if corrected else k
        if project is not None:
            u = np.repeat(rng.standard_normal((n, rounds, k//10), dtype=np.float32), 10, axis=2); z = np.sqrt(project)*u + np.sqrt(1-project)*z
        mu = np.full((n, rounds), tau - drift)
        if exceed == "together": mu = np.where(rng.random((n, 1)) < .10, -10., tau - bound) * np.ones((1, rounds)); 
        if exceed == "independent": mu = np.where(rng.random((n, rounds)) < .10, -10., tau - bound)
        gone = mu == -10.; mu = np.where(gone, 0., mu)                  # an exceeded bound: validation bias near zero, use biased
        b = mu + sigma*z.mean(2, dtype=np.float64); se = sigma*z.std(2, ddof=1, dtype=np.float64)/np.sqrt(ke)
        q = norm.ppf(1-a) if normal else tdist.ppf(1-a, ke-1)
        hit += (np.abs(b) + q*se + bound <= tau).any(1).sum()
    return hit/reps

def table5(reps=100_000):
    S = [("Independent normal errors, normal quantile", dict(rounds=1, normal=True), None), ("Independent normal errors", dict(rounds=1), .05),
         ("Independent normal errors", {}, .05), ("Independent normal errors", dict(rounds=5), .05),
         ("Drift equal to a bound of 0.05", dict(k=150, drift=.05, bound=.05), .05), ("30 labels, normal quantile", dict(k=30, normal=True), None),
         ("30 labels", dict(k=30), .05), ("Within-address correlation 0.3, corrected", dict(within=(.3, True)), .05),
         ("Within-address correlation 0.3, ignored", dict(within=(.3, False)), None), ("Project-level correlation 0.05, ignored", dict(project=.05), None),
         ("Project-level correlation 0.10, ignored", dict(project=.10), None), ("Heavy-tailed errors, t3", dict(heavy=True), None),
         ("Drift of 0.10, bound set to 0", dict(drift=.10), None), ("Same drift, included in the bound", dict(drift=.10, bound=.10), .05),
         ("Bound exceeded with probability 0.10, in all rounds together", dict(bound=.05, exceed="together"), .15),
         ("Bound exceeded with probability 0.10, rounds independent", dict(bound=.05, exceed="independent"), 1 - .9**3 + .05)]
    out = []
    for i, (n, kw, b) in enumerate(S):
        r = false_release(np.random.default_rng([SEED, i]), reps, **kw)
        out.append((n, kw.get("rounds", 3), kw.get("k", 100), r, b)); print(f"  table 5: {n}: {r:.3f}", flush=True)
    return pd.DataFrame(out, columns=["scenario", "rounds", "labels", "rate", "bound"])

def power(reps=100_000, sigma=.245):
    rng = np.random.default_rng([SEED, 99]); out = []
    for d in (0, .02, .05):
        m = int(np.ceil(m_min(d, sigma))); b = np.empty(reps)
        b = (TAU - DELTA) + sigma/np.sqrt(m)*rng.standard_normal(reps); s = sigma*np.sqrt(rng.chisquare(m-1, reps)/(m-1))
        out.append((d, m, float((np.abs(b) + tdist.ppf(1-ALPHA/J, m-1)*s/np.sqrt(m) + d <= TAU).mean())))
    return pd.DataFrame(out, columns=["drift_bound", "labels_required", "pass_rate"])

def monitoring(reps=10_000, T=24, nw=30, am=.05, sigma=.245):
    rng = np.random.default_rng([SEED, 98]); z = norm.ppf(1 - am/(2*T))
    def go(bias):
        b = bias + sigma/np.sqrt(nw)*rng.standard_normal((reps, T)); se = sigma*np.sqrt(rng.chisquare(nw-1, (reps, T))/(nw-1))/np.sqrt(nw)
        return np.abs(b) - z*se > TAU
    un = go(np.zeros(T)); g = .02*np.arange(1, T+1); gr = go(g); first = gr.argmax(1) + 1
    return pd.DataFrame([("unbiased", un.any(1).mean(), np.nan), ("bias grows 0.02 per period", gr.any(1).mean(), float(np.median(first[gr.any(1)] - 10)))],
                        columns=["scenario", "suspended_share", "median_periods_after_tau"])
