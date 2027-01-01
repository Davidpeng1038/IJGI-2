"""Compare the numbers printed in the manuscript with the output of this repository.

  python -m checks.check_manuscript MANUSCRIPT.docx SUPPLEMENT.docx

1. Every cell of Tables 1-9, S1, S7-S13 and S15-S19 is compared with the table written by the programs (output/).
2. Numbers in the running text: each sentence fragment below is built from the result files and must occur in the document.
Ends with exit code 1 if anything differs. Tracked deletions are ignored, tracked insertions are read as text.
"""
import json, re, sys, numpy as np, pandas as pd
from docx import Document
from docx.oxml.ns import qn
from src.config import *
from src import audit, experiments as X

MT = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"
def text(el): return "".join(t.text or "" for t in el.iter(qn("w:t"), MT))
def norm(s):
    s = str(s).replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'").replace("\u0302", "").replace("\u2032", "'").replace("\u00b2", "2")
    return re.sub(r"[\s_{}*^,]+", "", s).replace("nan", "").lower()
def cells(tbl): return [[norm(text(c)) for c in r.iter(qn("w:tc"))] for r in tbl.iter(qn("w:tr"))]
def captioned(path):
    """{table label: rows} for every captioned table of a document, and its full text."""
    body, out, cap = Document(path).element.body, {}, None
    for e in body.iter(qn("w:p"), qn("w:tbl")):
        if e.tag == qn("w:p"):
            m = re.match(r"Table (S?\d+)\.", text(e).strip()); cap = m[1] if m else cap
        elif cap and len(list(e.iter(qn("w:tr")))) > 1: out.setdefault(cap, cells(e)); cap = None
    return out, re.sub(r"\s+", " ", " ".join(text(p) for p in body.iter(qn("w:p"))))

# Rows whose wording differs on purpose (symbols drawn as equations, shortened labels) are compared on digits only.
digits = lambda s: re.findall(r"[+-]?\d+(?:\.\d+)?", s)
def compare(name, doc, out):
    bad = []; a, b = doc[1:], out[1:] if out and len(out) == len(doc) else out
    if len(a) != len(b): return [f"Table {name}: {len(a)} rows in the document, {len(b)} in the output"], 0
    n = 0
    for i, (x, y) in enumerate(zip(a, b)):
        if len(x) != len(y): bad.append(f"Table {name} row {i+1}: {len(x)} / {len(y)} cells"); continue
        for j, (u, v) in enumerate(zip(x, y)):
            n += 1
            if u != v and (digits(u) != digits(v) or not digits(u) and j): bad.append(f"Table {name} row {i+1} column {j+1}: document '{u}' / output '{v}'")
    return bad, n

