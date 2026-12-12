# Portfolio Optimization: GPU vs CPU MILP Solvers 比較研究

> **投資組合最佳化：比較 GPU (NVIDIA cuOpt) 與 CPU (Gurobi) MILP 求解器**

**中文** | [English](README.en.md)

[![Status](https://img.shields.io/badge/Status-Completed-success)]()
[![Gurobi](https://img.shields.io/badge/Gurobi-100%25_Success-brightgreen)]()
[![Models](https://img.shields.io/badge/Models-4-blue)]()

---

## 📊 專案概述

本專案實作並比較四種投資組合最佳化模型，在 **CPU (Gurobi)** 與 **GPU (NVIDIA cuOpt)** 上的 MILP 求解性能。

### 實作模型

1. **Omega Ratio** (主要模型)
   - 風險調整後報酬最大化
   - 變數：~3,792 per period (946 整數決策變數)
   - 約束：~3,321 per period

2. **MAD (Mean Absolute Deviation)**
   - 下檔風險最小化
   - 等式約束方法（U_MAX=0.4，無 K_MAX）

3. **Mean-CVaR**
   - 條件風險值最佳化
   - 支援 warm start

4. **CVaR**
   - 風險值最佳化
   - 滑動視窗策略

### 資料規模

- **股票數量**：473 (S&P 500 subset)
- **時間週期**：5,066 (hourly data, 2 years)
- **視窗大小**：1d, 1w, 1m, 3m, 1y
- **總最佳化次數**：23,083+ (跨所有模型)

---

## 🔬 主要發現

### ✅ Gurobi (CPU-based) - 推薦用於生產環境

| 指標 | 表現 |
|------|------|
| **成功率** | 100% (23,083/23,083 optimizations) |
| **求解時間** | 0.021s - 1.869s per period |
| **MIP Gap** | 提供可驗證的最佳性保證 |
| **穩定性** | 極佳，無任何失敗 |
| **適用場景** | 所有問題規模 |

### ⚠️ cuOpt (GPU-based) - 實驗階段

| 指標 | 表現 |
|------|------|
| **成功率** | 97.5% (Omega), 84.2% (1y window) |
| **求解時間** | 大問題快 27-67%，小問題慢 3-8× |
| **MIP Gap** | 不提供 |
| **主要問題** | GPU 記憶體洩漏、Segmentation Fault |
| **適用場景** | ≥140h 視窗的大規模問題 |

### 📈 Omega Ratio 性能比較

| 視窗 | 問題數 | Gurobi 平均 | cuOpt 平均 | cuOpt 勝出？ | cuOpt 成功率 |
|------|--------|-------------|------------|--------------|--------------|
| **1d** (7h) | 5,066 | 0.021s | 0.170s | ❌ (慢 8×) | 100% |
| **1w** (35h) | 4,619 | 0.053s | 0.159s | ❌ (慢 3×) | 100% |
| **1m** (140h) | 4,144 | 0.234s | 0.170s | ✅ (快 27%) | 100% |
| **3m** (420h) | 3,429 | 0.560s | 0.230s | ✅ (快 59%) | 99.2% |
| **1y** (1680h) | 2,654 | 1.869s | 0.619s | ✅ (快 67%) | 84.2% |

**交叉點**：~100-140h 視窗大小

---

## 🚀 快速開始

### 環境需求

**Gurobi**:
- Python 3.10+
- Gurobi 11.0+ (需要 License)
- pandas, numpy, openpyxl

**cuOpt**:
- NVIDIA GPU (CUDA 12.6+ or 13.0+)
- cuOpt 26.02.00
- Compute capability 7.0+

### 執行範例

#### 1. Omega Ratio 模型

```bash
# Gurobi - 推薦
python script/omega/gurobi/omega_gurobi_parameterized.py 1d 7
bash script/utils/batch_run_trading_time.sh  # 執行所有視窗

# cuOpt - 需要 GPU
python script/omega/cuopt/omega_cuopt_parameterized.py 1d 7
bash script/utils/run_omega_longonly_cuopt_all.sh
```

#### 2. MAD 模型

```bash
# Gurobi
bash script/utils/run_mad_gurobi_all.sh

# cuOpt
bash script/utils/run_mad_cuopt_all.sh
```

#### 3. Mean-CVaR 模型

```bash
# Gurobi
bash script/utils/run_mean_cvar_gurobi_all.sh

# cuOpt
bash script/utils/run_mean_cvar_cuopt_all.sh
```

#### 4. CVaR 模型

```bash
# 滑動視窗測試
bash script/utils/cvar_run_all_sliding_windows.sh
```

---

## 📁 專案結構

```
lingo-to-cuopt-parser/
├── script/                      # 所有程式碼
│   ├── omega/                  # Omega Ratio 模型
│   │   ├── cuopt/             # cuOpt 實現
│   │   └── gurobi/            # Gurobi 實現
│   ├── mad/                    # MAD 模型
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── mean-cvar/              # Mean-CVaR 模型
│   │   ├── cuopt/
│   │   └── gurobi/
│   ├── cvar/                   # CVaR 模型（共用模組）
│   ├── vrp/                    # VRP 模型
│   ├── get_data/               # 資料下載腳本
│   └── utils/                  # 工具腳本和 Shell 檔案
├── results/                     # 所有結果和文檔
│   ├── omega/                  # Omega 結果
│   │   ├── cuopt/
│   │   ├── gurobi/
│   │   ├── docs/              # Omega 文檔
│   │   └── mps/               # MPS 測試檔案
│   ├── mad/                    # MAD 結果
│   │   ├── cuopt/
│   │   ├── gurobi/
│   │   └── docs/              # MAD 文檔
│   ├── mean-cvar/              # Mean-CVaR 結果
│   ├── cvar/                   # CVaR 結果
│   │   └── docs/
│   └── docs/                   # 通用文檔
├── docs/                        # 專案級文檔
│   ├── CUOPT_SUBPROCESS_STRATEGY.md
│   ├── GPU_MEMORY_SOLUTION.md
│   └── CUOPT_FAILURE_ANALYSIS.md
├── datasets/                    # 資料集
│   └── sp500_2y_hourly_returns.csv
├── logs/                        # 執行日誌
└── CLAUDE.md                    # Claude Code 指引
```

詳細結構說明：[`CLAUDE.md`](CLAUDE.md)

---

## 📚 關鍵文檔

### Omega Ratio 分析報告

位於 `results/omega/docs/`：

1. **cuOpt_vs_Gurobi_詳細比較報告.md**
   - 完整性能比較
   - MIP gap 分析
   - 成功率、品質指標分析

2. **OMEGA_HEURISTIC_TEST_REPORT.md**
   - Long-only 啟發式測試

### MAD 模型報告

位於 `results/mad/docs/`：

1. **MAD_cuOpt_vs_Gurobi_詳細比較報告.md**
2. **MAD_三方比較報告.md**
3. **MAD_EQUALITY_CONSTRAINT_UPDATE.md** - 等式約束方法更新
4. **MAD_GUROBI_VS_CUOPT_TEST_REPORT.md**

### CVaR 模型報告

位於 `results/cvar/docs/`：

1. **CVaR_cuOpt_vs_Gurobi_詳細比較報告.md**
2. **CVaR_三方比較報告.md**

### 通用文檔

位於 `results/docs/`：

1. **FOLDER_REORGANIZATION_REPORT_20260414.md** - 資料夾整理報告
2. **DATA_CLEANING_REPORT.md** - 資料清理報告
3. **PROJECT_ORGANIZATION_SUMMARY.md** - 專案組織總結

### cuOpt 技術文檔

位於 `docs/`：

1. **CUOPT_SUBPROCESS_STRATEGY.md** - 子程序隔離策略
2. **GPU_MEMORY_SOLUTION.md** - GPU 記憶體洩漏解決方案
3. **CUOPT_FAILURE_ANALYSIS.md** - 失敗原因根本分析
4. **NVIDIA_CUOPT_ISSUE_INFEASIBLE.md** - 不可行解問題

---

## 🔍 技術細節

### Omega Ratio 數學模型

```
Maximize: Ω = E[R - τ]⁺ / E[τ - R]⁺

Subject to:
- Capital constraint: Σ(w⁺ + margin·w⁻) + TC = 1
- Long/Short constraints: 0.01 ≤ w⁺,w⁻ ≤ 1.0
- Minimum return: E[R] ≥ 0.00001
- Integer positions: buy, short ∈ {0,1}
```

### MILP 問題規模

```
問題規模 (473 stocks):
- 整數變數: 946 (buy/short decisions)
- 連續變數: 2,846 (weights, transactions)
- 約束: 2,375
- 搜尋空間: 2^946 ≈ 10^285

Gurobi 優勢: 先進的分支定界、剪枝策略、MIP gap 保證
cuOpt 挑戰: GPU 平行化、記憶體管理、數值穩定性
```

### cuOpt 主要問題

1. **GPU 記憶體洩漏**
   - 症狀：執行 4,000+ 期後崩潰
   - 解決：子程序隔離策略

2. **Segmentation Fault**
   - MAD 模型約 0.28% 機率
   - 需要等式約束方法

3. **無 MIP Gap 輸出**
   - 無法驗證最佳性
   - 依賴 cuOpt 內部標準

---

## 🎯 結論與建議

### 生產環境推薦：Gurobi

**理由**：
1. ✅ 100% 成功率，穩定可靠
2. ✅ 提供 MIP gap，可驗證最佳性
3. ✅ 成熟的商業軟體，技術支援完善
4. ✅ 適用所有問題規模

**成本考量**：
- 需要商業授權
- 總執行時間：~6 小時（所有視窗）

### cuOpt 實驗性使用

**適用場景**：
- ≥140h 視窗的大規模問題
- 可接受 2-16% 失敗率
- 有 GPU 資源可用

**限制**：
- 需要子程序隔離
- 無 MIP gap 保證
- 仍在發展階段

---

## 💡 核心洞察

### GPU 不一定適合 MILP？

```
MILP Branch-and-Bound 特性:          GPU 擅長:
• 高度序列的樹搜尋                   • 大規模平行計算
• 複雜的剪枝邏輯                     • 簡單重複操作
• 頻繁的記憶體讀寫                   • 大吞吐量運算

結論: 適度的加速 + 穩定性問題 = 生產環境仍推薦 CPU
```

**關鍵發現**：
- ✅ GPU 加速：對於 LP、QP、大規模線性運算
- ❌ GPU 挑戰：MILP、組合最佳化、分支定界演算法

---

## 📝 引用

```
Portfolio Optimization: GPU vs CPU MILP Solver Performance Comparison
Project Repository: lingo-to-cuopt-parser
Date: 2026-04-14
Key Finding: MILP 投資組合最佳化在當前 GPU 技術下，
             生產環境仍建議使用 CPU-based Gurobi
```

---

## 🔗 相關資源

- [Gurobi Optimizer](https://www.gurobi.com/)
- [NVIDIA cuOpt](https://www.nvidia.com/en-us/ai-data-science/products/cuopt/)
- [專案文檔](docs/)
- [執行腳本](script/utils/)

---

## 👥 貢獻者

- 專案執行：Claude Code + User
- 最後更新：2026-04-14
- 狀態：已完成 ✅

---

## 📄 License

本專案使用不同授權：
- **Gurobi**: 需要商業授權（不包含）
- **NVIDIA cuOpt**: 遵循 NVIDIA 授權條款
- **專案程式碼**: MIT License（專案結構與腳本）

---

**研究結論**: 對於 Omega Ratio 投資組合 MILP 最佳化，**強烈推薦使用 CPU-based Gurobi**，cuOpt 尚不適合生產環境使用。
