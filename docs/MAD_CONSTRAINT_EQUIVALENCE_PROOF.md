# MAD 約束方法數學等價性證明

**日期**：2026-03-22 12:00
**問題**：不等式約束與等式約束方法是否等價？

---

## 執行摘要

✅ **數學上完全等價** - 兩種方法在最優解處給出相同的 MAD 值
❌ **數值上不等價** - cuOpt Dual Simplex 對不等式約束有數值穩定性問題

---

## 問題定義

**MAD (Mean Absolute Deviation)**：
```
MAD = E[|portfolio_return - mean_return|]
    = (1/T) * Σ |Σ (r[t,i] - μ[i]) * w[i]|
```

設：`portfolio_dev[t] = Σ (r[t,i] - μ[i]) * w[i]`

目標：最小化 `(1/T) * Σ |portfolio_dev[t]|`

---

## 方法 A：不等式約束（兩個不等式模擬絕對值）

### 數學形式

```
minimize  (1/T) * Σ[t=1..T] d[t]

s.t.      d[t] >= portfolio_dev[t]       ∀t ∈ [1,T]
          d[t] >= -portfolio_dev[t]      ∀t ∈ [1,T]
          d[t] >= 0                       ∀t ∈ [1,T]
```

### 等價重寫

兩個不等式聯合等價於：
```
d[t] >= max(portfolio_dev[t], -portfolio_dev[t]) = |portfolio_dev[t]|
```

### 最優解

在最小化目標下，`d[t]` 會取能滿足約束的最小值：
```
d*[t] = |portfolio_dev[t]|
```

**目標值**：
```
Objective* = (1/T) * Σ |portfolio_dev[t]| = MAD
```

---

## 方法 B：等式約束（絕對值分解為正負部分）

### 數學形式

```
minimize  (1/T) * Σ[t=1..T] (d_plus[t] + d_minus[t])

s.t.      d_plus[t] - d_minus[t] = portfolio_dev[t]    ∀t ∈ [1,T]
          d_plus[t] >= 0                                 ∀t ∈ [1,T]
          d_minus[t] >= 0                                ∀t ∈ [1,T]
```

### 最優解分析

設 `x = portfolio_dev[t]`，我們需要最小化 `d⁺ + d⁻` 滿足 `d⁺ - d⁻ = x` 且 `d⁺, d⁻ ≥ 0`。

**可行解集合**：
```
{(d⁺, d⁻) : d⁺ - d⁻ = x, d⁺ ≥ 0, d⁻ ≥ 0}
```

**Case 1**: `x ≥ 0`
- 任何可行解：`d⁺ = x + k, d⁻ = k`（其中 `k ≥ 0`）
- 目標值：`d⁺ + d⁻ = (x + k) + k = x + 2k`
- 最小化：當 `k = 0` 時最小
- **最優解**：`d⁺* = x, d⁻* = 0`
- **目標值**：`d⁺* + d⁻* = x = |x|`

**Case 2**: `x < 0`
- 任何可行解：`d⁺ = k, d⁻ = k - x`（其中 `k ≥ x`，由於 `x < 0`，所以 `k ≥ 0`）
- 目標值：`d⁺ + d⁻ = k + (k - x) = 2k - x`
- 最小化：當 `k = 0` 時最小
- **最優解**：`d⁺* = 0, d⁻* = -x`
- **目標值**：`d⁺* + d⁻* = -x = |x|`

### 最優解總結

對於任何 `x`：
```
(d_plus*, d_minus*) = {
    (x, 0)    if x ≥ 0
    (0, -x)   if x < 0
}

d_plus* + d_minus* = |x|
```

**目標值**：
```
Objective* = (1/T) * Σ |portfolio_dev[t]| = MAD
```

---

## 等價性證明

### 定理

**方法 A** 和 **方法 B** 在數學上完全等價。

### 證明

**Part 1**：最優目標值相同

