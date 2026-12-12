# 資料夾整理報告

**整理日期**：2026-03-19 05:10
**執行者**：Claude Code

---

## 整理摘要

### 整理前
- **總文件數**：154 個文件/目錄
- **根目錄文件**：~140 個
- **狀態**：非常混亂，大量日誌、測試文件、備份散落在根目錄

### 整理後
- **總文件數**：47 個（根目錄）
- **減少**：~100 個文件移至 archives/
- **狀態**：清晰有序，易於維護

---

## 整理動作明細

### 1. 日誌文件 → `archives/logs/`
移動了 **32 個日誌文件**：
- batch*.log（批次執行日誌）
- cuopt_*.log（cuOpt 執行日誌）
- debug_cuopt_*.log（調試日誌）
- *_execution.log（執行日誌）
- retry_*.log（重試日誌）
- full_*.log（完整執行日誌）
- test_*.log（測試日誌）
- supplement_*.log（數據補充日誌）
- russell3000_*.log（數據下載日誌）
- us_stocks_*.log（美股數據日誌）

### 2. 調試數據 → `archives/debug_data/`
移動了 **8 個 Excel 文件**：
- debug_cuopt_*.xlsx（調試數據）
- cuopt_test_*.xlsx（測試結果）
- cuopt_output.xlsx（輸出數據）
- cuopt_process_isolated.xlsx（進程隔離測試）

### 3. 測試腳本 → `archives/test_scripts/`
移動了 **10 個測試腳本**：
- test_*.py（各種測試腳本）
- test_process_isolation*.py（進程隔離測試）
- test_clean_data_short.py（數據清理測試）

### 4. 舊執行腳本 → `archives/old_scripts/`
移動了 **30+ 個腳本**：
- monitor_*.sh（監控腳本）
- show_*.sh（展示腳本）
- explain_*.sh（說明腳本）
- check_*.sh（檢查腳本）
- run_*_docker.sh（Docker 執行腳本）
- run_pulp_*.sh（PuLP 執行腳本）
- run_gurobi_vs_cuopt_*.sh（比較腳本）
- *.sh.bak（備份文件）
- execute_*.sh（執行腳本）
- TRACE_INSTRUCTIONS.sh（追蹤指令）

### 5. 臨時數據 → `archives/temp_data/`
移動了 **6 個數據文件**：
- cuopt_analysis_data.json（分析數據）
- cuopt_vs_gurobi_comparison.json（比較數據）
- process_isolation_test_results.csv（測試結果）
- cuopt_pid.txt（進程 ID）
- error_log.txt（錯誤日誌）
- failed_periods.txt（失敗期數）

### 6. 臨時 Python 腳本 → `archives/temp_scripts/`
移動了 **6 個腳本**：
- clean_and_run_cuopt.py
- merge_test_batch.py
- omega_cuopt_local_trace.py
- omega_cuopt_simple.py
- parse_cuopt_log.py
- retry_specific_failed_periods.py

### 7. 歷史文檔 → `docs/archive/`
移動了 **7 個 Markdown 文檔**：
- CUOPT_MULTI_WINDOW_PLAN.md
- EXECUTION_PLAN.md
- EXECUTION_SUMMARY.md
- PREV_WEIGHTS_CRASH_ANALYSIS.md
- RESUME_STRATEGY_REPORT.md
- VRP_QUICK_START.md
- check_cuopt_vs_gurobi_usage.md

### 8. 新增文檔 → `docs/`
移動了 **3 個文檔**：
- cleanup_plan.md（整理計劃）
- RUSSELL3000_DATASET_SUMMARY.md（數據集摘要）
- analyze_gurobi_numerics.md（數值分析）
- NO_PREV_WEIGHTS_VERSION.md（無前期權重版本）

---

## 根目錄保留項目

### 核心文檔（4 個）
- `CLAUDE.md` - Claude Code 使用指南
- `README.md` - 專案說明
- `GPU_MEMORY_SOLUTION.md` - GPU 記憶體解決方案
- `CUOPT_FAILURE_ANALYSIS.md` - cuOpt 失敗分析

### 主要執行腳本（11 個）
- `run_all_periods_isolated.py` - 進程隔離主協調器
- `solve_single_period.py` - 單期求解器
- `solve_single_period_flexible.py` - 彈性窗口求解器
- `solve_single_period_daily*.py` - 每日求解器系列（3 個）
- `run_omega_cuopt_safe.sh` - cuOpt 安全執行
- `run_omega_cuopt_4threads.sh` - cuOpt 4 線程版本
- `run_1.5y_*.sh` - 1.5 年窗口執行（2 個）
- `run_cuopt_1.5y.py` - 1.5 年 Python 版本

