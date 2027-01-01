# Tables, figures and numbers: program and output

Run every module from the repository root with `python -m`. Files without a folder are in `output/tables/`.

## Main article

| Item | Program | Output |
|---|---|---|
| Table 1 | `steps.sec_2_3_table1` | `Table_01_*` |
| Figure 1, Table 2 | `steps.sec_3_2_figure1_table2` | `output/figures/Figure_01_*`, `Table_02_*` |
| Figure 2 | `steps.sec_3_7_figure2` | `output/figures/Figure_02_*` |
| Table 3 | `steps.sec_3_8_table3` | `Table_03_*`, `data/leakage_checks.csv` |
| Table 4 | `steps.sec_3_9_table4` | `Table_04_*` |
| Table 5 | `steps.sec_4_1_table5` | `Table_05_*`, `data/synthetic_*.csv` |
| Figure 3, Table 6, Figure 4 | `steps.sec_4_2_figure3_table6_figure4` | `output/figures/Figure_03_*`, `Table_06_*`, `output/figures/Figure_04_*` |
| Table 7, Figure 5 | `steps.sec_4_4_table7_figure5` | `Table_07_*`, `output/figures/Figure_05_*` |
| Table 8 | `steps.sec_4_5_table8` | `Table_08_*` |
| Table 9 | `steps.sec_4_6_table9` | `Table_09_*` |

## Supplementary Materials

| Item | Program | Output |
|---|---|---|
| Table S1 | `analyses.run_supplementary_tables` | `Table_S1_units.csv` |
| Tables S2-S6, S14 | compiled by hand | - |
| Table S7 | `analyses.run_spatial_calibration` | `Table_S7_*` |
| Tables S8-S13 | `analyses.run_supplementary_tables` | `output/Supplementary_tables_S8_S13.docx` |
| Table S15 | `analyses.run_error_control S15` | `Table_S15_*`, `output/error_control/two_error_rates.csv` |
| Table S16 | `analyses.run_error_control S16` | `Table_S16_*`, `output/error_control/drift_exceedance_by_unit_date.csv` |
| Table S17 | `analyses.run_error_control S17` | `Table_S17_*`, `output/error_control/tail_calibration_*.csv`, `decisions_by_bound.csv` |
| Table S18 | `steps.sec_s6_table_s18` | `Table_S18_*` |
| Table S19 | `analyses.run_spatial`, then `steps.sec_s6_table_s19` | `Table_S19_*`, `output/spatial/clustering_*.csv` |

## Numbers in the text only

| Section | Content | Program | Output |
|---|---|---|---|
| 3.3, 3.7, 3.8, 4.2-4.7 | Numbers in the text | `analyses.run_text_values` | `output/text_values.csv` |
| 3.6, 4.1 | Role separation in every role table | `checks.check_roles` | `data/role_separation.csv` |
| 4.1 | First checker, safeguards disabled | `src/synthetic.py`, `src/audit.py` | `data/synthetic_invariants.csv` |
| 4.1, S6.2 | Second checker, interference tests, role conflict, agreement with Equation (2), exact rates and power | `checks.check_independent --real` | `output/error_control/second_checker.json` |
| 4.3, 4.4 | Overlapping and stand-alone units; loss ratios; labels per correct release | `checks.check_additions` | `output/error_control/additions.txt` |
| 4.5 | The two short-horizon releases under each bound | `analyses.run_error_control short` | `output/error_control/short_horizon_bounds.csv` |
| 4.7, S6.3 | Skewness and false-release rate per round; monitoring rule | `checks.check_A3_and_monitoring` | `output/spatial/check_A3_by_unit_date.csv` |
| 4.7, S6.3 | Hub of Miaoli moved | `checks.check_miaoli` | `output/spatial/miaoli.csv` |
| 4.8 | Fitting times | `src.models` | `output/logs/model_fits.log` |

`python -m checks.check_manuscript MANUSCRIPT.docx SUPPLEMENT.docx` compares all tables with these files, and the main numbers in the text.
