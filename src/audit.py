"""Stage B of Algorithm 1, its statistics, and an independent checker for Proposition 2."""
import numpy as np
from functools import lru_cache
from scipy.stats import t as tdist, norm, rankdata
from .config import *

GUARDS = ("roles", "probe", "late", "size", "record", "address", "sealed", "se")

@lru_cache(None)
def tq(p, df): return float(tdist.ppf(p, df))

def keff(addr, rho):
    k = len(addr); m = k / max(len(np.unique(addr)), 1)
    return k / (1 + (m - 1) * rho) if k else 0.0

def prefix(addr, rho, need):
    """Smallest number of labels in date order with k_eff >= need (None if not reached). Reads no price."""
    if len(addr) == 0: return None
    first = np.zeros(len(addr), bool); first[np.unique(addr, return_index=True)[1]] = True
    k = np.arange(1, len(addr)+1); ke = k / (1 + (k/np.cumsum(first) - 1) * rho)
    i = np.flatnonzero(ke >= max(need, 2)); return int(i[0]) + 1 if len(i) else None

def m_min(d, sigma, delta=DELTA, alpha=ALPHA, rounds=J, eta=ETA, tau=TAU):
    """Equation (5); None when d >= delta."""
    if not d < delta - 1e-12: return None
    z = norm.ppf(1 - eta/2) if abs(delta - tau) < 1e-12 else norm.ppf(1 - eta)
    return ((norm.ppf(1 - alpha/rounds) + z) * sigma / (delta - d))**2

def factor(method, b, shrink):
    return 1.0 if method == "none" else 1 + b if method == "level" else 1 + shrink * b

def role_conflict(case):
    """Step B1: True if any two of P, V_1..V_J and E share a record or an address. Uses identifiers and addresses only; reads no price."""
    rec, adr = set(), set()
    for idx in (case["P"], *case["V"], case["E"]):
        r, a = set(idx.tolist()), set(case["addr"][idx].tolist())
        if r & rec or a & adr: return True
        rec |= r; adr |= a
    return False

def round_stats(y, p, addr, rho, q_level):
    e = p/y - 1; ke = keff(addr, rho)
    s = e.std(ddof=1) if len(e) > 1 else 0.0
    se = s / np.sqrt(ke) if ke > 0 else 0.0
    q = tq(round(1 - q_level, 10), ke - 1) if ke > 1 else np.inf
    a = np.abs(e); mare = a.mean()
    vp = p.var(); slope = np.cov(p, y, bias=True)[0, 1] / vp if vp > 0 else np.nan
    rp, ry = rankdata(p), rankdata(y); sp = np.corrcoef(rp, ry)[0, 1] if rp.std() > 0 and ry.std() > 0 else np.nan
    return dict(b=e.mean(), se=se, q=q, keff=ke, k=len(e), mare=mare, mare_ub=mare + q*a.std(ddof=1)/np.sqrt(ke) if len(e) > 1 else np.inf,
                slope=slope, spearman=sp)

def stage_b(case, d, mmin, method="level", shrink=1.0, rho=0.0, tau=TAU, alpha=ALPHA, rounds=J, gates=True, stop=True, off=()):
    """
    case: dict(addr, day, y, p, P, V=[...], ends=[last admissible day of each window], E).
    Prices are read only through read(); every read and decision is logged.
    """
    y, p, addr, day = case["y"], case["p"], case["addr"], case["day"]
    P, V, E = case["P"], case["V"], case["E"]; log, tested = [], []
    def read(role, idx): log.append(("read", role, idx.copy())); return y[idx]
    def done(decision, code, model, info=None):
        log.append(("decision", decision, code, model, info)); return dict(decision=decision, code=code, rounds=tested, model=model, log=log)
    log.append(("rules", dict(mmin=mmin, d=d, tau=tau, alpha=alpha, rounds=rounds, rho=rho, gates=gates)))
    if "roles" not in off:                                                                    # B1: roles first, before any label is read
        conflict = role_conflict(case); log.append(("roles", "conflict" if conflict else "disjoint"))
        if conflict: return done("Observe", "O5", "source")
    if mmin is None or d >= tau: return done("Observe", "O1", "source")
    if len(P) < N_PROBE and "probe" not in off: return done("Observe", "O2", "source")
    C = P; yc = read("P", P); used_rec = set(P.tolist()); used_addr = set(addr[P].tolist())
    erec, eaddr = set(E.tolist()), set(addr[E].tolist()); best = np.inf
    for j in range(rounds):
        b_c = float((p[C]/yc - 1).mean()) if len(C) else 0.0
        c = factor(method, b_c, shrink); log.append(("freeze", j+1, c))                       # B2
        cand = V[j]; n = prefix(addr[cand], rho, mmin)                                        # B3: no prices
        if n is None:
            if "size" not in off: return done("Observe", "O2", "source")
            n = len(cand)
        v = cand[:n]
        if n and (day[v] > case["ends"][j]).any() and "late" not in off: return done("Observe", "O2", "source")
        va = set(addr[v].tolist()); vr = set(v.tolist())
        if "record" not in off and vr & used_rec: return done("Observe", "O5", "source")
        if "address" not in off and va & used_addr: return done("Observe", "O5", "source")
        if "sealed" not in off and (vr & erec or va & eaddr): return done("Observe", "O5", "source")
        yv = read(f"V{j+1}", v)
        if len(v) < 2: return done("Observe", "O2", "source")
        s = round_stats(yv, p[v]/c, addr[v], rho, alpha/rounds)
        if not (s["se"] > 1e-12 and np.isfinite(s["q"])):
            if "se" not in off: return done("Observe", "O2", "source")
            s["q"] = s["q"] if np.isfinite(s["q"]) else 0.0
        s.update(round=j+1, c=c, U=abs(s["b"]) + s["q"]*s["se"] + d,
                 Q=bool(s["mare_ub"] <= Q_MAX), S=bool(SLOPE_LO <= s["slope"] <= SLOPE_HI and s["spearman"] >= RHO_MIN))
        tested.append(s)
        if s["U"] <= tau and (not gates or (s["Q"] and s["S"])): return done("Release", "", f"candidate{j+1}", s)   # B4
        if j == rounds - 1: return done("Observe", "O4", "source")                             # B5
        if stop and j > 0 and not s["mare"] <= (1 - EPS) * best: return done("Observe", "O3", "source")
        best = min(best, s["mare"]); used_rec |= vr; used_addr |= va
        C = np.concatenate([C, v]); yc = np.concatenate([yc, yv])

