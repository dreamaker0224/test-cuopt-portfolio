# 專案檔案結構說明

## 📁 專案組織

```
lingo-to-cuopt-parser/
├── docs/                           # 📄 文檔和分析報告
│   ├── analysis/                   # 詳細分析報告
│   │   ├── cuopt_1d_execution_analysis.md
│   │   ├── cuopt_failure_root_cause_analysis.md
│   │   ├── CUOPT_VS_GUROBI_ANALYSIS.md
│   │   └── CUOPT_DOCKER_FINAL_REPORT.md
│   ├── PROJECT_STRUCTURE.md        # 本檔案
│   └── 專案總結.md                  # 專案整體總結
│
├── logs/                           # 📋 執行日誌
│   ├── 1d_docker_execution.log     # Docker 執行日誌
│   ├── docker_run_attempt2.log     # Docker 嘗試 2
│   ├── docker_run_cuda13.log       # Docker CUDA 13.0
│   └── error_log.txt               # 錯誤日誌
│
├── results/                        # 📊 優化結果
│   ├── gurobi/                     # Gurobi 結果
│   │   └── trading_time/           # 各時間窗口結果
│   │       ├── omega_gurobi_1d.xlsx
│   │       ├── omega_gurobi_1w.xlsx
│   │       ├── omega_gurobi_1m.xlsx
│   │       ├── omega_gurobi_3m.xlsx
│   │       └── omega_gurobi_1y.xlsx
│   └── cuopt/                      # cuOpt 結果 (測試)
│       └── testing/
│
├── script/                         # 💻 優化腳本
│   ├── gurobi/                     # Gurobi 實現
│   │   ├── omega_gurobi_parameterized.py
│   │   ├── batch_run_parallel.sh
│   │   ├── batch_run_sequential.sh
│   │   └── batch_run_trading_time.sh
│   └── cuopt/                      # cuOpt 實現
│       ├── omega_cuopt_parameterized.py
│       └── diagnose_cuopt_failure.py
│
├── datasets/                       # 📈 數據集
│   ├── sp500_2y_hourly_returns.csv
│   └── sp500-composition.csv
│
├── docker_workspace/               # 🐳 Docker 執行環境
│   ├── datasets/                   # 數據集複本
│   ├── omega_cuopt_parameterized.py
│   └── results/
│
├── archives/                       # 🗄️ 歸檔檔案
│   ├── monitor_1y.sh               # 舊的監控腳本
│   ├── monitor_cuopt_1d.sh
│   └── monitor_cuopt_1d_single.sh
│
├── experiments/                    # 🧪 實驗設計
│   └── experiments-design/
│
├── get-data/                       # 📥 數據獲取腳本
├── venv/                           # 🐍 Python 虛擬環境
│
├── run_cuopt_docker.sh             # 🐳 Docker 執行腳本
├── gurobi.lic                      # 🔑 Gurobi License
└── README.md                       # 📖 專案說明

```

---

## 📚 重要文檔說明

### 分析報告 (docs/analysis/)

1. **CUOPT_DOCKER_FINAL_REPORT.md** ⭐ 最終報告
   - Docker 環境測試結果
   - 與 Gurobi 完整對比
   - 最終結論和建議

2. **cuopt_failure_root_cause_analysis.md** 🔍 根本原因分析
   - cuOpt 失敗的三層原因
   - 技術細節診斷
   - MILP vs GPU 深度分析

3. **CUOPT_VS_GUROBI_ANALYSIS.md** 📊 性能對比
   - 速度、穩定性、可靠性全面比較
   - 5 個時間窗口的結果

4. **cuopt_1d_execution_analysis.md** 📈 執行分析
   - Native 執行記錄
   - 多次嘗試摘要

### 專案總結 (docs/)

- **專案總結.md** - 專案整體概述和成果

---

## 🎯 主要成果

### ✅ Gurobi 實現（成功）
- **23,083 次優化** 全部成功 (100%)
- **5 個時間窗口** 完整結果
- **總執行時間** 約 6 小時

### ❌ cuOpt 測試（失敗）
- **多環境測試** (Native, Docker CUDA 12.9/13.0)
- **最高完成率** 3.1% (157/5,066)
- **結論** 不適合 MILP Portfolio Optimization

---

## 🚀 快速開始

### 查看 Gurobi 結果
```bash
# Excel 結果檔案
ls -lh results/gurobi/trading_time/

# 閱讀分析報告
cat docs/analysis/CUOPT_DOCKER_FINAL_REPORT.md
```

### 重新執行 Gurobi 優化
```bash
cd script/gurobi
bash batch_run_trading_time.sh
```

### Docker 環境測試 (cuOpt)
```bash
./run_cuopt_docker.sh
```

---

## 📊 數據流

```
數據獲取 (get-data/)
    ↓
原始數據 (datasets/sp500_2y_hourly_returns.csv)
    ↓
優化腳本 (script/gurobi/ 或 script/cuopt/)
    ↓
結果輸出 (results/gurobi/ 或 results/cuopt/)
    ↓
分析報告 (docs/analysis/)
```

---

## 🛠️ 技術棧

- **優化器**: Gurobi 11.0.3 (CPU) ✅ | NVIDIA cuOpt 26.2.0 (GPU) ❌
- **語言**: Python 3.10/3.13
- **數據**: Pandas, NumPy
- **輸出**: OpenPyXL (Excel)
- **容器**: Docker (nvidia/cuopt:latest-cuda13.0-py3.13)

---

## 📝 更新歷史

- **2026-03-09**: 完成檔案整理，創建結構化文檔系統
- **2026-03-09**: 完成 cuOpt Docker 測試，確認不可行
- **2026-03-06**: 完成 Gurobi 全部 5 視窗優化
- **2026-03-05**: 專案啟動

---

**維護者**: Claude Code + User
**最後更新**: 2026-03-09