def fragments():
    r = lambda n: pd.read_csv(DATA/f"{n}.csv"); T = pd.read_csv(ROOT/"output/text_values.csv", encoding="utf-8-sig").set_index("quantity").value
    U, A, S, D, R, I = r("unit_dates"), r("stage_a"), r("short_horizon"), r("decisions"), r("rule_differences"), r("synthetic_invariants"); C = json.loads((ROOT/"output/error_control/second_checker.json").read_text()); H = r("h2_test").astype({c: object for c in ("exceeded", "unit_dates", "exceeded_2019_2021")}).set_index(["price", "statistic"]); t7 = r("table7").set_index(["price", "rule"]); t6 = r("table6").set_index(["price", "drift_bound", "delta"]); g = r("figure3a").set_index(["price", "gap"]); M = "main"; F = []
    add = lambda doc, *s: F.extend((doc, x) for x in s); m = "\u2212"; sg = lambda v, n=1: f"{abs(v):.{n}f}" if v >= 0 else f"{m}{abs(v):.{n}f}"; pl = lambda v, n=1: f"+{v:.{n}f}" if v >= 0 else f"{m}{abs(v):.{n}f}"
    # 3.7, 3.8, 3.9
    k = r("leakage_checks").set_index("check")["count"]; n = len(pd.read_csv(DATA/"housing_clean.csv", usecols=["hub"])); add(M, f"{n:,} sales", f"{int(T['sales in the 18 shared areas']):,} sales ({100*int(T['sales in the 18 shared areas'])/n:.0f}%)", f"contribute {int(T['sales in the 8 added units']):,} sales", "only 285,441 sales in 21 units" if T["sales and units without the coordinate corrections"] == "285441 sales, 21 units" else "MISMATCH", f"{k.addresses:,} addresses", f"{k.repeated_records} records repeat", "understatement is at most " + f"{float(T.iloc[0]):.1f}%")
    # 4.1
    i0 = I.iloc[0]; ri, rd, si = C["random_inputs"], C["real_data"], C["simulations"]; q = lambda x: f"{x:,}" if x >= 10000 else str(x)
    add(M, f"({q(i0.release)} Release and {q(i0.observe)} Observe)", f"all {rd['audits']} audits", f"None of {ri['interference_tests']+rd['interference_tests']} interference tests ({ri['interference_tests']} on random inputs, {rd['interference_tests']} on real data)", f"In all {ri['role_conflict_returned_O5']} such inputs, Stage B returned O5", f"before the decision in all {ri['without_check_sealed_price_read']}", "No invariant was violated" if i0.inputs_with_violation + ri["violations"] + rd["violations"] + rd["decisions_differing_from_published"] == 0 else "MISMATCH")
    one = I[~I.safeguard_disabled.str.contains(r"\+")].iloc[1:]; add(M, f"{dict(enumerate('zero one two three four five six seven eight'.split()))[int((one.inputs_violating_i_to_v > 0).sum())]}: the role check")
    p = si["power"]; add(M, "{}, {} and {} effective labels".format(*(v["labels_equation_5"] for v in p.values())), "{:.3f}, {:.3f} and {:.3f}".format(*(v["exact_pass_rate"] for v in p.values())), "{}, {} and {} effective labels would be needed".format(*(v["labels_for_0_95"] for v in p.values())))
    # 4.2, 4.3
    add(M, f"lay between {A.d90.min():.2f} and {A.d90.max():.2f}", f"from {g.p90_abs['nominal', 6]:.2f} at a gap of 6 months to {g.p90_abs['nominal', 30]:.2f} at 30 months", f"from {sg(100*g.mean_change['nominal', 30])} to {sg(100*g.mean_change['deflated', 30])} percentage points", f"was {g.sd_change['deflated', 30]:.2f} after deflation and {g.sd_change['nominal', 30]:.2f} in nominal prices", f"covered the later bias in only {t6.coverage_pct['nominal', 'zero', .1]:.1f}% (nominal) and {t6.coverage_pct['deflated', 'zero', .1]:.1f}% (deflated)")
    b = D[(D.drift == "d90") & np.isclose(D.delta, .1)]; add(M, f"all {int((b.code == 'O1').sum())} audits (130 unit-dates")
    a, e = H.loc[("nominal", "d90")], H.loc[("deflated", "d90")]; add(M, f"{a.exceeded} of {a.unit_dates} unit-dates exceeded the 90th-percentile statistic ({a.rate_pct:.1f}%, 95% interval {a.ci_low:.1f}–{a.ci_high:.1f}%)", f"{e.exceeded} of {e.unit_dates} did ({e.rate_pct:.1f}%, {e.ci_low:.1f}–{e.ci_high:.1f}%)", f"Of the {a.exceeded} exceedances in nominal prices, {a.exceeded_2019_2021} belong")
    a, e = H.loc[("nominal", "d_pred")], H.loc[("deflated", "d_pred")]; add(M, f"{a.exceeded} of {a.unit_dates} unit-dates in nominal prices ({a.rate_pct:.1f}%, 95% interval {a.ci_low:.1f}–{a.ci_high:.1f}%) and {e.exceeded} of {e.unit_dates} in deflated prices ({e.rate_pct:.1f}%, {e.ci_low:.1f}–{e.ci_high:.1f}%)")
    G = r("clusters"); G["linked"] = G.groupby("cluster").hub.transform("size") > 1
    for pr, w in (("nominal", "{} of {} unit-dates ({:.1f}%) in nominal"), ("deflated", "{} of {} ({:.1f}%) in deflated")): x = U[(U.price == pr) & (U.n_probe >= 30) & (U.n_sealed >= 30)].merge(G, on="hub"); x = x[~x.linked]; c = int((x.drift_max > x.d90).sum()); add(M, w.format(c, len(x), 100*c/len(x)))
    # 4.4
    d = R[R.resampled == "units"].set_index(["price", "rule_a"])
    add(M, f"(difference {sg(d.difference_pp['deflated', 'cal'])}, 95% interval {sg(d.ci_low['deflated', 'cal'])} to {sg(d.ci_high['deflated', 'cal'])} percentage points)", f"({sg(d.difference_pp['nominal', 'cal'])}, 95% interval {sg(d.ci_low['nominal', 'cal'])} to {pl(d.ci_high['nominal', 'cal'])})", f"(difference {pl(d.difference_pp['nominal', 'dmva'])}, 95% interval {sg(d.ci_low['nominal', 'dmva'])} to {pl(d.ci_high['nominal', 'dmva'])})", f"({sg(d.difference_pp['deflated', 'dmva'])}, 95% interval {sg(d.ci_low['deflated', 'dmva'])} to {pl(d.ci_high['deflated', 'dmva'])})", f"{t7.share_pct['nominal', 'dmva']:.1f}% and {t7.share_pct['nominal', 'probe']:.1f}% in nominal prices", f"{t7.share_pct['deflated', 'dmva']:.1f}% and {t7.share_pct['deflated', 'probe']:.1f}% in deflated prices", f"from {t7.share_pct['deflated', 'uncal']:.1f}% to {t7.share_pct['deflated', 'cal']:.1f}%", f"from {t7.share_pct['nominal', 'uncal']:.1f}% to {t7.share_pct['nominal', 'cal']:.1f}%")
    s = R[R.rule_a == "smallest_check10"].set_index("price"); add(M, f"{int(s.difference_pp['nominal'])} of {int(s.ci_low['nominal'])} (nominal) and {int(s.difference_pp['deflated'])} of {int(s.ci_low['deflated'])} (deflated) were miscalibrated")
    # 4.5
    s = S[(S["index"] == "regional") & np.isclose(S.delta, .2) & S.drift.notna()]; x = s[s.active == 0]; f = lambda z: (int((z.drift > z.d).sum()), len(z)); add(M, "{} of {} unit-dates (5.3%".format(*f(x)), "{} of {} unit-dates (9.1%".format(*f(x[x.d < TAU])), "{} of {} (3.8%)".format(*f(x[x.d >= TAU]))); z = s[s.active == 100]; add(M, "exceeded at {} of the {} unit-dates at which it was below".format(*f(z[z.d < TAU])), "exceeded at {} of {} active unit-dates".format(*f(z)))
    w = S[(S.active == 100) & np.isclose(S.delta, .2) & (S.decision == "Release")].set_index("hub"); add(M, f"with {int(w.labels['Songzhu'])} and {int(w.labels['Kaohsiung'])} validation labels", f"were {sg(w.bias['Songzhu'], 2)} and {sg(w.bias['Kaohsiung'], 2)}", f"of {w.U['Songzhu']:.3f} in both cases" if f"{w.U['Songzhu']:.3f}" == f"{w.U['Kaohsiung']:.3f}" else "MISMATCH")
    # 4.6, 4.7 and the supplement
    add(M, "the differences were {} percentage points (95% interval {} to {}) in nominal".format(*re.findall(r"-?[\d.]+", T["nominal: miscalibrated share, O3/O4 minus released (pp)"])).replace("-", m).replace("to 9.1", "to +9.1"))
    tc = pd.read_csv(ROOT/"output/spatial/check_A3_by_unit_date.csv"); add(M, f"averaged {100*tc.k100_plus_tau.mean():.1f}% at a bias of +0.20 and {100*tc.k100_minus_tau.mean():.1f}% at {m}0.20"); add("SI", f"median skewness {tc.skewness.median():.1f}", f"was still {100*tc.k300_plus_tau.mean():.1f}%")
    fa = pd.read_csv(ROOT/"output/error_control/tail_calibration_by_unit_date.csv"); fa = fa[fa.price == "nominal"].factor_k100; add("SI", f"multiplied by {fa.median():.2f} at the median unit-date and by {fa.max():.2f} at the worst one")
    c = R[R.resampled == "clusters"].set_index(["price", "rule_a"]); add("SI", f"{sg(c.ci_low['nominal', 'dmva'])} to {pl(c.ci_high['nominal', 'dmva'])} percentage points (nominal) and {sg(c.ci_low['deflated', 'dmva'])} to {pl(c.ci_high['deflated', 'dmva'])} (deflated)")
    mi = ROOT/"output/spatial/miaoli.csv"
    if mi.exists(): z = pd.read_csv(mi).iloc[0]; add("SI", f"{int(z.changed)} of the 130 DMVA decisions in nominal prices changed", f"(difference {pl(z.difference)}, 95% interval {sg(z.ci_low)} to {pl(z.ci_high)})")
    # summary sentences: abstract and conclusions
    add(M, f"exceeded in {H.rate_pct['nominal', 'd90']:.1f}% of cases", f"In deflated prices ({H.rate_pct['deflated', 'd90']:.1f}%)"); return F

