"""Second checker of Stage B, interference tests and simulation agreement (Section 4.1). Run from the repository root.

  python -m checks.check_independent                 (random inputs only; no models needed, about 5 min)
  python -m checks.check_independent --real          (also the 3640 audits of real data; needs python -m src.models outer_reference)
  python -m checks.check_independent --quick         (one tenth of the random inputs)

1. Traced reads. The price vector is replaced by an object that records every access, so reads do not depend on the program's own log.
2. Replay. `replay` is a second implementation of Stage B, written from Algorithm 1. It shares no code with src/audit.py. It recomputes the label
   choice, calibration factors, statistics, gates, decision and reason code, and the exact sequence of reads that the algorithm allows.
3. Interference. The prices of E, or those of validation set V_j and everything later, are replaced by noise. Nothing that is decided before
   those prices may be read is allowed to change. One test for E per audit, and one for every validation set that was tested.
4. Role conflict. Three probe records are also placed in E. Step B1 must return O5 before any price is read. The same inputs are then run with
   the check of step B1 disabled, which shows what the check prevents.
5. Agreement of Stage B with Equation (2) at a bias of +tau, with and without the stopping rule of step B5; single-round rate with 10 million
   repetitions; exact power with the t quantile.
"""
import sys, json, math, statistics as st, numpy as np, pandas as pd
from scipy.stats import t as tdist, norm, nct, beta
from src.config import *
from src.audit import stage_b, m_min
from src import synthetic as S

OUT = ROOT/"output/error_control"
class Traced:
    """Price vector that records the indices of every read. Any access other than y[integer array] fails."""
    def __init__(self, y): self._y = np.asarray(y, float); self.reads = []
    def __getitem__(self, i):
        i = np.asarray(i); assert i.ndim == 1 and i.dtype.kind in "iu"
        self.reads.append(i.copy()); return self._y[i]
    def __len__(self): raise TypeError("only indexed reads are allowed")

def ranks(v):
    """Average ranks."""
    o = np.argsort(v, kind="stable"); s = v[o]; first = np.r_[True, s[1:] != s[:-1]]; g = np.cumsum(first) - 1; n = np.bincount(g); end = np.cumsum(n)
    r = np.empty(len(v)); r[o] = (end - (n - 1)/2)[g]; return r

def replay(case, d, mmin, method, shrink, rho, tau, alpha, rounds, gates, stop):
    """Algorithm 1, steps B1 to B5. Returns decision, code, per-round values and the allowed reads."""
    y, p, addr, day = case["y"], case["p"], case["addr"], case["day"]; reads, info = [], []
    out = lambda a, b: dict(decision=a, code=b, rounds=info, reads=reads)
    roles = [[int(i) for i in s] for s in (case["P"], *case["V"], case["E"])]; recs = [i for s in roles for i in set(s)]; adrs = [a for s in roles for a in {int(addr[i]) for i in s}]
    if len(recs) != len(set(recs)) or len(adrs) != len(set(adrs)): return out("Observe", "O5")      # B1: a record or address in two roles
    if mmin is None or d >= tau: return out("Observe", "O1")
    P = [int(i) for i in case["P"]]
    if len(P) < 30: return out("Observe", "O2")
    reads.append(P); C = list(P); E = {int(i) for i in case["E"]}; Ea = {int(addr[i]) for i in E}; seen, seen_a, losses = set(P), {int(addr[i]) for i in P}, []
    for j in range(rounds):
        bias = math.fsum(p[i]/y[i] - 1 for i in C)/len(C); c = {"none": 1., "level": 1 + bias, "eb": 1 + shrink*bias}[method]
        v, A = [], set(); ok = False
        for i in case["V"][j]:                                                     # labels in date order until k_eff >= m_min; no price is used
            v.append(int(i)); A.add(int(addr[i])); k = len(v); ke = k/(1 + (k/len(A) - 1)*rho)
            if ke >= max(mmin, 2) - 0.0: ok = True; break
        if not ok: info.append(dict(c=c, chosen=None)); return out("Observe", "O2")
        info.append(dict(c=c, chosen=v))
        if max(int(day[i]) for i in v) > case["ends"][j]: return out("Observe", "O2")
        if set(v) & seen or A & seen_a or set(v) & E or A & Ea: return out("Observe", "O5")
        reads.append(v); q_ = p[v]/c; e = q_/y[v] - 1; a = np.abs(e); b = math.fsum(e)/k; s = math.sqrt(math.fsum((e - b)**2)/(k-1)); se = s/math.sqrt(ke)
        if not se > 1e-12: return out("Observe", "O2")
        q = float(tdist.ppf(1 - alpha/rounds, ke - 1)); mare = math.fsum(a)/k; ub = mare + q*math.sqrt(math.fsum((a - mare)**2)/(k-1))/math.sqrt(ke)
        slope = float(np.polyfit(q_/q_.mean(), y[v]/q_.mean(), 1)[0]) if np.ptp(q_) > 0 else math.nan; rx, ry = ranks(q_), ranks(y[v]); sp = float(np.corrcoef(rx, ry)[0, 1]) if np.ptp(rx) and np.ptp(ry) else math.nan
        U = max(b + q*se, -b + q*se) + d; Q, G = ub <= .25, .75 <= slope <= 1.25 and sp >= .60; info[-1].update(b=b, se=se, U=U, mare_ub=ub, slope=slope, spearman=sp, Q=Q, S=G, margin=min(abs(U-tau), abs(ub-.25), abs(slope-.75), abs(slope-1.25), abs(sp-.6)))
        if U <= tau and (not gates or (Q and G)): return out("Release", "")
        if j == rounds - 1: return out("Observe", "O4")
        if stop and j and mare > .99*min(losses): return out("Observe", "O3")
        losses.append(mare); seen |= set(v); seen_a |= A; C += v

