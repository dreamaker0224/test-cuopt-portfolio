# Results 目錄整理完成報告

**整理時間：** 2026-03-11 07:02

---

## ✅ 完成項目

### 1. 目錄結構重組

已將 `results/` 目錄按**問題類型**重新分類，對應 `script/` 的結構：

```
results/
├── vrp/              # 車輛路徑問題結果
│   ├── cuopt/        (0 檔案 - 待實驗)
│   └── gurobi/       (0 檔案 - 待實驗)
│
├── omega/            # 投資組合優化結果
│   ├── cuopt/        (6 檔案 - 執行日誌)
│   └── gurobi/       (27 檔案 - 完整結果)
│
├── mad/              # 平均絕對偏差問題結果
│   ├── cuopt/        (0 檔案 - 待補充)
│   ├── gurobi/       (1 檔案)
│   └── pulp/         (1 檔案)
│
└── utils/            # 工具和測試結果
    └── testing/      (2 檔案)
```

**總檔案數：** 37 個結果檔案已重新組織

---

## 📊 檔案移動詳情

### Omega 問題結果

**從 Gurobi 移動：**
- ✅ `omega_gurobi_7h.xlsx` → `omega/gurobi/`
- ✅ `omega_gurobi_results.xlsx` → `omega/gurobi/`
- ✅ `comparison_summary.xlsx` → `omega/gurobi/`
- ✅ `multi_window_comparison.png` → `omega/gurobi/`
- ✅ `time_series_comparison.png` → `omega/gurobi/`
- ✅ `GUROBI_FULL_EXECUTION_REPORT.md` → `omega/gurobi/`
- ✅ `MULTI_WINDOW_ANALYSIS_REPORT.md` → `omega/gurobi/`
- ✅ `batch_execution.log` → `omega/gurobi/`
- ✅ `gurobi/trading_time/` 整個目錄 → `omega/gurobi/trading_time/`

**從 cuOpt 移動：**
- ✅ `cuopt/trading_time/` 整個目錄 → `omega/cuopt/trading_time/`

### MAD 問題結果

- ✅ `gurobi/MAD/mad_gurobi_1d.xlsx` → `mad/gurobi/`
- ✅ `cuopt/MAD/` → `mad/cuopt/` (空目錄)
- ✅ `pulp/MAD/mad_pulp_gurobi_1d.xlsx` → `mad/pulp/`

### 測試工具結果

- ✅ `cuopt/testing/` → `utils/testing/`

---

## 📁 新舊結構對照

| 舊位置 | 新位置 | 檔案數 |
|--------|--------|--------|
| `gurobi/` (omega 相關) | `omega/gurobi/` | 8 個主檔案 |
| `gurobi/trading_time/` | `omega/gurobi/trading_time/` | 19 個檔案 |
| `cuopt/trading_time/` | `omega/cuopt/trading_time/` | 6 個檔案 |
| `gurobi/MAD/` | `mad/gurobi/` | 1 個檔案 |
| `pulp/MAD/` | `mad/pulp/` | 1 個檔案 |
| `cuopt/testing/` | `utils/testing/` | 2 個檔案 |

---

## 🎯 整理優勢

✅ **結構一致：** results/ 對應 script/ 的目錄結構
✅ **易於導航：** 按問題類型快速找到對應結果
✅ **分類清晰：** 同問題的不同 solver 結果集中管理
✅ **擴展性佳：** VRP 目錄已預留，隨時可加入結果
✅ **完整備份：** 舊結構完整保留，可隨時還原

---

## ⏳ 待執行步驟

### 步驟 1: 驗證新結構

檢查一些主要檔案：

```bash
# 檢查 Omega Gurobi 結果
ls -lh results/omega/gurobi/*.xlsx

# 檢查 MAD 結果
ls -lh results/mad/*/

# 檢查執行日誌
ls -lh results/omega/cuopt/trading_time/
```

### 步驟 2: 執行清理腳本

確認無誤後：

```bash
cd /home/justin/lab/lingo-to-cuopt-parser/results
./cleanup_old_structure.sh
```

此腳本會：
1. 備份舊結構到 `../archives/results_backup_YYYYMMDD_HHMMSS/`
2. 刪除已移動的舊檔案
3. 清理空目錄

---

## 📝 參考文件

已建立以下文件：

1. **`results/README.md`**
   - 新結構完整說明
   - 各目錄內容介紹
   - 使用範例

2. **`results/cleanup_old_structure.sh`**
   - 安全清理舊結構的腳本

3. **`results/README_old.md`**
   - 舊 README 備份

---

## 🔄 與 Script 目錄的對應關係

| 問題類型 | Script 路徑 | Results 路徑 |
|---------|------------|--------------|
| **VRP** | `script/vrp/cuopt/` | `results/vrp/cuopt/` |
| | `script/vrp/gurobi/` | `results/vrp/gurobi/` |
| **Omega** | `script/omega/cuopt/` | `results/omega/cuopt/` |
| | `script/omega/gurobi/` | `results/omega/gurobi/` |
| **MAD** | `script/mad/cuopt/` | `results/mad/cuopt/` |
| | `script/mad/gurobi/` | `results/mad/gurobi/` |
| | `script/mad/pulp/` | `results/mad/pulp/` |

---

## ⚠️ 注意事項

1. **檔案完整性：**
   - 所有檔案採用複製而非移動
   - 舊結構完整保留
   - 可隨時比對驗證

2. **備份機制：**
   - 舊 README 保存為 `README_old.md`
   - 清理腳本會自動建立時間戳備份

3. **清理建議：**
   - 建議先驗證新結構的檔案完整性
   - 確認能正常存取所有結果檔案
   - 再執行清理腳本移除舊檔案

---

**整理完成！** 🎉

Results 目錄現在與 Script 目錄結構完全對應，便於管理和查找實驗結果。
