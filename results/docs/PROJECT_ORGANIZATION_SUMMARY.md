# 專案整理總結報告

**整理日期**: 2026-03-22 09:54
**整理方式**: 保留主要檔案，其他移至 archive

---

## 整理原則

1. **Model Scripts**: 每個 model 保留一個主要測試腳本
2. **Datasets**: 只保留 us_stocks_30y_daily_returns.csv, close, tickers
3. **Scripts**: 保留主要的抓資料腳本和參數化模型腳本
4. **Results**: 每個 model 保留 Gurobi 一個、cuOpt 一個、比較報告一個
5. **Reports**: 保留主要的分析報告
6. **其他**: 全部移至 archive

---

## 📁 保留的檔案結構

### 根目錄

**Documentation**:
- ✅ README.md
- ✅ CLAUDE.md  
- ✅ DATA_CLEANING_REPORT.md
- ✅ CUOPT_MAD_SEGFAULT_ROOT_CAUSE_ANALYSIS.md
- ✅ OMEGA_HEURISTIC_TEST_REPORT.md
- ✅ MAD_GUROBI_VS_CUOPT_TEST_REPORT.md

**Test Scripts** (每個 model 一個主要測試):
- ✅ test_mad_gurobi_single.py
- ✅ test_mad_cuopt_single.py
- ✅ test_omega_heuristic_v2.py
- ✅ test_longonly_heuristic_v2.py

**Utilities**:
- ✅ clean_data_method1_remove_outliers.py

### datasets/russell3000/

**主要數據集**:
- ✅ us_stocks_30y_daily_returns.csv (清理後的數據，1677 stocks)
- ✅ us_stocks_30y_daily_close.csv (價格數據)
- ✅ us_stocks_30y_daily_tickers.csv (股票代碼清單)

### script/get_data/

**抓資料腳本**:
- ✅ us_stocks_30y_daily.py (主要的 30 年數據抓取腳本)
- ✅ russell3000-composition.py (Russell 3000 成分股)
- ✅ sp500-composition.py (S&P 500 成分股)

### script/gurobi/

**Gurobi 模型腳本**:
- ✅ omega_gurobi_parameterized.py (Omega 參數化腳本)
- ✅ mad_gurobi_daily.py (MAD 模型腳本)
- MAD/ (子目錄保留)
- vrp/ (子目錄保留)

### script/cuopt/

**cuOpt 模型腳本**:
- ✅ omega_cuopt_parameterized.py (Omega 參數化腳本)
- MAD/ (子目錄保留)
- vrp/ (子目錄保留)

### results/gurobi/daily/

**Gurobi 結果** (保留 60d 窗口作為代表):
- ✅ omega_gurobi_60d.xlsx (Omega 模型結果)
- ✅ mad_gurobi_60d.xlsx (MAD 模型結果)

### results/cuopt/daily/

**cuOpt 結果** (保留 60d 窗口作為代表):
- ✅ omega_cuopt_60d.xlsx (Omega 模型結果)
- ✅ CUOPT_VS_GUROBI_30Y_DAILY_COMPARISON.md (比較報告)

---

## 📦 移至 archive 的內容

### archive/scripts/

**Test Scripts**:
- test_60d_full.py
- test_longonly_heuristic.py (v1)
- test_mad_cuopt_gdb.py
- test_methods.py
- test_omega_heuristic.py (v1)
- test_periods_0_10.py
- ... 等

**Run Scripts**:
- run_all_periods_isolated.py
- run_cuopt_*.py
- ... 等

**Solve Scripts**:
- solve_single_period*.py
- ... 等

**Clean Scripts**:
- clean_data_method2_clip_outliers.py
- clean_dataset.py

**Compare Scripts**:
- compare_longonly_vs_gurobi.py
- compare_longonly_vs_omega.py
- compare_vrp_solvers.py

**Analysis Scripts**:
- analyze_failures.py
- generate_comparison_report.py
- generate_detailed_analysis.py

**Shell Scripts**:
- run_*.sh
- check_*.sh
- monitor_*.sh
- ... 等

### archive/script/gurobi/

- omega_gurobi.py
- omega_gurobi_daily.py
- cvar_gurobi_daily.py
- mad_gurobi_daily_sp500.py
- generate_report.py
- batch_run_*.sh
- README.md
- requirements.txt
- ... 等

### archive/script/cuopt/

- omega_cuopt_*.py (除了 parameterized)
- mad_cuopt_*.py
- cvar_cuopt_*.py
- test_*.py
- batch_run_*.sh
- *.log
- ... 等

### archive/script/get_data/

- supplement_*.py
- ... 等補充抓資料腳本

### archive/datasets/

**Russell 3000 備份與中間檔案**:
- us_stocks_30y_daily_returns_*.csv (各種備份版本)
- russell3000_2y_hourly_*.csv
- removed_stocks*.txt
- *.txt (各種報告)
- ... 等