def compare(case, kw):
    """Run Stage B with traced prices and compare it with the replay. Returns the list of differences, the result and the trace."""
    T = Traced(case["y"]); r = stage_b(dict(case, y=T), **kw); x = replay(case, **kw); bad = []
    if (r["decision"], r["code"]) != (x["decision"], x["code"]): bad.append(f"decision {r['decision']} {r['code']} / {x['decision']} {x['code']}")
    if [sorted(i.tolist()) for i in T.reads] != [sorted(i) for i in x["reads"]]: bad.append("reads")
    if set(np.concatenate(T.reads).tolist() if T.reads else []) & set(case["E"].tolist()): bad.append("sealed price read before the decision")
    if (r["model"] != "source") != (r["decision"] == "Release"): bad.append("returned model")
    logged = [e[2] for e in r["log"] if e[0] == "read"]
    if len(logged) != len(T.reads) or any(not np.array_equal(a, b) for a, b in zip(logged, T.reads)): bad.append("program log differs from the trace")
    cs = [e[2] for e in r["log"] if e[0] == "freeze"]
    if not np.allclose(cs, [i["c"] for i in x["rounds"]], rtol=1e-9): bad.append("calibration factor")
    for a, b in zip(r["rounds"], [i for i in x["rounds"] if "U" in i]):
        for k in ("b", "se", "U", "mare_ub", "slope", "spearman"):
            if not np.isclose(a[k], b[k], rtol=1e-7, atol=1e-9, equal_nan=True): bad.append(k)
        if (a["Q"], a["S"]) != (b["Q"], b["S"]): bad.append("gate")
    return bad, r, x

def interference(case, kw, rng):
    """Number of tests and of failures for one audit."""
    r = stage_b(case, **kw); fr = [e[2] for e in r["log"] if e[0] == "freeze"]; rd = [e for e in r["log"] if e[0] == "read"]; n = bad = 0
    def noisy(sets): y = case["y"].copy(); i = np.unique(np.concatenate(sets)); y[i] = y[i]*np.exp(rng.normal(0, 1, len(i))); return dict(case, y=y)
    q = stage_b(noisy([case["E"]]), **kw); n += 1; bad += (q["decision"], q["code"], [e[2] for e in q["log"] if e[0] == "freeze"], [z["U"] for z in q["rounds"]]) != (r["decision"], r["code"], fr, [z["U"] for z in r["rounds"]])
    for j in range(len(r["rounds"])):
        q = stage_b(noisy([*case["V"][j:], case["E"]]), **kw); f2 = [e[2] for e in q["log"] if e[0] == "freeze"]; r2 = [e for e in q["log"] if e[0] == "read"]; n += 1
        bad += not (f2[:j+1] == fr[:j+1] and [z["U"] for z in q["rounds"][:j]] == [z["U"] for z in r["rounds"][:j]] and all(np.array_equal(a[2], b[2]) for a, b in zip(r2[:j+2], rd[:j+2])))
    return n, bad

