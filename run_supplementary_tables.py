"""Table S1 -> output/tables/Table_S1_units.csv. Section S5: Tables S8-S13 -> output/Supplementary_tables_S8_S13.docx."""
import numpy as np, pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm
from src.config import *
from src.io import _runs, _border, num, plain, DASH
D = Document(); s = D.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(2)
D.styles["Normal"].font.name = "Palatino Linotype"; D.styles["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Palatino Linotype")
def add(caption, df, widths):
    p = D.add_paragraph(); lab, rest = caption.split(". ", 1); _runs(p, lab + ". ", 10, True); _runs(p, rest, 10); p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(14)
    T = D.add_table(len(df)+1, len(df.columns)); T.autofit = False; w = np.array(widths, float)/sum(widths)*17
    for j in range(len(df.columns)): T.columns[j].width = Cm(w[j])
    for i in range(len(df)+1):
        tr = T.rows[i]._tr.get_or_add_trPr(); tr.append(OxmlElement("w:cantSplit"))
        if i == 0: tr.append(OxmlElement("w:tblHeader"))
        for j in range(len(df.columns)):
            c = T.cell(i, j); c.width = Cm(w[j]); q = c.paragraphs[0]; q.paragraph_format.space_after = q.paragraph_format.space_before = Pt(1.5); _runs(q, df.columns[j] if i == 0 else df.iat[i-1, j], 8.5, i == 0)
            if j and max(len(plain(v)) for v in df.iloc[:, j]) < 26: q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if i == 0: _border(c, top=8, bottom=4)
            elif i == len(df): _border(c, bottom=8)
r = lambda n: pd.read_csv(DATA/f"{n}.csv"); IX = {"regional": "Regional", "national": "National", "none": "None"}
def main():
    p = D.add_paragraph(); _runs(p, "Section S5. Additional Tables (S8–S13)", 14, True); p = D.add_paragraph(); _runs(p, "Deployment-Matched Validation for GeoAI: A Label-Role and Drift-Bound Audit of Geographic Transferability", 11, True); p = D.add_paragraph(); _runs(p, "Hsieh-Chang Huang and Shih-Che Peng", 10)
    p = D.add_paragraph(); _runs(p, "All values come from the reference run (https://github.com/Davidpeng1038/IJGI-2), except the column R6 of Table S12.", 10)
    S = r("short_horizon"); rows = []
    for ix in IX:
        for a in (50, 100, 200):
            for d in (.15, .20):
                x = S[(S["index"] == ix) & (S.active == a) & np.isclose(S.delta, d)]; e = x[x.drift.notna()]; k = int((e.drift > e.d).sum()); z = x[x.decision == "Release"]; ev = z[z.n_use >= MIN_EVAL]
                rows.append([IX[ix], a, f"{d:.2f}", len(x), int((x.d < TAU).sum()), f"{k}/{len(e)} ({100*k/len(e):.1f}%)", len(z), int((ev.bias.abs() > TAU).sum()) if len(z) else DASH, "; ".join(f"{q.hub} {q.cutoff[:4]} ({num(q.bias, 2)})" for q in z.itertuples()) or DASH])
    add("Table S8. Short-horizon setting restricted to active markets, for all 18 combinations of price index, activity threshold (eligible labels in the validation window) and detection target *δ*; one round, *τ* = 0.20. Exceeded: drift larger than the bound *d*. Released: number of releases, with unit, cut-off year and bias in the period of use. Post hoc analysis.", pd.DataFrame(rows, columns=["Index", "Threshold", "*δ*", "Audits", "*d* < *τ*", "Exceeded", "Released", "Miscal.", "Units released (bias)"]), [1.2, 1.5, .7, 1.1, .9, 1.8, 1.4, 1.2, 4])
    P = r("overlapping_pairs"); G = r("clusters").set_index("hub").cluster; big = {G["Taipei"]: "A, Taipei–Taoyuan", G["Kaohsiung"]: "B, Kaohsiung", G["Taichung"]: "C, Taichung"}
    add("Table S9. The 27 pairs of units in which the 10 km circle of one hub contains sales assigned to the other, by cluster.", pd.DataFrame([[big[G[a]], a, b] for a, b in P.itertuples(index=False)], columns=["Cluster", "Hub 1", "Hub 2"]).sort_values("Cluster", kind="stable"), [2, 2, 2])
    F = r("figure3a"); add("Table S10. Change in bias between months 0–6 after the cut-off and later three-month windows (values of Figure 3a). *n*: unit-dates with at least 30 labels in both windows.", pd.DataFrame([[x.price.title(), x.gap, x.n, num(100*x.mean_change), f"{100*x.sd_change:.1f}", f"{x.median_abs:.3f}", f"{x.p90_abs:.3f}"] for x in F.sort_values(["price", "gap"], ascending=[False, True]).itertuples()], columns=["Prices", "Gap (months)", "*n*", "Mean change (pp)", "SD (pp)", "Median of |change|", "90th percentile of |change|"]), [1.2, 1.1, .7, 1.3, 1, 1.4, 1.8])
    R = r("random_probe_draws"); m = lambda c: f"{R[c].mean():.1f}%"; add("Table S11. Miscalibrated share of releases with probes drawn at random from the 12 months before the cut-off, 20 draws (nominal prices, *d* = 0).", pd.DataFrame([[str(i+1), f"{a:.1f}%", f"{b:.1f}%", num(a-b, 1, True)] for i, (_, a, b) in enumerate(R.itertuples(index=False))] + [["Mean", m("dmva_share"), m("probe_share"), num((R.dmva_share-R.probe_share).mean(), 1, True)]], columns=["Draw", "DMVA", "Single-round probe", "Difference (pp)"]), [1, 1.2, 1.6, 1.4])
    C = pd.read_csv(TAB/"Comparison_with_R6.csv", encoding="utf-8-sig", dtype=str).replace("-", "−", regex=False); C = C[C["item"] != "Data"]; sg = lambda v: "−"+v[1:] if v.startswith("-") else v
    add("Table S12. Results of R6, the reference run of earlier drafts, and of the present reference run. The code of R6 is not available. Differences are in percentage points.", pd.DataFrame([[a, b.replace("d_pred", "*d̂*_{pred}").replace("sigma_w", "*σ*_{w}").replace("rho_c", "*ρ*_{c}").replace("delta", "*δ*").replace("tau", "*τ*").replace("uncal", "release all, uncalibrated").replace(": cal", ": release all after calibration").replace("one_round", "one round with sampling margin").replace("bias_only", "several rounds, bias gate only").replace(": dmva", ": DMVA"), sg(c), sg(d)] for a, b, c, d in C.itertuples(index=False)], columns=["Item", "Quantity", "R6", "Reference run"]), [1.1, 4.6, 1.2, 1.5])
    K = pd.read_csv(OUT_SPATIAL/"drift_correlations.csv"); N = {"nearest_km": "Distance to the nearest hub", "overlap": "Share of sales within 10 km of two or more hubs", "moran": "Moran’s *I* of the errors", "log_labels": "Number of eligible labels"}
    add("Table S13. Spearman correlations between drift and unit characteristics (23 units; cut-off means removed, values averaged by unit; permutation *p* values, not corrected for multiple comparisons). Adjusted: partial correlation given the number of labels.", pd.DataFrame([[x.price.title(), "Absolute" if x.drift.startswith("abs") else "Signed", N[x.covariate], num(x.spearman, 2), f"{x.p:.3f}", num(x.partial_given_labels, 2), f"{x.p_partial:.3f}" if np.isfinite(x.p_partial) else DASH] for x in K.itertuples()], columns=["Prices", "Drift", "Characteristic", "Correlation", "*p*", "Adjusted", "*p* "]), [1, 1, 3.6, 1.2, .8, 1, .8])
    D.save(ROOT/"output/Supplementary_tables_S8_S13.docx"); print("Tables S8-S13 written")