def check(case, log):
    """Independent checker: recomputes everything from the log; never calls stage_b or its helpers."""
    bad = []; addr, day, y, p = case["addr"], case["day"], case["y"], case["p"]
    rules = next(x[1] for x in log if x[0] == "rules")
    dec = [i for i, x in enumerate(log) if x[0] == "decision"]
    if len(dec) != 1: return ["(i) not exactly one decision"]
    dec = dec[0]; _, decision, code, model, info = log[dec]
    reads = [(i, x[1], x[2]) for i, x in enumerate(log) if x[0] == "read"]
    vs = [(i, r, ix) for i, r, ix in reads if r.startswith("V")]
    if len(vs) > rules["rounds"]: bad.append("(i) more than J rounds")
    sets = [(set(ix.tolist()), {addr[n] for n in ix.tolist()}) for ix in (case["P"], *case["V"], case["E"])]
    clash = any(sets[a][0] & sets[b][0] or sets[a][1] & sets[b][1] for a in range(len(sets)) for b in range(a))
    if clash and (code != "O5" or any(i < dec for i, _, _ in reads)): bad.append("(vi) roles overlap, but the audit went on")
    if code == "O5" and not clash: bad.append("(vi) O5 although the roles are disjoint")
    E = set(case["E"].tolist())
    if any(i < dec and (r == "E" or E & set(ix.tolist())) for i, r, ix in reads): bad.append("(ii) sealed label read before the decision")
    seen = set()
    for _, _, ix in vs:
        s = set(ix.tolist())
        if s & seen: bad.append("(iv) validation sets overlap")
        seen |= s
    if decision == "Observe" and model != "source": bad.append("(v) model changed on Observe")
    if decision == "Release":
        P = next(ix for _, r, ix in reads if r == "P")
        if len(P) < N_PROBE: bad.append("(iii) incomplete probe")
        i, r, v = vs[-1]; j = int(r[1:]) - 1
        earlier = {a for _, _, ix in vs[:-1] for a in addr[ix].tolist()} | set(addr[P].tolist())
        if any(t > case["ends"][j] for t in day[v].tolist()): bad.append("(iii) late label")
        if set(addr[v].tolist()) & earlier: bad.append("(iii) shared address")
        if set(addr[v].tolist()) & set(addr[case["E"]].tolist()): bad.append("(iii) address shared with E")
        k = len(v); ke = k / (1 + (k/len(set(addr[v].tolist())) - 1) * rules["rho"])
        if ke < rules["mmin"] - 1e-9: bad.append("(iii) too few effective labels")
        c = [x[2] for x in log[:i] if x[0] == "freeze"][-1]
        frz = max(n for n, x in enumerate(log[:i]) if x[0] == "freeze")
        if any(frz > n for n, rr, _ in reads if rr == r): bad.append("(iii) candidate not frozen before V was read")
        e = [p[n]/c/y[n] - 1 for n in v.tolist()]; m = sum(e)/k
        sd = (sum((x-m)**2 for x in e)/(k-1))**0.5 if k > 1 else 0.0; se = sd/ke**0.5
        if not se > 1e-12: bad.append("(iii) zero standard error")
        elif ke > 1 and abs(m) + tdist.ppf(1 - rules["alpha"]/rules["rounds"], ke-1)*se + rules["d"] > rules["tau"] + 1e-9: bad.append("(iii) Equation (4) violated")
        if rules["gates"] and not (info["Q"] and info["S"]): bad.append("(iii) gate not met")
    return bad
