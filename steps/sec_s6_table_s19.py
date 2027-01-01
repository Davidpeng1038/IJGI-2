"""Section S6.3, Table S19: release decisions by level of clustering (from output/spatial, written by analyses/run_spatial.py)."""
import pandas as pd
from src.config import *
from src.io import save_table, DASH
ROWS = [("Address, Equation (3) (as in the paper)", "Address, Equation (3)"), ("Address, cluster-robust",)*2, ("100 m grid, cluster-robust",)*2, ("250 m grid, cluster-robust",)*2, ("500 m grid, cluster-robust",)*2,
        ("100 m grid, cluster-robust + roles", "100 m grid, and no cell in two roles"), ("250 m grid, cluster-robust + roles", "250 m grid, and no cell in two roles")]
def main():
    S = pd.read_csv(OUT_SPATIAL/"clustering_summary.csv").set_index(["price", "rule", "variant"]); rows = []
    rel = lambda x: f"{int(x.released)} ({int(x.miscalibrated)})"
    for i, (v, n) in enumerate(ROWS):
        a, b, c, d = (S.loc[(p, r, v)] for r in ("dmva", "bias") for p in PRICES); lg = lambda x: f"{int(x.lost)}/{int(x.gained)}" if i else DASH
        rows.append([n, f"{a.median_se_ratio:.2f}/{b.median_se_ratio:.2f}" if i else "1", rel(a), lg(a), rel(b), lg(b), f"{rel(c)}/{rel(d)}"])
    save_table(pd.DataFrame(rows, columns=["Clustering of the standard error", "Standard error ratio", "Nominal: released", "Lost/gained", "Deflated: released", "Lost/gained ", "Bias gate only: released"]), "Table_S19_clustering",
               "Table S19. Release decisions by level of clustering, with drift ignored (119 unit-dates per price variable). Miscalibrated releases in brackets. Standard error ratio: median in the first round relative to Equation (3), nominal/deflated. Lost/gained: DMVA releases relative to the first row. Last column: several rounds with the bias gate only, nominal/deflated.", widths=[2.6, 1, 1, .9, 1, .9, 1.5])
if __name__ == "__main__": main()
