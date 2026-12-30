# 論文表號、程式與輸出對照（IJGI 稿件 v3.5 起）

表號 S1–S19 對應 Supplementary Materials。「舊表號」是 v3.4 以前稿件與本儲存庫 2026-12-29 以前使用的編號。

## 主文

| 論文 | 舊表號 | 程式 | 輸出 |
|---|---|---|---|
| 圖 1、表 2 | 同 | `steps/sec_3_2_figure1_table2.py` | `output/figures/Figure_01_*`、`output/tables/Table_02_*` |
| 表 1 | 同 | `steps/sec_2_3_table1.py` | `Table_01_*` |
| 圖 2 | 同 | `steps/sec_3_7_figure2.py` | `Figure_02_*` |
| 表 3 | 同 | `steps/sec_3_8_table3.py` | `Table_03_*` |
| 表 4 | 同 | `steps/sec_3_9_table4.py` | `Table_04_*` |
| 表 5 | 同 | `steps/sec_4_1_table5.py` | `Table_05_*` |
| 圖 3、表 6、圖 4 | 同 | `steps/sec_4_2_figure3_table6_figure4.py` | `Figure_03_*`、`Table_06_*`、`Figure_04_*` |
| 表 7、圖 5 | 同 | `steps/sec_4_4_table7_figure5.py` | `Table_07_*`、`Figure_05_*` |
| 表 8 | 同 | `steps/sec_4_5_table8.py` | `Table_08_*` |
| 表 9 | 同 | `steps/sec_4_6_table9.py` | `Table_09_*` |

## 補充材料

| 論文 | 舊表號 | 程式 | 輸出 |
|---|---|---|---|
| 表 S1 | A1 | `run_supplementary_tables.py` | `output/tables/Table_S1_units.csv` |
| 表 S2–S6 | A2–A6 | 文字整理，無程式 | — |
| 表 S7 | A7 | `run_spatial_calibration.py` | `Table_S7_spatial_calibration.*` |
| 表 S8–S13 | A8–A13 | `run_supplementary_tables.py` | `output/Supplementary_tables_S8_S13.docx` |
| 表 S14 | A14 | 文字整理，無程式 | — |
| 表 S15 | A15 | `run_error_control.py S15` | `Table_S15_two_error_rates.*`、`output/error_control/two_error_rates.csv` |
| 表 S16 | A16 | `run_error_control.py S16` | `Table_S16_exceedance.*`、`output/error_control/drift_exceedance_by_unit_date.csv` |
| 表 S17 | A17 | `run_error_control.py S17` | `Table_S17_tail_calibration.*`、`output/error_control/tail_calibration_*.csv`、`decisions_by_bound.csv` |
| 表 S18 | 表 10 | `steps/sec_s6_table_s18.py` | `Table_S18_robustness.*` |
| 表 S19 | 表 11 | `run_spatial.py`，再執行 `steps/sec_s6_table_s19.py` | `Table_S19_clustering.*` |

## 只出現在正文的數字

| 章節 | 內容 | 程式 | 輸出 |
|---|---|---|---|
| 3.3、3.7、4.2–4.7 | 正文數字 | `run_text_values.py` | `output/text_values.csv` |
| 4.1 | 第一個檢查器、關閉防護測試 | `src/synthetic.py`、`src/audit.py` | `data/synthetic_invariants.csv` |
| 4.1、S6.2 | 第二個檢查器、干擾測試、破壞前提的測試、與式 (2) 的一致性、一千萬次單輪模擬、檢定力 | `check_independent.py --real` | `output/error_control/second_checker.json` |
| 4.3、4.4 | 重疊與獨立站區的比較；損失比與標籤成本 | `check_additions.py` | `output/error_control/additions.txt` |
| 4.5 | 兩個短期釋出在各種修正界限下的 U | `run_error_control.py short` | `output/error_control/short_horizon_bounds.csv` |
| 4.7、S6.3 | 誤差偏度與每輪錯誤放行率；監測規則 | `check_A3_and_monitoring.py` | `output/spatial/check_A3_by_unit_date.csv` |
| 4.7、S6.3 | 苗栗站座標敏感度 | `check_miaoli.py` | 畫面輸出 |

`output/ijgis_tables/` 的 `Table_A1`–`Table_A4` 屬於另一篇論文，與本對照表無關。
