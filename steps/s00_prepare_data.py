"""Repair and filter the register extract -> data/housing_clean.csv, hubs.csv, cleaning_log.csv; tidy the ridership files."""
import pandas as pd
from src.config import *
from src import data
def main():
    o, h, s, n = data.build(); o.to_csv(DATA/"housing_clean.csv", index=False); h.to_csv(DATA/"hubs.csv", index_label="hub")
    pd.concat([pd.DataFrame([("Records realigned (columns shifted by one)", n)], columns=s.columns), s]).to_csv(DATA/"cleaning_log.csv", index=False); print(s.to_string(index=False))
if __name__ == "__main__": main()
