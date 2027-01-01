"""Section 3.8, Table 3: leakage paths; every count is recomputed here."""
import numpy as np, pandas as pd
from src.config import *
from src.models import frame
from src.stage_a import unit
from src.roles import assign, probe
from src.io import save_table
from checks.check_roles import overlap
def main():
    o = frame()["o"]; key = ["date", "lat", "lon", "unit_price", "land", "floor", "bedrooms", "living", "main_area", "age", "parking"]
    rows2 = int((o.groupby("raw_row").hub.nunique() > 1).sum()); adr2 = int((o.groupby("address").hub.nunique() > 1).sum()); dup = int(o.duplicated(key).sum()); shared = 0
    for u in frame()["units"]:
        x = unit(u)
        for c in CUTOFFS:
            shared += sum(r + a for r, a in overlap(x["addr"], *assign(x["addr"], x["date"], c)).values())
    syn = pd.read_csv(DATA/"synthetic_invariants.csv").iloc[0]
    R = [["Same sale in two units", "Each sale belongs to one hub", f"{rows2} sales"], ["Same address in source and target unit", "None needed after the check", f"{adr2} addresses occur in two units"],
         ["Same record or address in two label roles", "At most two labels per address; addresses in *P* or the validation windows removed from *E*; overlap of *V* checked again in B3; overlap of any two roles, including *P* and *E*, checked in B1 before any label is read", f"{shared} records or addresses shared between *E* and *P* or *V*"],
         ["Later source sales in training", "Training sales dated before *t*_{0} (outer) or *t*_{0}′ (inner)", "Enforced in the code"], ["Target labels in Stage A", "Inner models exclude *h* and *g*; Stage A uses no label of *h* and none dated from *t*_{0} on", "Assertion in the code"],
         ["Outcome read before the decision", "Label reads logged by role; *E* opened last", f"Independent checker, {syn.inputs_with_violation} violations in {syn.inputs:,} inputs"], ["Price index published later", "Three-quarter lag", "Current revision used, not the vintage"],
         ["Identical records", f"{dup} records repeat another record in date, coordinates, price and attributes; retained", "Limited by the cap of two labels per address"], ["Business density collected in 2026", "Open", "Sensitivity run (Table S18)"], ["Delay between sale and registration", "Open", "Sensitivity run (Table S18)"]]
    pd.DataFrame([("sales", len(o)), ("addresses", o.address.nunique()), ("unit_dates", 26*len(CUTOFFS)), ("sales_in_two_units", rows2), ("addresses_in_two_units", adr2), ("records_or_addresses_in_two_roles", shared), ("repeated_records", dup)], columns=["check", "count"]).to_csv(DATA/"leakage_checks.csv", index=False)
    save_table(pd.DataFrame(R, columns=["Path", "Control", "Check"]), "Table_03_leakage", f"Table 3. Leakage paths, controls and checks. Counts refer to the {len(o):,} sales, {o.address.nunique():,} addresses and {26*len(CUTOFFS)} unit-dates of the reference run.", widths=[1.3, 2.2, 1.6])
if __name__ == "__main__": main()
