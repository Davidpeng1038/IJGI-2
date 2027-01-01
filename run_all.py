"""
Reproduce all figures and tables in manuscript order.

  python run_all.py            tables and figures from the results stored in data/ (about one minute)
  python run_all.py --full     everything from data/raw: cleaning, about 5,500 LightGBM fits, audits, synthetic tests (about 1.5 h on 2 cores)
  python run_all.py --audits   as --full, but keeps the cached model predictions in cache/
  python run_all.py --posthoc  post hoc analyses and checks of Sections 4.1-4.7 and S4-S6 (about 30 min; fits the models that are missing in cache/)
"""
import argparse, shutil, subprocess, sys, time, importlib
from src.config import DATA, CACHE
SECTIONS = [("2.3  Release Decisions and Risk Control: Table 1", "sec_2_3_table1"), ("3.2  Algorithm: Figure 1, Table 2", "sec_3_2_figure1_table2"), ("3.7  Data: Figure 2", "sec_3_7_figure2"),
            ("3.8  Control of Data Leakage: Table 3", "sec_3_8_table3"), ("3.9  Reference Run and Settings: Table 4", "sec_3_9_table4"), ("4.1  Synthetic Tests: Table 5", "sec_4_1_table5"),
            ("4.2  H1: Figure 3, Table 6, Figure 4", "sec_4_2_figure3_table6_figure4"), ("4.4  Which Components Changed the Result: Table 7, Figure 5", "sec_4_4_table7_figure5"),
            ("4.5  A Deployment Setting in Which Release Is Possible: Table 8", "sec_4_5_table8"), ("4.6  What Observe Reveals: Table 9", "sec_4_6_table9"), ("S6.3 Geographic Independence and Robustness: Table S18", "sec_s6_table_s18"), ("S6.3 Address against development clustering: Table S19", "sec_s6_table_s19")]
def step(title, name, **kw):
    t = time.time(); print(f"\n=== {title}", flush=True); importlib.import_module(f"steps.{name}").main(**kw); print(f"    ({time.time()-t:.0f} s)", flush=True)
POSTHOC = ["checks.check_roles", "src.models outer_reference", "src.models inner12_nominal_2018-04-11", "src.models inner12_nominal_2019-04-11", "src.models inner12_nominal_2020-04-11", "analyses.run_spatial", "analyses.run_spatial --short", "steps.sec_s6_table_s19",
           "checks.check_A3_and_monitoring", "analyses.run_error_control", "analyses.run_spatial_calibration", "analyses.run_text_values", "checks.check_independent --real", "checks.check_additions", "checks.check_miaoli", "steps.zz_compare", "analyses.run_supplementary_tables"]
def posthoc():
    """Every analysis runs as its own process; output/logs/posthoc.log keeps what it prints. check_additions also goes to output/error_control/additions.txt."""
    from src.config import LOG, ROOT
    with open(LOG/"posthoc.log", "w", encoding="utf-8") as f:
        for c in POSTHOC:
            t = time.time(); print(f"=== {c}", flush=True); p = subprocess.run([sys.executable, "-m", *c.split()], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8"); f.write(f"=== {c}\n{p.stdout}\n"); f.flush()
            if c == "checks.check_additions": (ROOT/"output/error_control/additions.txt").write_text(p.stdout, encoding="utf-8")
            print(f"    exit code {p.returncode} ({time.time()-t:.0f} s)", flush=True)
            if p.returncode: print(p.stdout[-3000:]); sys.exit(p.returncode)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--full", action="store_true"); ap.add_argument("--audits", action="store_true"); ap.add_argument("--posthoc", action="store_true"); a = ap.parse_args()
    if a.posthoc: return posthoc()
    full = a.full or a.audits or not (DATA/"robustness.csv").exists()
    if a.full: shutil.rmtree(CACHE, ignore_errors=True)
    if full or not (DATA/"housing_clean.csv").exists(): step("Data preparation", "s00_prepare_data")
    if full:
        step("Source models", "s01_fit_models"); step("Audits", "s02_audits")
        from steps import sec_4_1_table5 as s; print("\n=== Synthetic tests (used by Tables 3 and 5)"); s.main()
    for t, n in SECTIONS: step(t, n, **({"quick": True} if n == "sec_4_1_table5" else {}))
    step("Comparison with the earlier run R6", "zz_compare"); print("\nDone. See output/figures and output/tables.")
if __name__ == "__main__": main()
