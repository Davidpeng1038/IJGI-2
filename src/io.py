"""Writing of tables (CSV, Word) and figures (PNG 600 dpi, PDF)."""
import re, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm
from .config import *

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "Helvetica", "DejaVu Sans"], "mathtext.fontset": "custom", "mathtext.rm": "sans",
                     "mathtext.it": "sans:italic", "mathtext.cal": "sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .8, "pdf.fonttype": 42, "hatch.linewidth": .8})
MINUS, DASH = "\u2212", "\u2013"
def num(x, n=1, sign=False):
    if x is None or not np.isfinite(x): return DASH
    s = f"{x:+.{n}f}" if sign else f"{x:.{n}f}"
    if float(s) == 0: s = s.lstrip("+-")
    return s.replace("-", MINUS)
def pct(a, b, n=1): return f"{100*a/b:.{n}f}%" if b else DASH

def save_fig(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG/f"{name}.png", dpi=600); fig.savefig(FIG/f"{name}.pdf"); plt.close(fig); print("  figure:", name)

def _runs(par, text, size, bold=False):
    for part in re.split(r"(\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})", str(text)):
        if not part: continue
        r = None
        if part[0] == "*" and part[-1] == "*" and len(part) > 2: r = par.add_run(part[1:-1]); r.italic = True
        elif part[:2] == "_{": r = par.add_run(part[2:-1]); r.font.subscript = True
        elif part[:2] == "^{": r = par.add_run(part[2:-1]); r.font.superscript = True
        else: r = par.add_run(part)
        r.font.size = Pt(size); r.bold = bold

def _border(cell, **kw):
    b = OxmlElement("w:tcBorders")
    for side in ("top", "bottom"):
        if side in kw: e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(kw[side])); e.set(qn("w:color"), "000000"); b.append(e)
    cell._tc.get_or_add_tcPr().append(b)

def plain(s): return re.sub(r"\*([^*]+)\*", r"\1", re.sub(r"[_^]\{([^}]+)\}", r"_\1", str(s)))

def save_table(df, name, caption, note="", widths=None):
    """CSV (UTF-8 with BOM, opens in Excel) and a three-line Word table. *x* italic, _{x} subscript."""
    TAB.mkdir(parents=True, exist_ok=True)
    c = df.copy(); c.columns = [plain(x) for x in c.columns]; c.map(plain).to_csv(TAB/f"{name}.csv", index=False, encoding="utf-8-sig")
    D = Document(); s = D.sections[0]; s.orientation = WD_ORIENT.LANDSCAPE; s.page_width, s.page_height = Cm(29.7), Cm(21); s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(2)
    D.styles["Normal"].font.name = "Palatino Linotype"; D.styles["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Palatino Linotype")
    p = D.add_paragraph(); lab, rest = caption.split(". ", 1); _runs(p, lab + ". ", 10, True); _runs(p, rest, 10); p.paragraph_format.keep_with_next = True
    T = D.add_table(len(df)+1, len(df.columns)); T.autofit = False; w = np.array(widths or [1]*len(df.columns), float); w = w/w.sum()*25.6
    for j in range(len(df.columns)): T.columns[j].width = Cm(w[j])
    for i in range(len(df)+1):
        tr = T.rows[i]._tr.get_or_add_trPr(); e = OxmlElement("w:cantSplit"); tr.append(e)
        if i == 0: tr.append(OxmlElement("w:tblHeader"))
        for j in range(len(df.columns)):
            cell = T.cell(i, j); cell.width = Cm(w[j]); q = cell.paragraphs[0]; q.paragraph_format.space_after = Pt(2); q.paragraph_format.space_before = Pt(2)
            _runs(q, df.columns[j] if i == 0 else df.iat[i-1, j], 9, i == 0)
            if j and max(len(plain(v)) for v in df.iloc[:, j]) < 34: q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if i == 0: _border(cell, top=8, bottom=4)
            elif i == len(df): _border(cell, bottom=8)
    if note: _runs(D.add_paragraph(), note, 8.5)
    D.save(TAB/f"{name}.docx"); print("  table:", name)
