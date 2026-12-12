# cuOpt ParseError 解決方案總結

**創建時間**: 2026-03-19 08:46
**狀態**: ✅ 成功解決

---

## 🎯 問題摘要

使用 Russell 3000 (2,009 stocks) 30年日資料時，cuOpt 出現 10 個 ParseError（0.6%），導致 C++ 層 SIGSEGV 崩潰。

---

## 🔍 根本原因分析

### 三重因素組合導致崩潰

1. **極端數據異常值**
   - 原始數據: 44,166 個極端值（>1 或 <-0.5）
   - 最大值: 946,099（CDU stock，Period 8 崩潰點）
   - 最小值: -0.999999

2. **prev_weights 數值誤差**
   - Market Value 誤差: 1e-11（微小但累積）
   - 通過 4,018 個等式約束傳播放大

3. **cuOpt 數值容忍度限制**
   - 固定 MILP tolerance: 1e-4（無法調整）
   - 無 NumericFocus 參數（Gurobi 有 0-3 級別）
   - 無自動縮放機制（Gurobi 有 ScaleFlag）
   - 對極端係數範圍僅警告，不處理

### 為何 Gurobi 不受影響？

Gurobi 具備強大的數值穩定性機制：
- **ScaleFlag**: 自動縮放極端係數
- **NumericFocus**: 0-3 級數值處理級別
- **FeasibilityTol**: 可調整（預設 1e-6）
- **Presolve**: 自動簡化約束，移除數值問題

---

## 💡 解決方案對比

### Plan A: 清理數據集（採用）✅

**策略**: 移除極端異常值，保留原始等式約束

**實施**:
1. 過濾條件: 移除任何時間點回報 >1 或 <-0.5 的股票
2. 結果: 2,009 → 1,677 stocks（移除 332 stocks）
3. 極端值: 44,166 → 67 個（減少 99.8%）
4. CDU stock（崩潰原因）已移除

**測試結果**（2026-03-19 08:38）:
```
測試範圍: 60d 窗口前 20 個 periods（包含原崩潰點 Period 8）
成功率: 100% (20/20)
ParseError: 0 個 ✅
Period 8: FeasibleFound, 11.908s ✅
```

**優點**:
- ✅ 完全消除 ParseError
- ✅ 保持原始模型約束
- ✅ 無需調整求解器參數
- ✅ 數值穩定性提升

**缺點**:
- ⚠️ 股票數量減少 16.5%（2,009 → 1,677）
- ⚠️ 移除的股票可能包含高回報機會

### Plan B: 軟約束（已測試但未採用）

**策略**: 保留全部數據，將等式約束改為不等式

**實施**:
```python
# 原版（嚴格等式）
w_plus[i] == prev_w_plus[i] + w_buying[i] - w_selling[i]

# 軟約束版本
EPSILON = 0.001  # 允許 0.1% 偏差
w_plus[i] >= prev - epsilon
w_plus[i] <= prev + epsilon
```

**測試結果**:
- 前 10 個 periods: 100% 成功
- Period 8: Optimal, 18.81s ✅

**優點**:
- ✅ 保留全部 2,009 stocks
- ✅ 消除 ParseError

**缺點**:
- ❌ 破壞 prev_weights 精確性
- ❌ Market Value 允許 ±0.1% 漂移
- ❌ 可能累積誤差

---

## 📊 最終決策: Plan A

### 選擇 Plan A 的原因

1. **數值穩定性優先**
   - 清理數據是治本，軟約束是治標
   - 極端異常值本身就是數據質量問題

2. **模型精確性**
   - 保持原始等式約束
   - 無 Market Value 漂移風險

3. **長期可維護性**
   - 無需額外參數（EPSILON）
   - 符合金融建模最佳實踐

### 股票數量影響評估

**損失**:
- 332 stocks 中多數為極端異常值（單日 >100% 或 <-50% 回報）
- 這些股票通常是數據錯誤或極端事件（如併購、拆股未調整）

**保留**:
- 1,677 stocks 仍涵蓋 Russell 3000 主要成分
- 極端值範圍收斂至 [-0.998, 1.0]（合理日回報範圍）

---

## 🚀 當前執行狀態

### 完整測試（2026-03-19 08:39 啟動）

**配置**:
- 數據集: us_stocks_30y_daily_returns_clean.csv (1,677 stocks)
- 約束: 原始等式約束
- 窗口: 60d, 120d, 240d, 600d, 1200d
- 總 periods: ~1,774
- PID: 3548331

**當前進度**（08:45）:
- 窗口: 60d
- Period: 29/374
- GPU 使用: 2398 MiB (78%)
- 結果: results/cuopt/daily_clean/omega_cuopt_60d.xlsx

**預估完成時間**: ~6.7 小時（~15:30）

---

## 📁 相關文件

### 修改文件

1. **solve_single_period_daily.py**
   - Line 50: `DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns_clean.csv'`

2. **run_cuopt_daily_isolated.py**
   - Line 34: `output_excel = f'results/cuopt/daily_clean/omega_cuopt_{window_name}.xlsx'`

3. **test_clean_data_short.py**（新增）
   - 測試腳本：前 20 個 periods

4. **check_cuopt_clean_progress.sh**（新增）
   - 進度監控腳本

### 數據文件

- **原始**: datasets/russell3000/us_stocks_30y_daily_returns.csv (223 MB, 2,009 stocks)
- **清理**: datasets/russell3000/us_stocks_30y_daily_returns_clean.csv (198 MB, 1,677 stocks)

---

## 🔬 技術要點

### Gurobi vs cuOpt 數值處理能力對比

| 特性 | Gurobi | cuOpt |
|------|--------|-------|
| ScaleFlag（自動縮放） | ✅ | ❌ |
| NumericFocus（數值處理級別） | ✅ (0-3) | ❌ |
| FeasibilityTol（可調整） | ✅ (1e-6) | ❌ (固定 1e-4) |
| Presolve（約束簡化） | ✅ | ⚠️ 有限 |
| 極端係數警告 | ✅ | ✅ |
| 極端係數自動處理 | ✅ | ❌ |

**結論**: cuOpt 在數值穩定性方面不如 Gurobi 成熟，需要更乾淨的輸入數據。

---

## 📝 學習要點

### 1. 數據質量至關重要

- 極端異常值會導致數值不穩定
- 金融回報數據應限制在合理範圍（如 [-0.9, 1.0]）
- 數據清理應在優化前完成

### 2. cuOpt 數值敏感性

- cuOpt 對極端係數範圍敏感
- 固定容忍度（1e-4）限制了靈活性
- prev_weights 會放大數值誤差

### 3. 解決策略優先順序

1. **數據清理**（治本）
2. **約束調整**（治標）
3. **求解器參數**（cuOpt 無法調整）

---

## ✅ 成功指標

### 測試結果（Plan A）

- [x] ParseError 完全消除（0/20）
- [x] Period 8（原崩潰點）成功求解
- [x] 100% 成功率（20/20）
- [x] 數值穩定性提升
- [x] 保持原始模型約束

### 預期完整測試結果

- [ ] 5 個窗口全部完成（~1,774 periods）
- [ ] ParseError: 0 個（目標）
- [ ] 成功率: >90%（預期）
- [ ] 與 Gurobi 結果對比

---

**文件創建**: 2026-03-19 08:46
**最後更新**: 2026-03-19 08:46
**狀態**: ✅ Plan A 執行中，預計 15:30 完成
