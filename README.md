# 重現程式：IJGI 論文（DMVA）與 IJGIS 論文（識別變數檢驗 B9）

本資料夾含兩篇論文的程式，共用 `data/housing_clean.csv`（299,093 筆）與 `data/raw/California_housing.csv`：

| 論文 | 執行 | 程式 | 輸出 |
|---|---|---|---|
| IJGI：圖 1–5、表 1–9、S18、S19 | `python run_all.py` | `src/`、`steps/` | `output/figures/`、`output/tables/` |
| IJGI：4.7 節補充空間分析、A3 與監測檢查 | `run_spatial.py`、`check_A3_and_monitoring.py`（見下） | 同左 | `output/spatial/` |
| IJGI：正文數字、表 S1、S7、S8–S13 | `run_text_values.py`、`run_spatial_calibration.py`、`run_supplementary_tables.py`（見下） | 同左 | `output/` |
| IJGI：表 S15–S17、第二個檢查器、干擾測試、4.3 與 4.4 節新增分析 | `run_error_control.py`、`check_independent.py`、`check_additions.py`（見下） | 同左 | `output/error_control/`、`output/tables/` |

**每張表對應的程式、輸出與舊表號，見 [TABLES.md](TABLES.md)。**

| IJGIS：表 3 的 B9 區塊、附錄表 A1–A4 | `python run_ijgis.py` | `ijgis_b9/` | `output/ijgis_tables/` |

**注意**：`run_all.py` 的釋出規則實驗（表 6–9、S18）與 IJGIS 論文表 4、表 5 是不同的實作，封存期間與設定不同，數值不可互換。IJGIS 論文基準 B1–B8 與表 4、表 5 的原始程式不在本資料夾內。

## IJGIS 部分（ijgis_b9/）

```
pip install -r requirements.txt
python run_ijgis.py          # 用 ijgis_b9/results/ 內已算好的結果產生表格（數秒）
python run_ijgis.py --full   # 全部重新擬合（2 核心約 1 小時；暫存於 cache/ijgis_b9/，不需上傳）
```

| 程式 | 內容 | 稿件位置 |
|---|---|---|
| taiwan_fit.py、taiwan_analyse.py | 臺灣識別變數消融：8 組變數、5 種驗證設計、2 個種子 | 6.1、6.2 節；表 3（B9）；附錄 C，表 A2、A3 |
| california_scope.py | 加州訓練範圍與郡編碼方式 | 6.1 節；附錄 D，表 A4 |
| prop2_check.py | Proposition 2 與式 (4) 的獨立模擬 | 附錄 B，表 A1 |
| public_cases.py | 加州（只用 29 個評估郡訓練、無比率特徵）與凶殺率的獨立重算 | 核對用，未列入稿件表格 |
| make_tables.py | 由 results/ 產生表格 | — |

`results/colsample/` 是每棵樹抽取 90% 變數的敏感度結果（附錄 C）。凶殺率重算需要 `NAT.csv`：請由 GeoDa Data and Lab 的 NCOVR 資料下載，放到 `data/reference/NAT.csv`；沒有此檔時會略過該項並保留已存結果。`data/reference/us_counties-10m.json` 取自 us-atlas 3.0.1 套件。

---

# DMVA 重現程式：IJGI 論文圖 1–5、表 1–9 與補充表 S1–S19

## 執行

```
pip install -r requirements.txt
python run_all.py            # 用 data/ 內已算好的結果，依論文順序產生全部圖表（約 1 分鐘）
python run_all.py --full     # 從 data/raw 原始檔全部重算（2 核心約 1.5 小時）
python run_all.py --audits   # 同上，但沿用 cache/ 已擬合的模型
```

單獨執行某一節：`python -m steps.sec_4_4_table7_figure5`

## 圖表與程式對照（依論文順序）