RAIL = {"TRA, HSR, metro": "Taipei Nangang Banqiao Taichung Zuoying".split(), "TRA, HSR": "Hsinchu Miaoli Tainan".split(), "TRA, metro": "Songshan Songzhu Kaohsiung".split(), "TRA; metro from June 2024": ["Gangshan"], "TRA": "Keelung Yilan Hualien Taitung Pingtung".split(),
        "TRA (metro from 30 June 2026)": ["Yingge"], "HSR, metro": ["Taoyuan"], "HSR": "Changhua Yunlin Chiayi".split(), "Metro": ["Fu Jen University", "Daan Forest Park", "Wenxin Forest Park", "Central Park"]}
def units():
    """Table S1. Overlap: share of the unit's sales within 10 km of at least one other hub."""
    from src.models import frame
    f = frame(); near = (f["K"] <= 10).sum(0) >= 2; H = r("hubs").set_index("hub"); G = r("clusters").set_index("hub").cluster; big = {G["Taipei"]: "A", G["Kaohsiung"]: "B", G["Taichung"]: "C"}
    T = pd.DataFrame([[u + (" HSR" if v in ("HSR", "HSR, metro") else ""), v, int(H.sales[u]), round(H.mean_unit_price[u]), f"{100*near[f['hub'] == u].mean():.1f}%", big.get(G[u], DASH)] for v, us in RAIL.items() for u in us], columns=["Unit", "Rail services", "Sales", "Mean unit price (NT$/m2)", "Overlap", "Cluster"])
    T.to_csv(TAB/"Table_S1_units.csv", index=False, encoding="utf-8-sig"); print("Table S1 written")
if __name__ == "__main__": units(); main()
