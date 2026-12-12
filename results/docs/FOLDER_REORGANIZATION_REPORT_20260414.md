# 資料夾整理報告
生成時間：2026-04-14 05:35

## 整理概要

已完成專案資料夾的全面整理，將所有檔案按類型和模型分類放置到適當位置。

## 主要變更

### 1. Shell 腳本整理 → script/utils/
移動了 12 個 shell 腳本從根目錄到 `script/utils/`：
- run_mad_cuopt_all.sh
- run_mad_gurobi_all.sh
- run_mad_sliding_windows_batch.sh
- run_mean_cvar_cuopt_all.sh
- run_mean_cvar_gurobi_all.sh
- run_mean_cvar_full_test.sh
- run_omega_longonly_cuopt_all.sh
- run_omega_longonly_gurobi_all.sh
- run_cvar_russell3000_test.sh
- run_cvar_russell3000_1200d_test.sh
- test_cvar_multiple_windows.sh
- update_cvar_report_with_large_windows.sh
- prepare_submission.sh

### 2. CVaR Shell 腳本整理 → script/utils/
移動了 4 個 CVaR shell 腳本並加上前綴：
- script/cvar/run_all_sliding_windows.sh → script/utils/cvar_run_all_sliding_windows.sh
- script/cvar/run_large_windows.sh → script/utils/cvar_run_large_windows.sh
- script/cvar/run_remaining_windows.sh → script/utils/cvar_run_remaining_windows.sh
- script/cvar/run_warmstart_tests.sh → script/utils/cvar_run_warmstart_tests.sh

### 3. Python 工具檔案整理

#### script/utils/（工具類）
- pdlp_warm_start_example.py
- temp_test_gurobi_4800.py
- reorder_mps_z_first.py
- export_mps_z_first.py
- clean_data_method1_remove_outliers.py
- incubent_example.py

#### script/omega/cuopt/（Omega 測試）
- test_longonly_heuristic_v2.py

#### script/mad/gurobi/（MAD 測試）
- test_mad_gurobi_60d_1min.py

#### script/cvar/（CVaR 驗證）
- verify_cvar_solutions.py

### 4. 文檔整理 → results/*/docs/

#### results/mad/docs/
- CUOPT_MAD_SEGFAULT_ROOT_CAUSE_ANALYSIS.md
- MAD_EQUALITY_CONSTRAINT_UPDATE.md
- MAD_GUROBI_VS_CUOPT_TEST_REPORT.md
- MAD_SLIDING_WINDOWS_TEST_PLAN.md

#### results/omega/docs/
- OMEGA_HEURISTIC_TEST_REPORT.md

#### results/docs/（通用文檔）
- DATA_CLEANING_REPORT.md
- PROJECT_ORGANIZATION_SUMMARY.md

#### docs/（專案文檔）
- NVIDIA_CUOPT_ISSUE_INFEASIBLE.md
- HOW_TO_SUBMIT.md
- ISSUE_BRIEF.md
- SUBMISSION_SUMMARY.md
- AGENTS.md

### 5. 測試輸出檔案 → results/mad/cuopt/
- mad_cuopt_60s_test_output.txt
- mad_cuopt_cleaned_test_output.txt
- mad_cuopt_inequality_skill_output.txt
- mad_cuopt_inequality_test_output.txt

### 6. MPS 測試檔案 → results/omega/mps/
- test_omega_60d_Z_FIRST.mps
- test_omega_z_first_60d.mps

### 7. Script 內部結構修正
- script/cuopt/omega_cuopt_parameterized.py → script/omega/cuopt/
- script/omega/gurobi/mad_gurobi_daily.py → script/mad/gurobi/
- 刪除重複的 script/cuopt/ 目錄（保留 script/vrp/cuopt/）

### 8. 日誌檔案 → logs/
- error_log.txt

## 最終目錄結構

```
lingo-to-cuopt-parser/
├── CLAUDE.md                    # 專案指示檔（保留）
├── README.md                    # 專案說明檔（保留）
├── script/                      # 所有程式碼
│   ├── omega/                   # Omega 模型
│   │   ├── cuopt/              # cuOpt 實現
│   │   └── gurobi/             # Gurobi 實現
│   ├── mad/                     # MAD 模型
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── mean-cvar/               # Mean-CVaR 模型
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── cvar/                    # CVaR 模型（共用模組）
│   ├── vrp/                     # VRP 模型
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── get_data/                # 資料下載腳本
│   ├── utils/                   # 工具腳本和 shell 檔案
│   └── lingo/                   # LINGO 檔案
├── results/                     # 所有結果和文檔
│   ├── omega/
│   │   ├── docs/               # Omega 文檔
│   │   └── mps/                # MPS 測試檔案
│   ├── mad/
│   │   ├── cuopt/              # 包含測試輸出
│   │   ├── gurobi/
│   │   └── docs/               # MAD 文檔
│   ├── mean-cvar/
│   ├── cvar/
│   │   ├── cuopt/
│   │   ├── gurobi/
│   │   └── docs/
│   └── docs/                   # 通用文檔
├── docs/                        # 專案級文檔
├── datasets/                    # 資料集
├── logs/                        # 日誌檔案
└── ...（其他目錄保持不變）
```

## 整理原則

1. **程式碼**：所有 Python 和 Shell 腳本放在 `script/` 下
2. **模型分類**：按 omega、mad、mean-cvar、cvar 等分類
3. **Solver 分類**：每個模型下再按 cuopt、gurobi 分類
4. **Shell 腳本**：統一放在 `script/utils/`
5. **文檔**：按模型分類放在 `results/*/docs/`
6. **測試輸出**：放在對應的 `results/*/` 目錄

## 清理效果

根目錄從原本的 **40+ 個檔案** 精簡到只剩：
- CLAUDE.md（專案指示）
- README.md（專案說明）
- 目錄資料夾

所有檔案都已分類存放，結構清晰易於維護。
