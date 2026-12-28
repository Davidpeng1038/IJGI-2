"""
IJGIS manuscript: unit-identifier test (B9) and Appendices B to D.

  python run_ijgis.py            tables from the stored results (seconds)
  python run_ijgis.py --full     refit everything (about 1 hour on 2 cores); finished Taiwanese fits are kept in cache/ijgis_b9
"""
import argparse, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent; B = R/"ijgis_b9"; RES = B/"results"; OUT = R/"output/ijgis_tables"; CACHE = R/"cache/ijgis_b9"
CLEAN, CAL, ATLAS, NAT = R/"data/housing_clean.csv", R/"data/raw/California_housing.csv", R/"data/reference/us_counties-10m.json", R/"data/reference/NAT.csv"
def run(script, *args, log=None, ok=(0,)):
    print(f"=== {script} {' '.join(str(a) for a in args[2:])}", flush=True)
    p = subprocess.run([sys.executable, str(B/script), *map(str, args)], stdout=subprocess.PIPE if log else None, text=True)
    if log: Path(log).write_text(p.stdout, encoding="utf-8"); print(p.stdout)
    if p.returncode not in ok: sys.exit(p.returncode)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--full", action="store_true"); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.full:
        run("prop2_check.py", log=RES/"prop2_check.txt")
        run("taiwan_fit.py", CLEAN, CACHE/"main", "all", "0,1", "native")
        run("taiwan_fit.py", CLEAN, CACHE/"main", "full", "0,1", "ordinal", "louo")
        run("taiwan_analyse.py", CLEAN, CACHE/"main", RES, log=RES/"taiwan_analyse.txt")
        run("taiwan_fit.py", CLEAN, CACHE/"colsample", "full,no_ids,neither", "0,1", "native", "louo", "0.9")
        run("taiwan_analyse.py", CLEAN, CACHE/"colsample", RES/"colsample")
        run("california_scope.py", CAL, ATLAS, NAT, RES)
        if NAT.exists(): run("public_cases.py", CAL, ATLAS, NAT, RES, log=RES/"public_cases.txt")
        else: print("NAT.csv not found: the homicide check is skipped and the stored results are kept (see README.md)")
    run("make_tables.py", RES, OUT)
if __name__ == "__main__": main()
