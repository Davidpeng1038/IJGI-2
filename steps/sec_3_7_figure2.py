"""Section 3.7, Figure 2: the 26 units by audit outcome (cut-off 11 April 2023, nominal prices, d = 0, delta = 0.10)."""
import json, numpy as np, pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
from src.config import *
from src.io import plt, save_fig
LAT = 1/np.cos(np.radians(23.8))
def arcs():
    T = json.load(open(REF/"taiwan_counties.json")); s, t = T["transform"]["scale"], T["transform"]["translate"]
    return [np.cumsum(np.array(a), 0)*s + t for a in T["arcs"]]
SHOW = {"Taoyuan": "Taoyuan HSR", "Changhua": "Changhua HSR", "Yunlin": "Yunlin HSR", "Chiayi": "Chiayi HSR", "Fu Jen University": "Fu Jen Univ."}
KIND = {"Release": ("o", BLUE, "Release"), "O2": ("s", GREY, "Observe: too few labels"), "O34": ("^", ORANGE, "Observe: no improvement or round limit")}
def main():
    u = pd.read_csv(DATA/"unit_dates.csv"); u = u[(u.price == "nominal") & (u.cutoff == "2023-04-11")].set_index("hub"); h = pd.read_csv(DATA/"hubs.csv", index_col="hub"); k = u.code_dmva.replace({"O3": "O34", "O4": "O34"}); L = arcs()
    fig = plt.figure(figsize=(7, 6.6)); main_ax = fig.add_axes([.015, .06, .5, .925])
    boxes = {"Taipei area": ([121.315, 121.69, 24.93, 25.155], [.61, .69, .375, .25], ["Taipei", "Nangang", "Banqiao", "Songshan", "Fu Jen University", "Daan Forest Park"]),
             "Taichung area": ([120.54, 120.80, 24.05, 24.21], [.61, .385, .375, .25], ["Taichung", "Songzhu", "Wenxin Forest Park"]), "Kaohsiung area": ([120.215, 120.455, 22.575, 22.845], [.68, .08, .235, .25], ["Kaohsiung", "Zuoying", "Gangshan", "Central Park"])}
    inset = {x for b in boxes.values() for x in b[2]}
    def base(ax, x0, x1, y0, y1, hubs, ms):
        ax.add_collection(LineCollection(L, colors="#8C8C8C", linewidths=.6)); ax.set(xlim=(x0, x1), ylim=(y0, y1), xticks=[], yticks=[]); ax.set_aspect(LAT)
        for s in ax.spines.values(): s.set(visible=True, color="#808080")
        for x in hubs: m, c, _ = KIND[k[x]]; ax.plot(h.lon[x], h.lat[x], m, color=c, ms=ms, mec="white", mew=.5, zorder=5)
    base(main_ax, 119.85, 122.1, 21.85, 25.4, h.index, 5.5)
    right = {"Keelung", "Yilan", "Hualien", "Taitung", "Pingtung"}
    for x in h.index:
        if x not in inset: r = x in right; main_ax.annotate(SHOW.get(x, x), (h.lon[x], h.lat[x]), (6 if r else -6, 0), textcoords="offset points", ha="left" if r else "right", va="center", fontsize=7.6, zorder=6)
    OFF = {"Taipei": (0, 8, "center"), "Songshan": (0, 8, "center"), "Nangang": (0, -9, "center"), "Daan Forest Park": (0, -9, "center"), "Banqiao": (-6, 0, "right"), "Fu Jen University": (-6, 0, "right")}
    for t, (b, pos, hs) in boxes.items():
        main_ax.add_patch(Rectangle((b[0], b[2]), b[1]-b[0], b[3]-b[2], fill=False, ls=(0, (4, 2)), lw=1, ec="black", zorder=4)); ax = fig.add_axes(pos); base(ax, *b, hs, 7); ax.set_title(t, fontsize=9, pad=4)
        for x in hs: dx, dy, ha = OFF.get(x, (6, 0, "left")); ax.annotate(SHOW.get(x, x), (h.lon[x], h.lat[x]), (dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=7.6)
    kmdeg = 1/(111.32*np.cos(np.radians(22.1))); main_ax.plot([121.5, 121.5+50*kmdeg], [22.05]*2, "k-", lw=2.5, solid_capstyle="butt"); main_ax.text(121.5+25*kmdeg, 22.09, "50 km", ha="center", fontsize=8)
    main_ax.annotate("", (121.9, 22.72), (121.9, 22.42), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="k")); main_ax.text(121.9, 22.75, "N", ha="center", fontsize=9)
    H = [plt.Line2D([], [], marker=m, ls="", color=c, ms=8, label=f"{t} ({(k == a).sum()})") for a, (m, c, t) in KIND.items()]; fig.legend(handles=H, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(.5, .002), handletextpad=.4)
    save_fig(fig, "Figure_02_map")
if __name__ == "__main__": main()