| 章節 | 程式（steps/） | 輸出 |
|---|---|---|
| 2.3 | sec_2_3_table1.py | 表 1 |
| 3.2 | sec_3_2_figure1_table2.py | 圖 1、表 2 |
| 3.7 | sec_3_7_figure2.py | 圖 2 |
| 3.8 | sec_3_8_table3.py | 表 3 |
| 3.9 | sec_3_9_table4.py | 表 4 |
| 4.1 | sec_4_1_table5.py | 表 5 |
| 4.2 | sec_4_2_figure3_table6_figure4.py | 圖 3、表 6、圖 4 |
| 4.4 | sec_4_4_table7_figure5.py | 表 7、圖 5 |
| 4.5 | sec_4_5_table8.py | 表 8 |
| 4.6 | sec_4_6_table9.py | 表 9 |
| S6.3 | sec_s6_table_s18.py | 表 S18 |
| S6.3 | sec_s6_table_s19.py | 表 S19（讀取 `output/spatial/clustering_summary.csv`） |

圖：`output/figures/*.png`（600 dpi）與 `*.pdf`。表：`output/tables/*.csv` 與可直接貼入稿件的 `*.docx`。

## 補充空間分析（論文 4.7 節，事後加入）

`run_all.py`（含 `--full`）只由已存結果產生表 S19，不會重算本節。重算方式如下，須在本資料夾執行：

```
python -m src.models outer_reference               # 260 個外層模型（已在 cache/ 者略過）
python run_spatial.py                              # 表 S19；漂移與站距、重疊、Moran's I
python check_A3_and_monitoring.py                  # 誤差偏度與每輪錯誤放行率；監測規則在 ±τ 的誤停率
python -m src.models inner12_nominal_2018-04-11    # 2019、2020 同樣各執行一次
python run_spatial.py --short                      # 2021 年 4 月短期情境的釋出（需先完成上列三個內層模型）
```

| `output/spatial/` 檔案 | 內容 |
|---|---|
| clustering_summary.csv、clustering_decisions.csv | 地址與 100、250、500 m 網格分群下的放行結果（表 S19）；網格代替建案 |
| short_horizon_clustering.csv | 短期情境在各種標準誤下的決定 |
| drift_covariates.csv、drift_correlations.csv | 漂移與最近站距離、重疊比例、Moran's I、標籤數 |
| drift_between_units.csv | 依站距分組的漂移相關 |
| check_A3_by_unit_date.csv | 各單元日的偏度與偏誤為 ±τ 時的每輪錯誤放行率 |

這些分析是看過主要結果後才加入，未做多重比較校正。

## 誤差控制檢查與獨立檢查（論文 4.1、4.3–4.7 節與 S5、S6 節，事後加入）

```
python -m src.models outer_reference     # 260 個外層模型（2 核心約 6–8 分鐘；已在 cache/ 者略過）
python run_error_control.py              # 表 S15、S16、S17；4.5 節兩個釋出的修正界限（約 4 分鐘）
python run_error_control.py S15          # 只做表 S15，不需要模型
python check_independent.py --real       # 第二個檢查器、干擾測試、模擬一致性（約 4 分鐘）；不加 --real 則不需要模型
python check_additions.py                # 4.3 節重疊比較、4.4 節損失比與標籤成本；只讀 data/*.csv，不需要模型
```

`check_independent.py` 的 `replay` 依 Algorithm 1 另行寫成，不呼叫 `src/audit.py` 的函式；價格向量由會記錄每次讀取的物件取代。全部通過時結束碼為 0。

這三支程式於 2026-12-30 依論文敘述重新寫成並補入；產生稿件舊數值的原始程式不在本儲存庫。稿件的數值已改為本程式的輸出。表 S15、S16 與原稿逐格相同。表 S17 為隨機模擬，與原稿最多差 0.4 個百分點；Hall 轉換在名目價格下的釋出數由 28 改為 29。隨機輸入的干擾測試數由 8132 改為 5868，真實資料同為 818。

## 正文數字、S4 節與 S5 節

```
python run_text_values.py             # 只出現在正文的數字 → output/text_values.csv（需 outer_reference 模型）
python run_spatial_calibration.py     # S4 節，表 S7（需 outer_reference_nominal_2023-04-11）
python check_miaoli.py                # 苗栗站座標的敏感度（另行擬合 130 個模型，約 4 分鐘）
python run_supplementary_tables.py    # 表 S1、S8–S13 → output/tables/Table_S1_units.csv、output/Supplementary_tables_S8_S13.docx（不需模型）
```

## 核心程式（src/）