def random_kw(rng, m, rho): return dict(d=float(rng.choice([0, .02])), mmin=m, method=str(rng.choice(["none", "level", "eb"])), shrink=.9, rho=rho, tau=TAU, alpha=ALPHA, rounds=J, gates=bool(rng.random() < .5), stop=True)

def random_inputs(n, n_inter, n_break):
    rng = np.random.default_rng([SEED, 21]); res = dict(inputs=n, violations=0, release=0, interference_tests=0, interference_failures=0, smallest_margin=9.); ex = []
    for i in range(n):
        f = None if rng.random() < .5 else str(rng.choice(S.FAULTS)); c, m, rho = S.random_case(rng, f)
        if f == "se":
            for v in (*c["V"], c["P"]): c["p"][v] = c["y"][v]*1.02
        kw = random_kw(rng, m, rho); bad, r, x = compare(c, kw); res["violations"] += bool(bad); res["release"] += r["decision"] == "Release"; ex += [(i, f, bad)] if bad else []
        for q in x["rounds"]: res["smallest_margin"] = min(res["smallest_margin"], q.get("margin", 9.))
        if i < n_inter: a, b = interference(c, kw, rng); res["interference_tests"] += a; res["interference_failures"] += b
    stopped = read = k = warn = 0
    for i in range(n_break):                                                       # a probe record also in E
        c, m, rho = S.random_case(rng); c["E"] = np.r_[c["P"][:3], c["E"]]; kw = random_kw(rng, m, rho)
        bad, r, _ = compare(c, kw); stopped += (r["decision"], r["code"]) == ("Observe", "O5") and not bad; read += any(e[0] == "read" for e in r["log"]); res["violations"] += bool(bad)
        T = Traced(c["y"]); r = stage_b(dict(c, y=T), **kw, off=("roles",))
        k += bool(set(np.concatenate(T.reads).tolist()) & set(c["E"].tolist())); warn += r["code"] == "O5"
    res.update(role_conflict_inputs=n_break, role_conflict_returned_O5=stopped, role_conflict_price_read=read, without_check_sealed_price_read=k, without_check_warnings=warn, first_violations=ex[:5]); return res

def real_data():
    from src import experiments as X
    from src.models import vector
    A = pd.read_csv(DATA/"stage_a.csv"); D = pd.read_csv(DATA/"decisions.csv", keep_default_na=False).set_index(["price", "cutoff", "hub", "drift", "delta"]); U = pd.read_csv(DATA/"unit_dates.csv").set_index(["price", "cutoff", "hub"])
    rng = np.random.default_rng([SEED, 22]); res = dict(audits=0, violations=0, decisions_differing_from_published=0, interference_tests=0, interference_failures=0); ex = []
    for _, a in A.iterrows():
        c = X.make_case(a.hub, a.cutoff, vector(f"outer_reference_{a.price}_{a.cutoff}", a.hub, a.hub)); base = dict(method=a.method, shrink=a.shrink, rho=a.rho, tau=TAU, stop=True); jobs = []
        for dn, col in X.DRIFT.items():
            d = 0. if col is None else a[col]; ok = np.isfinite(d)
            for de in (.10, .15, .20): jobs.append(((dn, de), dict(base, d=d if ok else 9., mmin=m_min(d, a.sigma, de) if ok else None, alpha=ALPHA, rounds=J, gates=True)))
        jobs += [("one_round", dict(base, d=0., mmin=m_min(0, a.sigma), alpha=ALPHA/J, rounds=1, gates=False)), ("bias_only", dict(base, d=0., mmin=m_min(0, a.sigma), alpha=ALPHA, rounds=J, gates=False))]
        for k, kw in jobs:
            bad, r, _ = compare(c, kw); res["audits"] += 1; res["violations"] += bool(bad); ex += [(a.price, a.cutoff, a.hub, str(k), bad)] if bad else []
            key = (a.price, a.cutoff, a.hub); pub = tuple(D.loc[(*key, *k), ["decision", "code"]]) if isinstance(k, tuple) else U.loc[key, f"code_{k}"]
            res["decisions_differing_from_published"] += ((r["decision"], r["code"]) if isinstance(k, tuple) else (r["code"] or "Release")) != pub
            if k in (("zero", .10), "bias_only"): n, b = interference(c, kw, rng); res["interference_tests"] += n; res["interference_failures"] += b
    res["first_violations"] = ex[:5]; return res