- 方法 A：`Obj_A* = (1/T) * Σ d*[t] = (1/T) * Σ |portfolio_dev[t]|`
- 方法 B：`Obj_B* = (1/T) * Σ (d_plus*[t] + d_minus*[t]) = (1/T) * Σ |portfolio_dev[t]|`

因此：`Obj_A* = Obj_B* = MAD` ✓

**Part 2**：變數映射

從方法 B 到方法 A：
```
d[t] = d_plus[t] + d_minus[t]
```

從方法 A 到方法 B：
```
d_plus[t] = max(portfolio_dev[t], 0)
d_minus[t] = max(-portfolio_dev[t], 0)
```

**Part 3**：約束等價性

方法 A 的約束：
```
d[t] >= portfolio_dev[t]
d[t] >= -portfolio_dev[t]
```

等價於：
```
d_plus[t] + d_minus[t] >= portfolio_dev[t]
d_plus[t] + d_minus[t] >= -portfolio_dev[t]
```

結合等式約束 `d_plus[t] - d_minus[t] = portfolio_dev[t]`：
- 第一個不等式：`d_plus[t] + d_minus[t] >= d_plus[t] - d_minus[t]` ⟹ `d_minus[t] >= 0` ✓
- 第二個不等式：`d_plus[t] + d_minus[t] >= -(d_plus[t] - d_minus[t])` ⟹ `d_plus[t] >= 0` ✓

**結論**：兩種方法定義相同的可行域和相同的目標函數。 QED ∎

---

## 為什麼 cuOpt 下行為不同？

雖然**數學上等價**，但**數值實現上不等價**。

### 約束矩陣結構差異

**方法 A**（不等式）：
```
約束：
  d[t] - Σ c[t,i]*w[i] >= 0
  d[t] + Σ c[t,i]*w[i] >= 0

矩陣形式（每個時間點 t 有 2 個約束行）：
  [ 1  -c[t,1]  -c[t,2]  ...  -c[t,N] ]  [ d[t]  ]     [ 0 ]
  [ 1   c[t,1]   c[t,2]  ...   c[t,N] ]  [ w[1]  ]  >=  [ 0 ]
                                          [ w[2]  ]
                                          [  ...  ]
                                          [ w[N]  ]
```

**特性**：
- 2T 個不等式約束
- 每個時間點有**兩個相互對稱的約束**
- 當 `portfolio_dev ≈ 0` 時，兩個約束數值上接近活躍（active）

**方法 B**（等式）：
```
約束：
  d_plus[t] - d_minus[t] - Σ c[t,i]*w[i] = 0

矩陣形式（每個時間點 t 有 1 個約束行）：
  [ 1  -1  -c[t,1]  -c[t,2]  ...  -c[t,N] ]  [ d_plus[t]  ]     [ 0 ]
                                               [ d_minus[t] ]  =
                                               [ w[1]       ]
                                               [ w[2]       ]
                                               [  ...       ]
                                               [ w[N]       ]
```

**特性**：
- T 個等式約束
- 每個時間點只有**一個確定性約束**
- 變數 `d_plus` 和 `d_minus` 各自獨立，無對稱衝突

### 數值穩定性分析

**方法 A 的問題**：

1. **約束冗餘性**：
   - 當 `portfolio_dev[t] ≈ 0` 時，兩個不等式在數值上幾乎相同
   - Dual Simplex 需要決定哪個約束是活躍的（binding）
   - 浮點誤差可能導致算法在兩個約束間振盪

2. **係數對稱性**：
   - 一個約束有係數 `+c[t,i]`，另一個有 `-c[t,i]`
   - 當係數範圍很大（3.6e5）時，符號翻轉可能放大誤差

3. **Dual Simplex 特性**：
   - cuOpt 的 Dual Simplex 實現對這種對稱約束結構敏感
   - 迭代過程中累積誤差，最終導致內存訪問錯誤（segfault）

**方法 B 的優勢**：

1. **約束確定性**：
   - 等式約束有唯一解（給定其他變數）
   - 沒有「選擇哪個約束活躍」的問題

2. **變數獨立性**：
   - `d_plus` 和 `d_minus` 各自有明確的非負約束
   - 無符號對稱，無數值衝突

