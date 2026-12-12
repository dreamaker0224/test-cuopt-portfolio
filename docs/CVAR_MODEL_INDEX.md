# CVaR 模型文件索引

**來源**: `/home/justin/lab/cuopt-portfolio-test`
**複製日期**: 2026-03-23
**模型類型**: Conditional Value at Risk (CVaR) Portfolio Optimization

## 📁 文件結構

```
├── script/cvar/                    # CVaR 模型腳本
│   ├── cvar_optimizer.py           # CVaR 優化器（cuOpt 和 Gurobi）
│   ├── cvar_utils.py               # CVaR 工具函數
│   ├── cvar_data.py                # 數據處理
│   ├── cvar_parameters.py          # 參數配置
│   └── analyze_cvar_results.py     # 結果分析腳本
│
├── results/cvar/                   # CVaR 測試結果
│   ├── CVaR_cuOpt_vs_Gurobi_詳細比較報告.md    # 詳細比較報告
│   ├── cvar_comparison_report.md               # 簡要比較報告
│   ├── cvar_efficient_frontier.png             # 效率前緣圖
│   ├── cvar_solve_time.png                     # 求解時間對比
│   ├── cvar_market_value.png                   # 市值對比
│   └── cvar_success_rate.png                   # 成功率對比
│
├── logs/                           # 執行日誌
│   ├── cvar_cuopt_clean.log        # cuOpt 執行日誌（3.1 MB）
│   └── cvar_gurobi_clean.log       # Gurobi 執行日誌（540 KB）
│
├── docs/cvar/                      # 文檔
│   └── cvar_model.md               # CVaR 模型說明
│
└── notebooks/                      # Jupyter Notebooks
    └── cvar_basic.ipynb            # CVaR 基礎範例

```

## 📊 CVaR 模型說明

### 什麼是 CVaR？

**Conditional Value at Risk (CVaR)** 又稱 **Expected Shortfall**，是一種風險度量指標，用於衡量在最壞情況下的平均損失。

- **VaR (Value at Risk)**: 在給定信心水準下的最大可能損失
- **CVaR**: 超過 VaR 閾值的條件期望損失（更保守的風險度量）

### 優化目標

最小化投資組合的 CVaR，同時滿足：
- 預算約束（總投資 = 1）
- 最低回報要求
- 持倉限制（最小/最大持倉比例）
- 選股數量限制（可選）

### 數學模型

**決策變數**:
- `w[i]`: 股票 i 的權重（連續變數）
- `z[i]`: 是否選擇股票 i（二元變數）
- `VaR`: Value at Risk（連續變數）
- `u[s]`: 情境 s 的損失超出量（連續變數）

**目標函數**:
```
minimize: VaR + (1/α) * Σ u[s] / S
```

其中 α 是信心水準（如 0.95），S 是情境數量

**約束條件**:
1. 預算: Σ w[i] = 1
2. 最低回報: Σ r[i] * w[i] >= r_min
3. 持倉限制: L_MIN * z[i] <= w[i] <= U_MAX * z[i]
4. 選股限制: Σ z[i] <= K_MAX（如果有）
5. CVaR 定義: u[s] >= -Σ r[s,i] * w[i] - VaR

## 🔬 測試結果摘要

### 比較：cuOpt vs Gurobi

根據 `CVaR_cuOpt_vs_Gurobi_詳細比較報告.md`：

| 指標 | cuOpt | Gurobi | 備註 |
|------|-------|--------|------|
| 成功率 | 待查 | 待查 | 需查看報告 |
| 平均求解時間 | 待查 | 待查 | 需查看報告 |
| 解的質量 | 待查 | 待查 | 需查看報告 |

詳細結果請參考 `results/cvar/` 目錄下的報告和圖表。

## 🚀 如何使用

### 1. 基本用法

查看並運行 Jupyter notebook：
```bash
jupyter notebook notebooks/cvar_basic.ipynb
```

### 2. 使用 Python API

```python
from script.cvar.cvar_optimizer import CVaROptimizer
from script.cvar.cvar_parameters import CVaRParameters

# 設定參數
params = CVaRParameters(
    alpha=0.95,           # CVaR 信心水準
    required_return=0.001,
    l_min=0.01,          # 最小持倉 1%
    u_max=0.4,           # 最大持倉 40%
    k_max=None           # 無選股限制
)

# 創建優化器
optimizer = CVaROptimizer(solver='gurobi')  # or 'cuopt'

# 求解
result = optimizer.optimize(returns_data, params)
```

### 3. 分析結果

```bash
cd script/cvar
python analyze_cvar_results.py --input ../../logs/cvar_cuopt_clean.log
```

## 📖 相關文檔

1. **CVaR 模型理論**: `docs/cvar/cvar_model.md`
2. **比較報告**: `results/cvar/CVaR_cuOpt_vs_Gurobi_詳細比較報告.md`
3. **執行日誌**: `logs/cvar_*_clean.log`

## 🔗 與其他模型的關係

本專案包含多種投資組合優化模型：

| 模型 | 風險度量 | 目錄 |
|------|---------|------|
| **MAD** | Mean Absolute Deviation | `script/mad/`, `script/cuopt/MAD/`, `script/gurobi/MAD/` |
| **CVaR** | Conditional Value at Risk | `script/cvar/` |
| **Omega** | Omega Ratio | `script/cuopt/`, `script/gurobi/` |

CVaR 與 MAD 的比較：
- **MAD**: 平均絕對偏差，對稱風險度量
- **CVaR**: 尾部風險，非對稱風險度量（更關注下行風險）
- **CVaR 更保守**: 特別關注極端損失情境

## 📝 備註

- CVaR 模型需要情境數據（歷史回報或模擬情境）
- 信心水準 α 通常設為 0.95 或 0.99
- CVaR 是 LP/MILP 問題，可用 cuOpt 或 Gurobi 求解
- 相比 MAD，CVaR 模型通常有更多變數和約束

## 🔄 更新記錄

- **2026-03-23**: 從 `/home/justin/lab/cuopt-portfolio-test` 複製 CVaR 模型所有文件
