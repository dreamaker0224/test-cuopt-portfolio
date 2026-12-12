# 資料夾整理計劃

## 當前狀況
根目錄有 154 個文件/目錄，非常混亂。

## 整理策略

### 1. 日誌文件 → archives/logs/
- batch*.log
- cuopt_*.log
- debug_cuopt_*.log
- *_execution.log
- retry_*.log
- full_*.log
- *_test.log
- supplement_*.log
- russell3000_*.log
- us_stocks_*.log

### 2. 測試/調試 Excel → archives/debug_data/
- debug_cuopt_*.xlsx
- cuopt_test_*.xlsx
- cuopt_output.xlsx
- cuopt_process_isolated.xlsx

### 3. 測試腳本 → archives/test_scripts/
- test_*.py
- test_process_isolation*.py

### 4. 臨時/舊執行腳本 → archives/old_scripts/
- monitor_*.sh
- show_*.sh
- explain_*.sh
- run_cuopt_docker.sh
- run_*_docker.sh
- run_pulp_*.sh
- run_gurobi_vs_cuopt_*.sh
- *.sh.bak（備份文件）

### 5. 臨時數據文件 → archives/temp_data/
- cuopt_analysis_data.json
- cuopt_vs_gurobi_comparison.json
- process_isolation_test_results.csv
- cuopt_pid.txt
- error_log.txt
- failed_periods.txt

### 6. Markdown 文檔 → docs/archive/
- CUOPT_MULTI_WINDOW_PLAN.md
- EXECUTION_PLAN.md
- EXECUTION_SUMMARY.md
- PREV_WEIGHTS_CRASH_ANALYSIS.md
- RESUME_STRATEGY_REPORT.md
- VRP_QUICK_START.md
- check_cuopt_vs_gurobi_usage.md

### 7. 臨時 Python 腳本 → archives/temp_scripts/
- clean_and_run_cuopt.py
- merge_test_batch.py
- omega_cuopt_local_trace.py
- omega_cuopt_simple.py
- parse_cuopt_log.py
- retry_specific_failed_periods.py

### 8. 保留在根目錄
- CLAUDE.md
- README.md
- GPU_MEMORY_SOLUTION.md
- CUOPT_FAILURE_ANALYSIS.md
- run_all_periods_isolated.py
- solve_single_period.py
- solve_single_period_flexible.py
- run_omega_cuopt_safe.sh
- run_omega_cuopt_4threads.sh
- run_1.5y_*.sh
- compare_vrp_solvers.py
- validate_vrp_data.py
- 主要目錄（datasets/, results/, script/, docs/, etc.）

### 9. 可刪除的文件
- *.bak（備份文件）
- 空日誌文件（0 bytes）

