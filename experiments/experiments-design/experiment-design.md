# Omega Portfolio Optimization - Experiment Design

## 實驗目標

比較不同訓練窗口大小對 Omega 比率投資組合優化的影響，使用統一的硬體資源配置確保公平比較。

---

## 1. 硬體資源配置

### 系統規格
- **CPU**: AMD Ryzen 9 9900X (20 核心)
- **記憶體**: 27 GB (可用 ~20 GB)
- **GPU**: 2 × NVIDIA GeForce RTX 5060 Ti (16 GB each)
- **作業系統**: Linux (Ubuntu)
- **CUDA**: 13.0

### 資源分配策略

**串行架構**:

```
5 個不同窗口依序執行 (串行)
    ↓
每個窗口使用全部 20 CPU 線程
    ↓
每個窗口內串行執行所有 periods (因為有依賴關係)
    ↓
每個 period 內 Gurobi 使用 20 線程並行求解 (線程級別)
```

**為什麼 periods 不能並行？**
- Period N 需要 Period N-1 的結果作為初始狀態 (prev_weights)
- 必須串行執行: Period 1 → Period 2 → ... → Period N

**為什麼窗口要串行執行？**
- 讓每個窗口都能獲得最大的計算資源（20 threads）
- 確保所有窗口使用相同的資源配置，公平比較
- 雖然總時間是各窗口時間總和，但因為加速比提升，實際總時間反而更短

| 資源類型 | 總量 | 每窗口分配 | 計算方式 |
|---------|------|-----------|----------|
| **Python 進程** | 1 | 1 | 每次只運行一個窗口 |
| **Gurobi 線程** | 20 | 20 | 每個窗口使用全部線程 |
| **記憶體** | ~20 GB | ~20 GB | 單窗口可用全部記憶體 |
| **總 CPU 使用** | 20 threads | 20 | 100% CPU 利用率 |

**重要**: 所有窗口使用相同的資源配置（20 threads），確保公平比較。

---

## 2. 實驗配置

### 2.1 數據集
- **文件**: `datasets/sp500_2y_hourly_returns.csv`
- **維度**: 5073 periods × 473 stocks
- **時間跨度**: 724.7 交易日 ≈ 3.02 年
- **頻率**: 小時級別

### 2.2 滑動窗口配置

基於實際交易時間：
- 每日交易時間: 7 小時
- 每週交易天數: 5 天
- 每月交易天數: 20 天 (平均)
- 每年交易天數: 240 天

| 窗口名稱 | 交易天數 | Period (小時) | 優化期數 | 預測範圍 |
|---------|---------|--------------|---------|---------|
| **1d** | 1 天 | 7 | 5,066 | 第 8 → 5073 期 |
| **1w** | 5 天 | 35 | 5,038 | 第 36 → 5073 期 |
| **1m** | 20 天 | 140 | 4,933 | 第 141 → 5073 期 |
| **3m** | 60 天 | 420 | 4,653 | 第 421 → 5073 期 |
| **1y** | 240 天 | 1,680 | 3,393 | 第 1681 → 5073 期 |

**邏輯**: 使用前 N 期數據預測下一期
- 例如: 1d 窗口使用第 1-7 期預測第 8 期

### 2.3 模型參數

所有窗口使用相同的模型參數：

| 參數 | 值 | 說明 |
|------|-----|------|
| DELTA | 0.5 | Omega 比率參數 |
| TAU | 0.001 | 閾值回報 |
| TS1-TS4 | 0.0025 | 交易成本（買入/賣出/做空/回購）|
| LOW | 0.01 | 最小倉位 |
| UP | 1.0 | 最大倉位 |
| MARGIN | 1.0 | 空頭保證金要求 |
| REQUIRED_RETURN | 0.00001 | 最低要求回報 |
| STEP | 1 | 滾動步長 |

---

## 3. Gurobi 求解器配置

### 統一配置（所有窗口）

```python
model.setParam('Threads', 20)       # 每個任務使用全部 20 線程
model.setParam('TimeLimit', 300)    # 5 分鐘時間限制
model.setParam('OutputFlag', 0)     # 抑制輸出
model.setParam('MIPGap', 0.01)      # 1% MIP gap tolerance (optional)
```

### 許可證
- **類型**: WLS Academic License
- **限制**: 無變數限制
- **到期**: 2027-11-29