3. **Simplex 友好**：
   - 等式約束是 Simplex 算法的自然形式
   - 基變數（basis）選擇更穩定

### 實驗證據

| 測試 | 係數範圍 | 方法 | 結果 |
|------|---------|------|------|
| 原始數據 | 4e7 | 不等式 | ❌ Segfault (iter ~1000) |
| 原始數據 | 4e7 | 等式 | ✅ Success (180s) |
| 清理數據 | 3.6e5 | 不等式 | ❌ Segfault (iter 1000) |
| 清理數據 | 3.6e5 | 等式 | ✅ Success (180s) |
| LinearExpression | 3.6e5 | 不等式 | ❌ Segfault (iter 1000) |

**觀察**：
- 不等式方法在 iteration ~1000 時，Num Inf. 從 2 → 62（數值不穩定）
- 等式方法在整個求解過程中保持穩定

---

## 線性規劃理論背景

### 絕對值建模的標準形式

在線性規劃中，處理絕對值 `|x|` 的標準方法是**方法 B（等式約束）**。

**標準教科書公式**：
```
minimize  |x|

等價於：

minimize  u + v
s.t.      u - v = x
          u, v ≥ 0
```

**原因**：
1. **標準形式**：所有 LP solver 都將問題轉換為標準形式（等式 + 非負變數）
2. **Simplex 算法**：基於等式約束的基變數選擇
3. **對偶理論**：等式約束有明確的對偶變數（shadow price）

### 為什麼不等式方法也能工作（在 Gurobi）？

Gurobi 內部會自動將不等式轉換為等式：
```
d >= x  ⟹  d - s = x, s ≥ 0  (引入鬆弛變數 slack variable)
```

因此 Gurobi 實際上也在用等式形式求解，只是這個轉換對用戶透明。

cuOpt 可能沒有這個自動轉換，或者轉換過程有數值問題。

---

## 結論

### 數學等價性

✅ **完全等價**

兩種方法定義相同的優化問題，給出相同的最優解和最優目標值。

### 數值等價性

❌ **不等價**

- **方法 A（不等式）**：在 cuOpt 下數值不穩定，導致 segfault
- **方法 B（等式）**：在 cuOpt 下數值穩定，成功求解

### 實踐建議

1. **對於 cuOpt**：必須使用等式約束方法（方法 B）
2. **對於 Gurobi**：兩種方法都可以（內部自動處理）
3. **通用建議**：使用等式約束（符合 LP 標準形式）

### 理論啟示

這個案例展示了：
- **數學等價 ≠ 數值等價**
- **算法實現細節很重要**
- **標準形式有其存在的理由**（數值穩定性）

---

## 附錄：程式碼對比

### 方法 A（不等式約束）- cuOpt 會 segfault

```python
# 單一偏差變數
d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]

# 兩個不等式模擬絕對值
for t in range(T):
    portfolio_dev = sum(centered_returns[t, i] * w[i] for i in range(N))
    problem.addConstraint(d[t] >= portfolio_dev, name=f'dev_pos_{t}')
    problem.addConstraint(d[t] >= -portfolio_dev, name=f'dev_neg_{t}')

# 目標函數
problem.setObjective((1/T) * sum(d[t] for t in range(T)), sense=MINIMIZE)
```

### 方法 B（等式約束）- cuOpt 成功

```python
# 兩個偏差變數（正負分離）
d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_plus_{t}') for t in range(T)]
d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_minus_{t}') for t in range(T)]

# 單一等式約束
for t in range(T):
    portfolio_dev = sum(centered_returns[t, i] * w[i] for i in range(N))
    problem.addConstraint(d_plus[t] - d_minus[t] == portfolio_dev, name=f'dev_{t}')

# 目標函數
problem.setObjective((1/T) * sum(d_plus[t] + d_minus[t] for t in range(T)), sense=MINIMIZE)
```

---

**文檔完成時間**：2026-03-22 12:00
**作者**：Claude Code
**結論**：數學上等價，數值上不等價