### 每日執行腳本（3 個）
- `run_cuopt_daily_isolated.py` - 每日進程隔離版本
- `run_cuopt_daily_isolated_no_prev_weights.py` - 無前期權重版本
- `run_cuopt_daily_isolated_soft_constraint.py` - 軟約束版本

### VRP 相關（3 個）
- `run_vrp_cuopt.sh` - VRP cuOpt 執行
- `run_vrp_gurobi.sh` - VRP Gurobi 執行
- `compare_vrp_solvers.py` - VRP 求解器比較
- `validate_vrp_data.py` - VRP 數據驗證

### 配置與授權（1 個）
- `gurobi.lic` - Gurobi 授權文件

### 主要目錄（9 個）
- `datasets/` - 數據集
- `results/` - 結果輸出
- `script/` - 執行腳本
- `docs/` - 文檔
- `archives/` - 歷史檔案
- `logs/` - 日誌目錄
- `experiments/` - 實驗
- `docker_workspace/` - Docker 工作區
- `get-data/` - 數據獲取
- `venv/` - Python 虛擬環境

---

## Archives 目錄結構

```
archives/
├── logs/              # 所有歷史日誌（32 個文件）
├── debug_data/        # 調試用 Excel 數據（8 個文件）
├── test_scripts/      # 測試 Python 腳本（10 個文件）
├── old_scripts/       # 舊執行和監控腳本（30+ 個文件）
├── temp_data/         # 臨時數據文件（6 個文件）
└── temp_scripts/      # 臨時 Python 腳本（6 個文件）
```

## Docs 目錄結構

```
docs/
├── archive/                           # 歷史文檔（7 個）
├── CUOPT_SUBPROCESS_STRATEGY.md       # subprocess 策略
├── DIRECTORY_REORGANIZATION_SUMMARY.md
├── RESULTS_REORGANIZATION_REPORT.md
├── SCRIPT_REORGANIZATION_REPORT.md
├── VRP_*.md                           # VRP 相關文檔
├── cleanup_plan.md                    # 整理計劃
├── RUSSELL3000_DATASET_SUMMARY.md     # 數據集摘要
├── analyze_gurobi_numerics.md         # 數值分析
└── NO_PREV_WEIGHTS_VERSION.md         # 無權重版本說明
```

---

## 整理效益

### 1. **可維護性提升**
- 根目錄從 140+ 個文件減少到 ~30 個核心文件
- 清晰的目錄結構：archives/ 存放歷史，docs/ 存放文檔
- 易於找到需要的腳本和文檔

### 2. **可讀性提升**
- 核心執行腳本一目了然
- 文檔分類清晰（當前 vs 歷史）
- 日誌和測試數據集中管理

### 3. **Git 友善**
- 減少根目錄混亂
- 歷史文件集中在 archives/（可考慮 .gitignore）
- 便於版本控制

---

## 建議後續動作

### 1. 更新 .gitignore
建議添加以下規則：
```gitignore
# Logs
*.log
archives/logs/

# Temporary data
archives/temp_data/
archives/debug_data/
*.xlsx
!results/**/*.xlsx

# Test files
archives/test_scripts/
```

### 2. 定期清理策略
- 每月將新產生的日誌移至 `archives/logs/`
- 測試完成後將測試腳本移至 `archives/test_scripts/`
- 調試 Excel 文件保留最近 2 周，其餘移至 `archives/debug_data/`

### 3. 文檔管理
- 當前活躍文檔保留在根目錄或 `docs/`
- 完成的計劃和分析報告移至 `docs/archive/`
- 重要文檔（CLAUDE.md, README.md）永久保留根目錄

---

## 附錄：整理前後對比

| 項目 | 整理前 | 整理後 | 改善 |
|------|--------|--------|------|
| 根目錄文件數 | ~140 | ~30 | -78% |
| 日誌文件散落 | 根目錄 | archives/logs/ | 集中管理 |
| 測試文件散落 | 根目錄 | archives/test_scripts/ | 集中管理 |
| 文檔混亂度 | 高 | 低 | 分類清晰 |
| 查找效率 | 低 | 高 | 顯著提升 |

---

**整理完成時間**：2026-03-19 05:15
**總耗時**：~5 分鐘
**移動文件總數**：~100 個
**創建目錄數**：7 個（archives 子目錄 + docs/archive）
