# IJGI-2: reproduction code for the release audit (DMVA)

Code, input data, decision logs and results for

> Huang, H.-C.; Peng, S.-C. *Deployment-Matched Validation for GeoAI: A Label-Role and Drift-Bound Audit of Geographic Transferability* (manuscript for the ISPRS International Journal of Geo-Information).

中文說明見 [README.zh-TW.md](README.zh-TW.md)。 [TABLES.md](TABLES.md) lists the program and the output file behind every table, figure and number.

## Run

Python 3.13, all commands from the repository root:

```
pip install -r requirements.txt
python run_all.py              # Figures 1-5, Tables 1-9, S18, S19 from the stored results (about 1 min)
python run_all.py --full       # everything from data/raw (about 1.5 h on 2 cores)
python run_all.py --audits     # as --full, but keeps the fitted models in cache/
python run_all.py --posthoc    # post hoc analyses and checks: Tables S1, S7-S13, S15-S17, S19 and numbers in the text (about 30 min)
python -m checks.check_manuscript MANUSCRIPT.docx SUPPLEMENT.docx    # compares the printed numbers with output/
```

## Folders

| Folder | Content |
|---|---|
| `src/` | Core program. `config.py`: all thresholds. `data.py`: cleaning. `models.py`: LightGBM fits. `roles.py`: label roles. `stage_a.py`: Stage A. `audit.py`: Stage B and the first checker. `synthetic.py`: synthetic tests. `experiments.py`: audits of real data |
| `steps/` | One script per section of the paper, called by `run_all.py` |
| `analyses/` | Post hoc analyses (clustering, drift covariates, error control, spatial calibration, numbers in the text) |
| `checks/` | Role separation, second checker, tail calibration, sensitivity of one hub, comparison with the manuscript |
| `data/raw/`, `data/reference/` | Inputs: register extract, business density, housing price index, county outlines, values of the earlier run R6 |
| `data/*.csv` | Cleaned sales and unrounded results |
| `output/` | Figures, tables, logs |

## Algorithm 1 and the program

| Step | Program |
|---|---|
| A1 | `models.py`, tasks `outer_*` |
| A2 | `models.py`, tasks `inner*`; `stage_a.imitate` |
| A3, A4 | `stage_a.rules_from`, `stage_a.d_pred`, `audit.m_min` (Equation 5) |
| B1 | `roles.assign` assigns the roles; `audit.role_conflict` tests them at the start of `audit.stage_b` and returns O5 before any label is read |
| B2-B5 | `audit.stage_b`; Equations (2) and (3) in `audit.round_stats` |
| Equations (6), (7), (9) | `stage_a.largest_drift`; `stage_a.d_pred`; `steps/sec_4_4_table7_figure5.py` |
| Proposition 2 (i)-(vi) | `audit.check` (from the log) and `checks/check_independent.py` (second implementation, traced reads) |

`python -m checks.check_roles` counts records and addresses that occur in two roles, for every role table of the study (`data/role_separation.csv`; all zero).

## Repairs of the register extract (`src/data.py`)

1. Four metro-only units (68,468 rows): columns shifted by one, moved back.
2. Hualien, Taitung, Pingtung, Yilan, Keelung: hub coordinates in degrees, minutes and seconds, converted to decimal degrees.
3. Tainan: the Taiwan Railway station replaced by the high-speed rail station (22.9252, 120.2857), around which the sales lie.

Result: 299,093 sales, 38,529 addresses, 26 units.

## Details that the paper leaves to the program

| Item | Choice |
|---|---|
| Categorical variables, target | City, district and hub as native LightGBM categories; unit price, not its logarithm |
| Sealed set *E* | The cap of two labels per address does not apply |
| Windows in Equation (6) | Counted with at least two labels; candidate *j* is calibrated on *P* and the earlier windows |
| Empirical Bayes coefficient | A/(A + v), A: between-unit variance of the probe bias, v: mean sampling variance; shrinkage towards 0 |
| sigma_w, rho_c | Mean standard deviation over windows, then median over units; analysis-of-variance estimate, median over units |
| Single-round rules | Level alpha/J, as in the first round of DMVA |
| Regional index (Table 8) | North, Central, South, East; rolling hedonic regression over four quarters, chained, lag of two quarters; national growth if a quarter has fewer than 30 sales |
| Drift bound (Table 8) | Three 12-month periods pooled, then Equation (7) |
| Miaoli | Hub as recorded; `checks/check_miaoli.py` moves it to the high-speed rail station |

## Changes

**January 2027**
- Stage B now makes the role-separation check of step B1 (`role_conflict`). All 3640 audits of real data were repeated; no decision changed. The synthetic tests have one more fault (probe records in the sealed set) and one more safeguard, so their counts differ from the earlier version.
- Scripts moved from the root to `analyses/` and `checks/`. New: `check_roles`, `check_manuscript`, `run_all.py --posthoc`.
- Files of another manuscript (`ijgis_b9/`, `run_ijgis.py`, `output/ijgis_tables/`, the California data and the US county file) and ridership files that no program used were removed. They remain in the history, up to commit `fe98a3b`.

**December 2026**
- This program replaced the earlier reference run R6, whose code is not available. `output/tables/Comparison_with_R6.csv` (Table S12) lists both.

## Sources and licence

Sales: Ministry of the Interior, actual-price register. Price index: Ministry of the Interior (2016 = 100), transcribed from the two sources given in the paper. County outlines: taiwan-atlas (MIT, licence in `data/reference/`). Business density: aggregated counts from the Google Places API; the raw results may not be redistributed. Code: MIT (`LICENSE`).
