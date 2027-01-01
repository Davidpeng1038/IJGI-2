"""Section 3.2, Figure 1 (flow of Algorithm 1) and Table 2 (label roles)."""
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from src.config import *
from src.io import plt, save_fig, save_table
def figure1():
    fig = plt.figure(figsize=(6.6, 6.2)); ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, 100), ylim=(0, 94)); ax.axis("off"); K = "#444444"
    def box(x, y, w, h, t, fc="white", ec=K, tc="black", fs=8.6, lw=1.2, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc=fc, ec=ec, lw=lw)); ax.text(x+w/2, y+h/2, t, ha="center", va="center", fontsize=fs, color=tc, linespacing=1.4, weight="bold" if bold else "normal")
    def line(P, c=K): ax.plot(*zip(*P[:-1]), color=c, lw=1.2, solid_joinstyle="miter"); ax.annotate("", P[-1], P[-2], arrowprops=dict(arrowstyle="-|>,head_width=.2,head_length=.45", color=c, lw=1.2, shrinkA=0, shrinkB=0))
    lab = lambda x, y, t, c=K, ha="left": ax.text(x, y, t, fontsize=8.6, color=c, ha=ha, va="center", linespacing=1.35)
    box(2, 74, 96, 18, "", "#EAF1FB", BLUE, lw=1.6); box(2, 17, 96, 53, "", "#FCF0EA", ORANGE, lw=1.6)
    ax.text(4, 89.3, r"Stage A   Development audit (source units only; labels dated before $t_0$)", color=BLUE, weight="bold", fontsize=9.8, va="center")
    ax.text(4, 67.3, r"Stage B   Release audit (once per target unit $h$)", color=ORANGE, weight="bold", fontsize=9.8, va="center")
    A = ["A1  Withhold each\nsource unit in turn;\nrecord its bias", "A2  Withhold pairs;\nimitate Stage B in\n" + r"[$t_0'$, $t_0$)", "A3  Select $m_{cal}$;\nestimate $\\sigma_w$, $\\rho_c$ and\ndrift statistic $\\hat{d}$", "A4  Derive $m_{min}$;\nfreeze rules $\\Theta$ and\nthe source model"]
    for i, t in enumerate(A):
        box(4+23.6*i, 76, 21.2, 10.6, t)
        if i: line([(4+23.6*i-2.4, 81.3), (4+23.6*i, 81.3)])
    B = [(57, "B1  Assign $P$, $V_1,\\ldots,V_J$ and $E$ by date and address.\nRoles disjoint? $m_{min}$ defined? $P$ complete?"), (47.6, "B2  Fit $m_{cal}$ on $C_j$; freeze the candidate\nbefore any label of $V_j$ is read"),
         (38.2, "B3  $V_j$ on time, large enough, and disjoint from\n$P$, earlier $V$ and $E$? Then read its labels"), (28.8, "B4  $U_j \\leq \\tau$, gate $Q$ and gate $S$ all met?"), (19.4, "B5  Last round, or improvement below $\\varepsilon$?")]
    for i, (y, t) in enumerate(B):
        box(25, y, 47, 6.8, t)
        if i: line([(48.5, y+9.4), (48.5, y+6.8)])
    line([(65, 74), (65, 63.8)]); lab(66, 72, r"frozen $\Theta$")
    for y, t in ((55.7, "yes"), (36.9, "yes"), (27.5, "no")): lab(49.4, y, t)
    box(79, 36.6, 16.5, 10, "Observe\n+ reason code", K, K, "white", 9, bold=True); box(5, 28.5, 13, 7.2, "Release", BLUE, BLUE, "white", 10, bold=True)
    line([(72, 60.4), (87, 46.6)]); lab(80.8, 55.2, "no (O1, O2, O5)"); line([(72, 41.6), (79, 41.6)]); lab(75.5, 43.3, "no", ha="center"); lab(75.5, 39.6, "O2, O5", ha="center")
    line([(72, 22.8), (87, 36.6)]); lab(80.5, 27, "yes (O3, O4)"); line([(25, 32.2), (18, 32.2)]); lab(20, 33.9, "yes", ha="center")
    line([(25, 22.8), (22, 22.8), (22, 51), (25, 51)], BLUE); lab(4, 44.2, "no: $V_j$ joins\n$C_{j+1}$ and is\nnever reused\nfor validation", BLUE)
    box(23, 4, 51, 7.5, "After every decision is logged: open $E$;\nreport bias, miscalibrated releases and coverage", "#EFEFEF")
    line([(11.5, 28.5), (11.5, 7.7), (23, 7.7)]); line([(92, 36.6), (92, 7.7), (74, 7.7)]); save_fig(fig, "Figure_01_algorithm")
def main():
    figure1()
    R = [["Probe *P*", "Target labels dated before *t*_{0}", "Diagnosis; first calibration set *C*_{1}", "Evidence for release"], ["Calibration *C*_{j}", "*P* and the validation labels of earlier rounds", "Fitting the candidate of round *j*", "Evidence for release in round *j*"],
         ["Validation *V*_{j}", "New labels, never read before round *j*", "Release test in round *j*", "Fitting before the test; reuse for validation"], ["Evaluation *E*", "Later labels, sealed until every decision is logged", "Retrospective assessment", "Any decision or threshold"]]
    save_table(pd.DataFrame(R, columns=["Role", "Content", "Permitted use", "Prohibited use"]), "Table_02_label_roles", "Table 2. Label roles in DMVA.", widths=[1, 2, 1.7, 1.7])
if __name__ == "__main__": main()
