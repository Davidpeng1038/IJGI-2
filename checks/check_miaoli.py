"""Sensitivity of the DMVA decisions to one hub: Miaoli moved from the recorded coordinates to the high-speed rail station (nominal prices).
Stage A is not re-estimated. Works on a temporary copy; nothing in data/ or cache/ is changed. Result: output/spatial/miaoli.csv

  python -m checks.check_miaoli
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]
CODE = '''
import pandas as pd
from src import data, models
from src.config import *
NEW = (24.6055, 120.8255); o = pd.read_csv(DATA/"housing_clean.csv"); h = pd.read_csv(DATA/"hubs.csv", index_col="hub"); m = o.hub == "Miaoli"
print(f"moved by {data.km(h.lat['Miaoli'], h.lon['Miaoli'], *NEW):.1f} km; {m.sum()} sales"); h.loc["Miaoli", ["lat", "lon"]] = NEW; o.loc[m, "hub_km"] = data.km(*NEW, o.lat[m], o.lon[m]); o = o[o.hub_km <= 10]
o.to_csv(DATA/"housing_clean.csv", index=False); h.to_csv(DATA/"hubs.csv", index_label="hub"); models.run(only="outer_reference_nominal")
from src import experiments as X
r = pd.read_csv(DATA/"unit_dates.csv"); r = r[r.price == "nominal"]; u = X.audits("nominal", pd.read_csv(DATA/"stage_a.csv"))[0]; z = r.merge(u, on=["cutoff", "hub"], suffixes=("", "_new")); c = z[z.rel_dmva != z.rel_dmva_new]
print(f"DMVA decisions changed: {len(c)} of {len(z)}"); print(c[["cutoff", "hub", "rel_dmva", "rel_dmva_new"]].to_string(index=False))
for n, w in (("recorded", r), ("moved", u)): x, Re, M, _ = X.outcome(w); v = X.diff(Re, M, "dmva", "probe", x.hub); print(n, "DMVA minus probe (pp):", [round(a, 1) for a in v])
pd.DataFrame([(len(c), *v)], columns=["changed", "difference", "ci_low", "ci_high"]).to_csv("miaoli.csv", index=False)
'''
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(R/"src", Path(t)/"src"); shutil.copytree(R/"data", Path(t)/"data"); subprocess.run([sys.executable, "-c", CODE], cwd=t, env={**os.environ, "PYTHONPATH": t}, check=True); shutil.copy(Path(t)/"miaoli.csv", R/"output/spatial/miaoli.csv")