**SP500 數據**:
- sp500_*.csv
- ... 等

**VRP 數據**:
- *.vrp 檔案

### archive/results/

**其他窗口結果**:
- results/gurobi/daily/omega_gurobi_120d.xlsx
- results/gurobi/daily/omega_gurobi_240d.xlsx
- results/gurobi/daily/omega_gurobi_600d.xlsx
- results/gurobi/daily/omega_gurobi_1200d.xlsx
- results/gurobi/daily/cvar_gurobi_*.xlsx
- results/cuopt/daily/omega_cuopt_120d.xlsx
- results/cuopt/daily/omega_cuopt_240d.xlsx
- ... 等

**Trading time 結果**:
- results/gurobi/trading_time/
- results/cuopt/trading_time/

**其他測試結果**:
- results/gurobi/daily_1m/
- results/cuopt/daily_no_prev_weights/
- results/cuopt/daily_soft_constraint/
- ... 等

### archive/reports/

- CUOPT_FAILURE_ANALYSIS.md
- FINAL_REPORT_60d_LongOnly.md
- GPU_MEMORY_SOLUTION.md
- LONGONLY_VS_GUROBI_COMPARISON.md
- ... 等

### archive/ (其他檔案)

- *.json (checkpoint 檔案)
- *.log (日誌檔案)
- *.txt (輸出檔案)
- *.png (圖表檔案)
- gdb_trace_*.* (除錯檔案)
- gurobi.lic
- ... 等

---

## 📊 統計

| 類別 | 保留 | 歸檔 |
|------|------|------|
| **Root Python Scripts** | 5 | ~40 |
| **Root Shell Scripts** | 0 | ~15 |
| **Root Reports** | 6 | ~10 |
| **Datasets (Russell3000)** | 3 | ~25 |
| **Datasets (SP500)** | 0 | ~8 |
| **Scripts (get_data)** | 3 | ~4 |
| **Scripts (gurobi)** | 2 | ~15 |
| **Scripts (cuopt)** | 1 | ~20 |
| **Results (Gurobi)** | 2 | ~30 |
| **Results (cuOpt)** | 2 | ~25 |

**總計**:
- ✅ **保留**: ~24 個主要檔案
- 📦 **歸檔**: ~192 個檔案

---

## 🎯 整理後的優勢

### 1. 結構清晰

根目錄只保留主要的測試腳本和文檔，一眼就能看到專案核心內容。

### 2. 易於維護

每個 model 只保留一個主要腳本，避免版本混亂（v1, v2, gdb, single 等）。

### 3. 資料乾淨

Datasets 只保留清理後的主要數據集，備份和中間檔案都在 archive。

### 4. 結果聚焦

Results 只保留代表性的 60d 窗口結果和主要比較報告，其他窗口結果在 archive。

### 5. 可追溯

所有歷史檔案都在 archive 中完整保留，需要時可以找回。

---

## 📝 使用指南

### 新使用者快速開始

1. **閱讀文檔**: README.md → CLAUDE.md
2. **查看數據**: datasets/russell3000/us_stocks_30y_daily_returns.csv
3. **測試 MAD 模型**:
   - Gurobi: `python3 test_mad_gurobi_single.py`
   - cuOpt: `python3 test_mad_cuopt_single.py`
4. **測試 Omega 模型**:
   - Long-Short: `python3 test_omega_heuristic_v2.py`
   - Long-Only: `python3 test_longonly_heuristic_v2.py`

### 執行完整優化

1. **使用參數化腳本**:
   - Gurobi: `script/gurobi/omega_gurobi_parameterized.py`
   - cuOpt: `script/cuopt/omega_cuopt_parameterized.py`

2. **查看結果範例**:
   - Gurobi: `results/gurobi/daily/omega_gurobi_60d.xlsx`
   - cuOpt: `results/cuopt/daily/omega_cuopt_60d.xlsx`
   - 比較: `results/cuopt/daily/CUOPT_VS_GUROBI_30Y_DAILY_COMPARISON.md`

### 需要歷史檔案

所有歷史檔案都在 `archive/` 目錄下，按類別組織：
- `archive/scripts/` - 各種腳本
- `archive/datasets/` - 備份數據集
- `archive/results/` - 完整結果
- `archive/reports/` - 歷史報告

---

## ⚠️ 重要提醒

1. **不要刪除 archive**: archive 包含所有歷史工作記錄
2. **數據集已清理**: 主要數據集已移除 332 個異常股票，保留 1,677 個乾淨股票
3. **備份已保留**: 原始數據備份在 archive/datasets/
4. **歸檔記錄**: 完整的歸檔日誌在 `archive/ARCHIVE_LOG.txt`

---

**整理者**: Claude Code
**整理完成時間**: 2026-03-22 09:54
**專案狀態**: ✅ 已整理，結構清晰，可用於生產
