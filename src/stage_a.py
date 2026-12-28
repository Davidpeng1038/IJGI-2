"""Stage A (steps A2-A4): imitate Stage B in every source unit at a pseudo cut-off."""
import numpy as np, pandas as pd
from .config import *
from .models import frame, vector, preds
from .roles import assign, probe, cap_mask, month
from .audit import factor, keff

MIN_V = 2        # labels needed in a window before its mean enters Equation (6)
METHODS = ("none", "level", "eb")
_u = {}
def unit(u):
    if u not in _u:
        f = frame(); m = f["hub"] == u; o = f["o"]
        _u[u] = dict(addr=o.address.to_numpy()[m], date=f["date"][m], y=o.unit_price.to_numpy(float)[m], rows=np.flatnonzero(m))
    return _u[u]

def icc(e, a):
    """One-way ANOVA estimate of the correlation within an address."""
    d = pd.DataFrame({"e": e, "a": a}); g = d.groupby("a").e.agg(["size", "mean", "var"]); n, k = g["size"].sum(), len(g)
    if n <= k or k < 2: return np.nan
    msw = (g["var"].fillna(0)*(g["size"]-1)).sum()/(n-k); msb = (g["size"]*(g["mean"]-d.e.mean())**2).sum()/(k-1)
    n0 = (n - (g["size"]**2).sum()/n)/(k-1); den = msb + (n0-1)*msw
    return float(np.clip((msb-msw)/den, 0, 1)) if den > 0 else np.nan

def imitate(u, t, p, windows=WINDOWS, sealed=SEALED):
    """Raw summaries of unit u at (pseudo) cut-off t; relative errors under p/c are (1+e)/c - 1."""
    x = unit(u); P, V, E = assign(x["addr"], x["date"], t, windows=windows, sealed=sealed); e = p/x["y"] - 1
    return dict(P=P, V=V, E=E, e=e, addr=x["addr"], ok=len(P) >= N_PROBE and len(E) >= MIN_EVAL and max(len(v) for v in V) >= MIN_V)

def largest_drift(s, method, shrink):
    """Equation (6). Candidate j is calibrated on P and all earlier windows."""
    C, D, bE = s["P"], [], None
    for v in s["V"]:
        c = factor(method, s["e"][C].mean(), shrink)
        if len(v) >= MIN_V: D.append(abs((s["e"][s["E"]].mean() - s["e"][v].mean())/c))
        C = np.concatenate([C, v])
    return max(D) if D else np.nan

def rules_from(S):
    """Select m_cal and estimate the shrinkage factor, sigma_w, rho_c and the drift values from source units."""
    rho = float(np.nanmedian([icc(s["e"][np.concatenate(s["V"])], s["addr"][np.concatenate(s["V"])]) for s in S]))
    bp = np.array([s["e"][s["P"]].mean() for s in S]); v = np.array([s["e"][s["P"]].var(ddof=1)/keff(s["addr"][s["P"]], rho) for s in S])
    A = max(0., bp.var(ddof=1) - v.mean()); B = A/(A + v.mean())
    loss = {m: np.mean([np.abs((1+s["e"][s["E"]])/factor(m, s["e"][s["P"]].mean(), B) - 1).mean() for s in S]) for m in METHODS}
    m = min(loss, key=loss.get)
    sig = float(np.median([np.mean([((1+s["e"][v])/factor(m, s["e"][s["P"]].mean(), B)).std(ddof=1) for v in s["V"] if len(v) >= 10] or [np.nan]) for s in S if max(map(len, s["V"])) >= 10]))   # s_j is defined per round
    return dict(method=m, shrink=B, sigma=sig, rho=rho, D=np.sort([largest_drift(s, m, B) for s in S]), **{f"mare_{k}": x for k, x in loss.items()})

def d_pred(D, level=.95):
    k = int(np.ceil(level*(len(D)+1) - 1e-9)); return float(D[k-1]) if k <= len(D) else np.nan

def stage_a(price, cut):
    """One row per target unit h; only labels of other units dated before the cut-off are used."""
    t = str((pd.Timestamp(cut) - pd.DateOffset(months=BACK)).date()); U = frame()["units"]; name = f"inner37_{price}_{t}"; out = []
    for h in U:
        S = []
        for g in U:
            if g == h: continue
            key = f"{h}|{g}" if U.index(h) < U.index(g) else f"{g}|{h}"
            s = imitate(g, t, vector(name, key, g))
            assert unit(g)["date"][s["E"]].max(initial=np.datetime64("1900-01-01")) < np.datetime64(cut)
            if s["ok"]: S.append(s)
        r = rules_from(S); D = r.pop("D")
        out.append(dict(price=price, cutoff=cut, hub=h, n_source=len(S), d90=float(np.quantile(D, .9)), d_pred=d_pred(D), d_median=float(np.median(D)), **r))
    return pd.DataFrame(out)