`config.py` 全部門檻；`data.py` 資料修復；`models.py` LightGBM 外層與內層模型；`roles.py` 標籤角色；`stage_a.py`；`audit.py` Stage B 與獨立檢查器；`synthetic.py` 合成測試；`experiments.py` 真實資料實驗。

## 原始房價檔的修復（data.py）

1. 輔仁大學、文心森林公園、大安森林公園、中央公園四站共 68,468 列，欄位右移一欄，已移回。
2. 花蓮、臺東、屏東、宜蘭、基隆的站點座標把「度分秒」寫成小數（例：23°59′33″ 寫成 23.5933），已換算。
3. 臺南的站點座標是臺鐵臺南站，成交資料卻在歸仁區，已改為高鐵臺南站（22.9252, 120.2857）。

修復後為 299,093 筆、38,529 個地址，26 站的筆數與平均單價和論文表 S1 相同。

## 論文未寫明、由本程式決定的細節

| 項目 | 本程式的作法 |
|---|---|
| 類別特徵 | 縣市、行政區、站點以 LightGBM 原生類別處理；目標值為單價原值（未取對數）。試過四種組合，此組的未校正平均絕對偏誤最接近論文 |
| 封存集 E | 不套用每地址兩筆的上限（這樣才得到論文的 119 與 117 個單元日） |
| 公式 (6) 的窗口 | 至少 2 筆標籤即計入；第 j 輪候選模型以 P 與先前各窗口校正 |
| 經驗貝氏係數 | A/(A+v̄)：A 為來源站探針偏誤的組間變異，v̄ 為平均抽樣變異；向 0 收縮 |
| σ_w、ρ_c | 各窗口標準差的站內平均，取各站中位數；地址內單因子變異數分析的組內相關 |
| 單輪規則 | 顯著水準用 α/J，與 DMVA 第一輪相同 |
| 區域指數（表 8） | 北、中、南、東四區；四季滾動特徵價格迴歸並鏈結；落後兩季；任一季少於 30 筆時改用全國指數的漲幅 |
| 漂移界限（表 8） | 三個 12 個月期間合併後，取公式 (7) 的次序統計量 |

## 與較早版本（R6）的差異

論文自 v3.0 起以**本程式為 reference run**，正文、表 3–9、表 S1、S7–S13、S15–S19 與圖 1–5 的數值都出自這裡。先前草稿使用的程式（論文 S3 節的 R6）已無法取得，數值不能重現。`output/tables/Comparison_with_R6.csv` 逐項並列兩者，也就是論文表 S12。

* 一致：預設設定 260 次稽核全部 Observe（O1）；第 90 百分位漂移值的超出率遠高於 10%；DMVA 對單輪探針的差異區間包含零。
* 不一致：名目價格的預測界限超出 5/49（R6 為 1/49）；表 8 主要設定的超出率 6/113（R6 為 2/111）；活躍市場釋出 2/0/0 件（R6 為 1/2/2）；Q、S 門檻在平減價格下降低失準比例（R6 沒有）。
* 本程式估得的 ρ_c 較高（0.74–0.89，R6 為 0.61–0.84），所需標籤較多。其餘差異的成因無法釐清。
* 苗栗站沿用原始座標；TSAS 的程式改用高鐵站（相距 4.6 公里）。`python check_miaoli.py` 顯示名目價格 130 個決定中有 7 個因此改變，與探針的比較結論不變。

## 資料來源

* `data/raw/`：您提供的檔案。**軌道運量（MRT、THSR、TR）與加州房價沒有用於任何指定的圖表**，僅保留原檔。
* `data/reference/housing_price_index.csv`：內政部全國住宅價格指數（2016=100），依論文文獻 [43] 的兩個網址抄錄，兩者重疊的季別一致。
* `data/reference/taiwan_counties.json`：taiwan-atlas 套件（MIT 授權）。

## data/*.csv

`housing_clean` 清理後成交；`hubs` 站點與商業密度；`stage_a` 每次稽核的 Stage A 估計值；`unit_dates` 各單元日的規則結果與事後偏誤；`decisions`、`rounds` 每種漂移設定的決定與逐輪統計；`short_horizon` 表 8；`robustness` 表 S18；`synthetic_*` 表 5；`table6`–`table9`、`table_s18`、`figure3a`、`h2_test`、`rule_differences` 為圖表的未四捨五入數值。