def simulations(reps, big):
    """Stage B at a deployment bias of exactly +tau (independent normal errors, three rounds of 100 labels, d = 0)."""
    rng = np.random.default_rng([SEED, 23]); k, n = 100, 30 + 3*100; P = np.arange(30); V = [np.arange(30 + 100*j, 130 + 100*j) for j in range(J)]; E = np.array([n]); addr = day = np.arange(n + 1); q = float(tdist.ppf(1 - ALPHA/J, k-1)); hit = stop = same = 0
    y = np.ones(n + 1)
    for _ in range(reps):
        p = np.r_[np.ones(30), 1 + TAU + .245*rng.standard_normal(300), 1.]; c = dict(addr=addr, day=day, y=y, p=p, P=P, V=V, ends=[10**9]*J, E=E); kw = dict(d=0., mmin=100., method="none", rho=0., gates=False)
        a = stage_b(c, stop=False, **kw)["decision"] == "Release"; x = p[30:330].reshape(J, k) - 1; eq2 = bool((np.abs(x.mean(1)) + q*x.std(1, ddof=1)/k**.5 <= TAU).any()); hit += a; same += a == eq2; stop += stage_b(c, stop=True, **kw)["decision"] == "Release"
    q1 = float(tdist.ppf(1 - ALPHA, k-1)); m = 0
    for s in range(0, big, 10**6): z = rng.standard_normal(10**6); s_ = np.sqrt(rng.chisquare(k-1, 10**6)/(k-1)); m += int((np.abs(TAU + .245*z/10) + q1*.245*s_/10 <= TAU).sum())
    qn, z, sg = norm.ppf(1 - ALPHA/J), norm.ppf(1 - ETA), .245
    def power(n, d): h = math.sqrt(n)/sg; return float(nct.cdf(-tdist.ppf(1 - ALPHA/J, n-1), n-1, -(DELTA - d)*h))      # the farther limit is negligible
    pw = {}
    for d in (0., .02, .05):
        n0 = math.ceil(((qn + z)*sg/(DELTA - d))**2); n1 = n0
        while power(n1, d) < .95: n1 += 1
        pw[f"d={d:.2f}"] = dict(labels_equation_5=n0, exact_pass_rate=round(power(n0, d), 4), labels_for_0_95=n1)
    return dict(repetitions=reps, agreement_with_equation_2=same, rate_all_rounds=hit/reps, rate_with_stopping_rule=stop/reps, exact_rate_1_3_5_rounds=[round(1 - (1 - ALPHA/j)**j, 4) for j in (1, 3, 5)],
                single_round_repetitions=big, single_round_rate=m/big, single_round_interval=[round(float(beta.ppf(.025, m, big-m+1)), 4), round(float(beta.ppf(.975, m+1, big-m)), 4)], power=pw)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); s = 10 if "--quick" in sys.argv else 1; f = OUT/"second_checker.json"; R = json.loads(f.read_text()) if f.exists() else {}
    R["random_inputs"] = random_inputs(20_000//s, 3_000//s, 2_000//s); print(json.dumps(R["random_inputs"], indent=1), flush=True)
    R["simulations"] = simulations(100_000//s, 10_000_000); print(json.dumps(R["simulations"], indent=1), flush=True)
    if "--real" in sys.argv: R["real_data"] = real_data(); print(json.dumps(R["real_data"], indent=1), flush=True)
    f.write_text(json.dumps(R, indent=1))
    bad = sum(R[k].get(q, 0) for k in ("random_inputs", "real_data") if k in R for q in ("violations", "interference_failures", "decisions_differing_from_published")); print("FAILED" if bad else "PASSED"); sys.exit(bool(bad))
