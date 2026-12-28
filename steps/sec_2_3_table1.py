"""Section 2.3, Table 1: what each approach provides (conceptual)."""
import pandas as pd
from src.io import save_table
def main():
    H = ["Property", "Withheld-unit CV", "Distance-matched CV", "Area of applicability", "Single-round probe", "DMVA"]
    R = [["Question answered", "Average error in a new unit", "Map accuracy at matched distances", "Are the inputs unfamiliar?", "Is the model biased here now?", "Is the evidence sufficient to use the model here?"],
         ["Target labels", "None", "None", "None", "Few", "Few for calibration, more for validation"],
         ["Sees a level shift in this unit", "No", "No", "No", "Yes", "Yes"],
         ["Calibration and test labels separated", "Not applicable", "Not applicable", "Not applicable", "Not specified", "Required"],
         ["Change after validation", "Not treated", "Not treated", "Not treated", "Not treated", "Stated as an assumption and tested"],
         ["Output", "Error distribution", "Accuracy estimate", "Flag", "Bias estimate", "*Release*, or *Observe* with a reason"]]
    save_table(pd.DataFrame(R, columns=H), "Table_01_approaches", "Table 1. What each approach provides when a model is considered for one new geographic unit.", widths=[1.3, 1.2, 1.3, 1.2, 1.2, 1.5])
if __name__ == "__main__": main()