---

## 4. 預估執行時間

基於系統資源和歷史數據估算（串行執行，每個窗口 20 threads）：

| 窗口 | Period | 優化期數 | 線程數 | 單線程時間 | 多線程加速 | 預估時間 |
|------|--------|---------|--------|-----------|----------|---------|
| 1d | 7 | 5,066 | 20 | 6 min | 6.25x | **~0.96 min** |
| 1w | 35 | 5,038 | 20 | 11 min | 6.25x | **~1.76 min** |
| 1m | 140 | 4,933 | 20 | 60 min | 6.25x | **~9.6 min** |
| 3m | 420 | 4,653 | 20 | 180 min | 6.25x | **~28.8 min** |
| 1y | 1,680 | 3,393 | 20 | 600 min | 6.25x | **~96 min** |

**預估總執行時間**: ~137 分鐘 (**2.3 小時**)
- 串行執行：時間 = sum(各窗口時間)
- 所有窗口依序執行，每個獲得最大資源

**多線程加速比假設**: 6.25x (20 threads vs 單線程)
- 基於保守估計，考慮通信開銷和求解器特性
- 實際加速比取決於問題特性和求解器行為

---

## 5. 輸出規格

### 5.1 文件結構

```
results/gurobi/trading_time/
├── omega_gurobi_1d.xlsx          # 1d 窗口結果
├── omega_gurobi_1w.xlsx          # 1w 窗口結果
├── omega_gurobi_1m.xlsx          # 1m 窗口結果
├── omega_gurobi_3m.xlsx          # 3m 窗口結果
├── omega_gurobi_1y.xlsx          # 1y 窗口結果
├── comparison_summary.xlsx       # 跨窗口比較
├── parallel_execution.log        # 主執行日誌
└── {window}_execution.log        # 各窗口詳細日誌
```

### 5.2 Excel 文件結構

每個結果文件包含 4 個 sheets:

#### Sheet 1: Summary
每期優化摘要（N 行 × 13 列）

| 欄位 | 類型 | 說明 |
|------|------|------|
| period | int | 優化期數 (1-indexed) |
| predict_period | int | 預測的期數 |
| train_start | datetime | 訓練窗口起始時間 |
| train_end | datetime | 訓練窗口結束時間 |
| status | str | 優化狀態 (optimal/failed) |
| objective | float | 目標函數值 |
| psi | float | Omega 輔助變數 |
| market_value | float | 市值 (多頭 + 空頭) |
| long_sum | float | 多頭總權重 |
| short_sum | float | 空頭總權重 |
| num_long | int | 多頭倉位數 |
| num_short | int | 空頭倉位數 |
| portfolio_return | float | 投資組合預期回報 |

#### Sheet 2: Weights
投資組合權重矩陣（N 行 × 477 列）
- period, predict_period, train_start, train_end
- 473 stocks 的淨權重 (w_plus - w_minus)

#### Sheet 3: Performance
性能指標（N 行 × 7 列）

| 欄位 | 類型 | 說明 |
|------|------|------|
| period | int | 期數 |
| model_build_time | float | 建模時間 (秒) |
| solve_time | float | 求解時間 (秒) |
| total_period_time | float | 總時間 (秒) |
| gap | float | MIP gap |
| num_vars | int | 變數數量 |
| num_constrs | int | 約束數量 |

#### Sheet 4: Params
參數記錄

所有實驗參數的完整記錄，確保可重現性。

---

## 6. 評估指標

### 6.1 優化質量指標

1. **成功率**: Optimal solutions / Total periods
2. **平均目標值**: Mean(objective)
3. **平均投資組合回報**: Mean(portfolio_return)
4. **倉位特徵**:
   - 平均多頭倉位數
   - 平均空頭倉位數
   - 倉位集中度 (平均倉位數 / 473)

### 6.2 性能指標

1. **求解時間統計**:
   - 平均求解時間
   - 最小/最大求解時間
   - 求解時間標準差
2. **資源使用**:
   - 平均建模時間
   - 求解時間占比
3. **可擴展性**:
   - 求解時間 vs Period size
   - 變數/約束數量 vs Period size

### 6.3 財務指標（後續分析）

1. **回報特徵**:
   - 累積回報
   - 年化回報率
   - Sharpe ratio
