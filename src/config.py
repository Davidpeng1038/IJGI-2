"""Frozen settings of the run (manuscript Table 4). All thresholds live here."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RAW, REF, DATA = ROOT / "data/raw", ROOT / "data/reference", ROOT / "data"
FIG, TAB, LOG = ROOT / "output/figures", ROOT / "output/tables", ROOT / "output/logs"
CACHE = ROOT / "cache"
OUT_SPATIAL = ROOT / "output/spatial"
TAU, DELTA, ALPHA, ETA, J, EPS = 0.20, 0.10, 0.05, 0.05, 3, 0.01
Q_MAX, SLOPE_LO, SLOPE_HI, RHO_MIN = 0.25, 0.75, 1.25, 0.60
N_PROBE, N_CHECK, CAP, MIN_EVAL = 30, 10, 2, 30
WINDOWS = ((0, 6), (6, 12), (12, 18))      # months after the cut-off
SEALED = (18, 37)
BACK = 37                                  # pseudo cut-off, months before t0
CUTOFFS = ("2019-04-11", "2020-04-11", "2021-04-11", "2022-04-11", "2023-04-11")
PRICES = ("nominal", "deflated")
INDEX_LAG_Q = 3
LGB = dict(objective="regression", n_estimators=300, learning_rate=0.1, num_leaves=31,
           min_child_samples=20, random_state=0, deterministic=True, force_row_wise=True,
           n_jobs=1, verbosity=-1)
SEED = 20261228
N_BOOT = 10_000
BLUE, ORANGE, GREEN, GREY = "#2468BD", "#C8552B", "#1F7F78", "#666666"
