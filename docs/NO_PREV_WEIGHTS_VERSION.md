# cuOpt 無 prev_weights 版本說明

**創建時間**: 2026-03-18 01:30

---

## 📋 概述

基於 Russell 3000 (2,009 stocks) 30年日資料的測試，使用 prev_weights 導致嚴重問題：

1. **ParseError**: 10 個 (1.1%) - prev_weights 導致 C++ 層 SIGSEGV 崩潰
2. **NoTermination**: 926 個 (52.2%) - 數值不穩定，300s 內無法找到可行解
3. **總失敗率**: 52.8% (936/1,774)

**本版本移除 prev_weights**，測試是否能改善成功率。

---

## 🔄 版本對比

### 原版（使用 prev_weights）

| 窗口 | 成功率 | 主要失敗原因 |
|------|--------|-------------|
| 60d | 98.1% | ParseError (7 個) |
| 120d | 37.2% | NoTermination (231 個) |
| 240d | 36.7% | NoTermination (230 個) |
| 600d | 33.1% | NoTermination (232 個) |
| 1200d | 26.5% | NoTermination (233 個) |
| **總計** | **47.2%** | **NoTermination 主導** |

### 無 prev_weights 版本（待測試）

**預期改善**：
- ✅ ParseError → 0 個（移除 prev_weights 約束）
- ⚠️ NoTermination → 可能仍然存在（數值不穩定的根本原因是數據異常值）
- 📊 預估成功率：50-70%（可能改善，但不會到 100%）

---

## 📁 檔案結構

### 新增檔案

```
solve_single_period_daily_no_prev_weights.py  # 單 period 求解器（無 prev_weights）
run_cuopt_daily_isolated_no_prev_weights.py   # 執行器（無 prev_weights）
NO_PREV_WEIGHTS_VERSION.md                    # 本說明文件
```

### 主要差異

#### 1. solve_single_period_daily_no_prev_weights.py

**移除部分**：
```python
# 不再接受 prev_weights 參數
- PREV_WEIGHTS_JSON = sys.argv[3] if len(sys.argv) > 3 else None
- prev_weights = json.loads(PREV_WEIGHTS_JSON) if PREV_WEIGHTS_JSON else None

# 不再添加 period linkage 約束
- if prev_weights is not None:
-     for i in range(N):
-         problem.addConstraint(w_plus[i] == prev_weights['w_plus'][i] + ...)
-         problem.addConstraint(w_minus[i] == prev_weights['w_minus'][i] + ...)
```

**保留部分**：
- 所有其他約束（capital, min_return, position_bounds, mutex, omega）
- Subprocess 隔離執行
- 10 threads
- 300s timeout

#### 2. run_cuopt_daily_isolated_no_prev_weights.py

**主要變更**：
```python
# 輸出目錄改為 daily_no_prev_weights
- self.output_excel = f'results/cuopt/daily/omega_cuopt_{window_name}.xlsx'
+ self.output_excel = f'results/cuopt/daily_no_prev_weights/omega_cuopt_{window_name}.xlsx'

# 調用無 prev_weights 版本
- cmd = ['python3', 'solve_single_period_daily.py', ...]
+ cmd = ['python3', 'solve_single_period_daily_no_prev_weights.py', ...]

# 不傳遞 prev_weights
- if self.prev_weights_json:
-     cmd.append(self.prev_weights_json)

# 不更新 prev_weights
- if 'w_plus' in result and 'w_minus' in result:
-     self.prev_weights_json = json.dumps({...})
```

---

## 🚀 使用方法

### 執行全部 5 個窗口

```bash
python3 run_cuopt_daily_isolated_no_prev_weights.py
```

### 輸出位置

```
results/cuopt/daily_no_prev_weights/
├── omega_cuopt_60d.xlsx
├── omega_cuopt_120d.xlsx
├── omega_cuopt_240d.xlsx
├── omega_cuopt_600d.xlsx
└── omega_cuopt_1200d.xlsx
```

