# IJGI-2：釋出稽核（DMVA）重現程式

對應稿件：*Deployment-Matched Validation for GeoAI: A Label-Role and Drift-Bound Audit of Geographic Transferability*。本資料夾只含這一篇論文。英文完整說明見 [README.md](README.md)，圖表與程式對照見 [TABLES.md](TABLES.md)。

## 執行（Python 3.13，在本資料夾內）

```
pip install -r requirements.txt
python run_all.py              # 由已存結果產生圖 1–5、表 1–9、S18、S19（約 1 分鐘）
python run_all.py --full       # 從 data/raw 全部重算（2 核心約 1.5 小時）
python run_all.py --audits     # 同上，沿用 cache/ 內的模型
python run_all.py --posthoc    # 事後分析與檢查：表 S1、S7–S13、S15–S17、S19 與正文數字（約 30 分鐘）
python -m checks.check_manuscript 主稿.docx 補充資料.docx   # 逐格核對稿件數字與 output/
```

## 資料夾

| 資料夾 | 內容 |
|---|---|
| `src/` | 核心程式；門檻在 `config.py`，Stage B 在 `audit.py` |
| `steps/` | 依論文章節排列的圖表程式，由 `run_all.py` 呼叫 |
| `analyses/` | 事後分析（原本在根目錄的 `run_*.py`） |
| `checks/` | 檢查程式（原本在根目錄的 `check_*.py`），新增 `check_roles`、`check_manuscript` |
| `data/`、`output/` | 輸入、未四捨五入的結果；圖、表、紀錄 |

## 2027 年 1 月的改動

1. **角色分離檢查（Algorithm 1 步驟 B1）寫入 `stage_b`**：讀取任何標籤前，先確認 P、各驗證窗口與 E 沒有共用紀錄或地址，否則回傳 Observe（O5）。真實資料 3640 次稽核重跑後，決定全部不變。合成測試多了一種錯誤與一道防護，次數因此與舊版不同。
2. 根目錄的程式移入 `analyses/`、`checks/`，改用 `python -m analyses.名稱` 執行。
3. 另一篇論文的檔案（`ijgis_b9/` 等）與沒有程式使用的運量檔已移出；commit `fe98a3b` 以前的歷史仍保留。