def main(ms, si):
    a, ta = captioned(ms); b, tb = captioned(si); doc = {**a, **b}; bad, n = [], 0
    def csv(f): x = pd.read_csv(f, encoding="utf-8-sig", dtype=str, keep_default_na=False); return [[norm(c) for c in x.columns]] + [[norm(v) for v in r] for r in x.to_numpy()]
    out = {re.search(r"Table_(S?)0?(\d+)", f.name).expand(r"\1\2"): csv(f) for f in sorted(TAB.glob("Table_*.csv"))}; out.update({k: v for k, v in captioned(ROOT/"output/Supplementary_tables_S8_S13.docx")[0].items() if k not in out})
    if "S7" in out: out["S7"] = [[v for j, v in enumerate(r) if j != 2] for r in out["S7"]]      # the units column is given in the caption of the paper
    for k in sorted(out, key=lambda s: (s[0] == "S", int(s.strip("S")))):
        if k not in doc: bad.append(f"Table {k}: not found in the document"); continue
        e, c = compare(k, doc[k], out[k]); bad += e; n += c; print(f"Table {k}: {c} cells, {len(e)} differences")
    sq = lambda s: re.sub(r"\s+", "", s); T = {"main": sq(ta), "SI": sq(tb)}; F = fragments(); miss = [(d, f) for d, f in F if sq(f) not in T[d]]
    print(f"text: {len(F)} fragments, {len(miss)} not found"); bad += [f"text ({d}): {f}" for d, f in miss]
    print("\n".join(bad) if bad else f"PASSED: {n} cells and {len(F)} text fragments agree"); sys.exit(bool(bad))
if __name__ == "__main__": main(*sys.argv[1:3])