### 預估執行時間

基於原版的時間（但可能更快，因為少了約束）：

| 窗口 | Periods | 預估時間 |
|------|---------|----------|
| 60d | 374 | 1-2 小時 |
| 120d | 371 | 1-2 小時 |
| 240d | 365 | 1-2 小時 |
| 600d | 347 | 2-3 小時 |
| 1200d | 317 | 3-4 小時 |
| **總計** | **1,774** | **8-13 小時** |

---

## 📊 預期結果

### 最佳情況

如果 prev_weights 是主要問題：
- ParseError: 0 個 ✓
- 成功率: 80-100% ✓
- 證明 prev_weights 是關鍵瓶頸

### 最壞情況

如果數據異常值是主要問題：
- ParseError: 0 個 ✓
- NoTermination: 仍然 ~900 個 ❌
- 成功率: 仍然 ~50% ❌
- 證明數據質量是根本問題

### 最可能情況

兩者都有影響：
- ParseError: 0 個 ✓
- NoTermination: 減少到 ~300-500 個 ⚠️
- 成功率: 60-75% ⚠️
- 證明兩個因素都重要

---

## 🔬 分析計劃

執行完成後，比較以下指標：

### 1. 成功率比較

```
                    原版    無 prev_weights    改善
60d:               98.1%         ?%            ?%
120d:              37.2%         ?%            ?%
240d:              36.7%         ?%            ?%
600d:              33.1%         ?%            ?%
1200d:             26.5%         ?%            ?%
總計:              47.2%         ?%            ?%
```

### 2. 失敗類型分析

```
                    原版           無 prev_weights
ParseError:         10 (1.1%)          0 (0%)
NoTermination:     926 (52.2%)         ?
成功:              838 (47.2%)         ?
```

### 3. 求解時間比較

約束數量減少 → 可能更快：
- 移除 2×2,009 = 4,018 個等式約束
- 變數耦合度降低
- Branch-and-Bound 搜索空間縮小

---

## 💡 理論分析

### prev_weights 為何導致問題？

#### 1. 增加約束數量
- 原本：~4,200 約束
- 加上 prev_weights：~8,218 約束（+96%）

#### 2. 變數耦合
- 2,009 個 w_plus 變數相互耦合
- 2,009 個 w_minus 變數相互耦合
- 搜索空間呈指數增長

#### 3. 數值不穩定
- 當 prev_weights 包含異常值（如 946,099）
- 等式約束放大數值誤差
- cuOpt 數值容忍度低，無法初始化可行解

### 移除後的影響

**正面影響**：
- ✅ 約束數減少 96%
- ✅ 變數解耦
- ✅ 數值穩定性提升
- ✅ 無 ParseError

**負面影響**：
- ❌ 失去 warm start 優勢
- ❌ 每個 period 從零開始
- ❌ 可能稍慢（但 cuOpt 對 warm start 不敏感）

**淨效果預估**：**正面 > 負面**

---

## 🎯 結論預測

基於理論分析，預測：

### 如果成功率提升到 80%+
→ **prev_weights 是主要瓶頸**
→ cuOpt 在無 prev_weights 時可用於大規模問題

### 如果成功率仍在 50-60%
→ **數據異常值是主要瓶頸**
→ cuOpt 對數值不穩定性極度敏感
→ 無論有無 prev_weights，cuOpt 都不適用於真實金融數據

### 與 Gurobi 對比

即使 cuOpt 成功率達到 80%：
- Gurobi: 100% 成功率，2.5s 平均
- cuOpt: 80% 成功率，15-53s 平均
- **Gurobi 仍然更優**

---

## 📝 下一步

1. ✅ 創建無 prev_weights 版本
2. ⏳ 執行測試（8-13 小時）
3. 📊 生成對比報告
4. 🎯 確定根本原因
5. 📑 更新最終結論

---

**創建完成**：2026-03-18 01:30
**狀態**：待執行測試