2. **風險指標**:
   - 波動率
   - 最大回撤
   - VaR (Value at Risk)
3. **交易成本**:
   - 平均換手率
   - 累積交易成本

---

## 7. 實驗執行流程

### 7.1 準備階段
1. ✅ 確認數據集完整性
2. ✅ 驗證 Gurobi 許可證
3. ✅ 清理舊結果文件
4. ✅ 創建輸出目錄

### 7.2 執行階段
```bash
# 執行串行優化
./script/gurobi/batch_run_sequential.sh

# 監控進度（另一個終端）
tail -f results/gurobi/trading_time/logs/*_execution.log
```

### 7.3 驗證階段
1. 檢查所有窗口是否完成
2. 驗證結果文件完整性
3. 檢查成功率 (應為 100%)
4. 比較結果一致性

### 7.4 分析階段
1. 生成對比報告
2. 創建可視化圖表
3. 統計分析
4. 撰寫實驗報告

---

## 8. 預期結果

### 8.1 假設

**H1**: 較長的訓練窗口會產生更分散的投資組合
- 1d → 1y: 預期倉位數從 2-3 支增至 20-30 支

**H2**: 求解時間隨 Period size 超線性增長
- 變數數量: 3792 + Period
- 約束數量: 3321 + Period

**H3**: 較短窗口產生更激進的策略（正目標值）
- 短窗口: 正目標值，追求高回報
- 長窗口: 負目標值，Omega 約束主導

### 8.2 成功標準

1. ✅ **完整性**: 所有 5 個窗口成功完成
2. ✅ **質量**: 100% optimal solutions
3. ✅ **時間**: 總時間 < 6 小時
4. ✅ **一致性**: 結果符合預期趨勢

---

## 9. 風險與應對

### 9.1 潛在風險

| 風險 | 影響 | 概率 | 緩解措施 |
|------|------|------|---------|
| 記憶體不足 | 執行失敗 | 低 | 每窗口限制 4GB |
| 求解超時 | 非最優解 | 中 | 設置 300s 限制 |
| Excel 寫入錯誤 | 數據丟失 | 低 | 增加錯誤處理 |
| 許可證到期 | 無法執行 | 極低 | 檢查到期日期 |

### 9.2 應急計畫

**如果單個窗口失敗**:
1. 檢查日誌文件
2. 單獨重新運行失敗的窗口
3. 調整參數 (增加時間限制/減少線程)

**如果系統資源不足**:
1. 減少並行窗口數 (5 → 3)
2. 增加每窗口線程 (4 → 6)
3. 順序執行部分窗口

---

## 10. 版本控制

### 10.1 實驗版本
- **Version**: 1.1
- **Date**: 2026-03-06
- **Status**: Ready to Execute
- **Strategy**: Sequential execution with 20 threads per window

### 10.2 變更歷史
- 2026-03-06 v1.1: 更改為串行執行策略
  - 每個窗口使用全部 20 threads（而非 4 threads）
  - 串行執行（而非並行執行）
  - 預估總時間：2.3 小時（而非 4 小時）
  - 理由：總時間更短，且所有窗口獲得相同最大資源
- 2026-03-06 v1.0: 初始實驗設計
  - 並行資源配置: 4 threads per window
  - 5 個交易時間窗口: 1d, 1w, 1m, 3m, 1y
  - 預估執行時間: 4 小時

### 10.3 檔案位置
- **實驗設計**: `experiments/experiments-design/experiment-design.md`
- **執行腳本**: `script/gurobi/batch_run_sequential.sh`
- **結果目錄**: `results/gurobi/trading_time/`

---

## 11. 參考資料

### 11.1 相關文件
- Gurobi 用戶手冊: https://www.gurobi.com/documentation/
- LINGO 原始模型: `script/lingo/Omega_tau_S&P500_A.lg4`
- 數據集來源: S&P 500 hourly returns (2023-2025)

### 11.2 引用
```bibtex
@software{gurobi,
  author = {Gurobi Optimization, LLC},
  title = {Gurobi Optimizer Reference Manual},
  year = {2023},
  url = {https://www.gurobi.com}
}
```

---

**實驗負責人**: Claude Opus 4.6
**創建日期**: 2026-03-06
**狀態**: ✅ Ready for Execution
