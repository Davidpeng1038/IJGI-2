"""Label roles P, V1..VJ and E, assigned from identifiers, addresses and dates only (step B1)."""
import numpy as np, pandas as pd
from .config import *

def cap_mask(addr, cap=CAP):
    """Keep the first `cap` rows of every address, in the given order."""
    return pd.Series(addr).groupby(addr).cumcount().to_numpy() < cap

def month(t0, m):
    return np.datetime64(pd.Timestamp(t0) + pd.DateOffset(months=m))

def probe(addr, date, end, n=N_PROBE):
    """Most recent n labels dated before `end`, at most two per address (rows sorted by date)."""
    i = np.flatnonzero(date < end)[::-1]
    i = i[cap_mask(addr[i])][:n]
    return i[::-1]

def assign(addr, date, t0, P=None, windows=WINDOWS, sealed=SEALED, end=None):
    """Return P, list of capped window candidates in date order, and E."""
    if P is None: P = probe(addr, date, np.datetime64(pd.Timestamp(t0)) if end is None else end)
    used = set(addr[P]); V = []
    for a, b in windows:
        i = np.flatnonzero((date >= month(t0, a)) & (date < month(t0, b)))
        i = i[~np.isin(addr[i], list(used))]
        used |= set(addr[i])
        V.append(i[cap_mask(addr[i])])
    i = np.flatnonzero((date >= month(t0, sealed[0])) & (date < month(t0, sealed[1])))
    all_v = np.unique(addr[(date >= month(t0, windows[0][0])) & (date < month(t0, windows[-1][1]))])
    E = i[~np.isin(addr[i], np.union1d(all_v, addr[P]))]
    return P, V, E
