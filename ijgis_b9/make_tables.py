"""Tables of the IJGIS manuscript built from ijgis_b9/results: Table 3 (block B9) and Tables A1 to A4."""
import sys, re, pandas as pd
RES, OUT = sys.argv[1:3]
NAMES = {"full": "All predictors", "no_hub": "Without station name", "no_district": "Without district name", "no_city": "Without city name", "no_ids": "Without all three names",
         "no_density": "Without shop density", "neither": "Without names and density", "neither_xy": "Without names and density, with coordinates"}
T = pd.read_csv(f"{RES}/taiwan_ablation_runs.csv"); X = pd.read_csv(f"{RES}/taiwan_ablation_units.csv"); K = pd.read_csv(f"{RES}/taiwan_verdicts.csv"); C = pd.read_csv(f"{RES}/california_scope.csv")
g = T[T.encoding == "native"].groupby(["variant", "design"]).mean(numeric_only=True); k = K[K.design == "louo"].set_index("variant")
def save(d, n): d.to_csv(f"{OUT}/{n}.csv", index=False, encoding="utf-8-sig"); print(f"\n{n}\n{d.to_string(index=False)}")
A2 = pd.DataFrame([dict(Predictors=n, **{h: round(g.pooled_r2[v, d], 2) for h, d in (("Random", "random"), ("Address", "address"), ("1 km block", "block"), ("Station withheld", "louo"), ("Withheld + future", "louo_future"))},
                        **{"Mean per-unit R2": round(g.mean_unit_r2[v, "louo"], 2), "Failing (of 26)": int(k.fail[v]), "Changed": int(k.changed[v]), "kappa": round(k.kappa[v], 2)}) for v, n in NAMES.items()])
save(A2.iloc[[0, 4, 5, 6, 7]][["Predictors", "Random", "Mean per-unit R2", "Failing (of 26)", "kappa"]], "Table_03_block_B9")
P = open(f"{RES}/prop2_check.txt").read(); val = lambda pat: float(re.search(pat+r"\s*([\d.]+)", P)[1])
ROWS = [("Known standard error, overprediction", r"known SE, d=\.05", "0.050"), ("Known standard error, underprediction", "known SE, under side", "0.050"), ("Estimated standard error, t quantile", "t quantile k=100", "0.050"),
        ("Estimated standard error, normal quantile", "normal quantile k=100", "none"), ("30 labels, sigma_w = 0.12, t quantile", "narrow [\\d.]+ t:", "0.050"), ("30 labels, sigma_w = 0.12, normal quantile", "k=30, narrow", "none"),
        ("Bound exceeded with probability 0.10, same in all rounds, normal quantile", r"pi=\.1 joint", "0.150"), ("Bound exceeded with probability 0.10, independent rounds, normal quantile", r"pi=\.1 independent, z", "0.321")]
save(pd.DataFrame([(n, f"{val(q):.3f}", b) for n, q, b in ROWS], columns=["Setting", "Rate", "Bound"]), "Table_A1_prop2_simulation")
save(A2, "Table_A2_identifier_ablation")
u = X[(X.design == "louo") & (X.encoding == "native")].groupby(["hub", "variant"])[["r2", "rel_bias"]].mean().unstack()
save(pd.DataFrame({"Station": u.index, **{f"R2, {n}": u.r2[v].round(2).values for v, n in (("full", "all"), ("no_ids", "no names"), ("neither", "no names or density"))}, **{f"Error %, {n}": (100*u.rel_bias[v]).round(0).values for v, n in (("full", "all"), ("no_ids", "no names"), ("neither", "no names or density"))}}), "Table_A3_by_station")
c = C[C.ratios == 1].pivot(index=["scope", "county"], columns="design", values=["pooled_r2", "fail", "level_share_median"])
save(pd.DataFrame({"Training counties": c.index.get_level_values(0), "County identifier": c.index.get_level_values(1), "Random R2": c.pooled_r2.random.round(2).values, "Withheld R2": c.pooled_r2.withheld.round(2).values, "Failing (of 29)": c["fail"].withheld.astype(int).values, "Median level share (%)": (100*c.level_share_median.withheld).round(0).values}), "Table_A4_california")
