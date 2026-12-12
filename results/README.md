# Results 目錄說明

**重組日期：** 2026-03-11 07:00

本目錄存放所有實驗結果，按照問題類型和求解器分類。

---

## 📁 目錄結構

```
results/
├── vrp/              # 車輛路徑問題結果
│   ├── cuopt/        # cuOpt 求解結果
│   └── gurobi/       # Gurobi 求解結果
│
├── omega/            # 投資組合優化結果
│   ├── cuopt/        # cuOpt 求解結果
│   │   └── trading_time/   # 不同交易時間窗口的結果
│   └── gurobi/       # Gurobi 求解結果
│       └── trading_time/   # 不同交易時間窗口的結果
│
├── mad/              # MAD 問題結果
│   ├── cuopt/        # cuOpt 求解結果
│   ├── gurobi/       # Gurobi 求解結果
│   └── pulp/         # PuLP 介面求解結果
│
└── utils/            # 測試和診斷結果
    └── testing/      # 除錯和診斷輸出
```

---

## 📊 各目錄說明

### VRP (車輛路徑問題)
**位置:** `vrp/cuopt/`, `vrp/gurobi/`

目前為空，等待 VRP 實驗結果。

### Omega (投資組合優化)

#### cuOpt 結果 (`omega/cuopt/`)
- **trading_time/**: 不同交易時間窗口的執行日誌
  - `1d_execution.log` - 1 天窗口
  - `1w_execution.log` - 1 週窗口
  - `1m_execution.log` - 1 月窗口
  - `3m_execution.log` - 3 月窗口
  - `1y_execution.log` - 1 年窗口
  - `parallel_execution.log` - 並行執行日誌

#### Gurobi 結果 (`omega/gurobi/`)

**主要結果檔案:**
- `omega_gurobi_7h.xlsx` - 7 小時執行結果
- `omega_gurobi_results.xlsx` - 完整結果
- `comparison_summary.xlsx` - 比較摘要
- `batch_execution.log` - 批次執行日誌

**視覺化:**
- `multi_window_comparison.png` - 多窗口比較圖
- `time_series_comparison.png` - 時間序列比較圖

**分析報告:**
- `GUROBI_FULL_EXECUTION_REPORT.md` - 完整執行報告
- `MULTI_WINDOW_ANALYSIS_REPORT.md` - 多窗口分析報告

**trading_time/ 子目錄:**
- 各時間窗口的詳細結果 (xlsx 檔案)
- 執行日誌
- 性能分析報告（中英文版）
- `logs/` - 歷史日誌備份

### MAD (平均絕對偏差問題)

**Gurobi 結果:** `mad/gurobi/`
- `mad_gurobi_1d.xlsx` - 1 天窗口結果

**PuLP 結果:** `mad/pulp/`
- `mad_pulp_gurobi_1d.xlsx` - 使用 PuLP 介面 + Gurobi 後端的結果

### Utils (工具和測試)

**位置:** `utils/testing/`
- `diagnosis_output.log` - 診斷工具輸出
- `1d_debug_debug.log` - 除錯日誌

---

## 📈 統計資訊

| 問題類型 | Solver | 檔案數 | 主要內容 |
|---------|--------|--------|----------|
| **VRP** | cuOpt | 0 | 待實驗 |
| | Gurobi | 0 | 待實驗 |
| **Omega** | cuOpt | 6 | 執行日誌 |
| | Gurobi | 27 | 結果、報告、視覺化 |
| **MAD** | cuOpt | 0 | 待補充 |
| | Gurobi | 1 | 1d 結果 |
| | PuLP | 1 | 1d 結果 |
| **工具** | - | 2 | 測試日誌 |

---

## ⚠️ 清理舊結構

當確認新結構正確後：
```bash
cd /home/justin/lab/lingo-to-cuopt-parser/results
./cleanup_old_structure.sh
```

---

## 🔗 相關文件
- `../script/README_NEW_STRUCTURE.md` - Script 目錄說明
- `../docs/SCRIPT_REORGANIZATION_REPORT.md` - 整理報告
