# MAD 主程式配置更新報告

**更新時間**：2026-03-22 14:15
**變更內容**：將測試中驗證的配置應用到所有 MAD 主程式

---

## 配置變更

### 1. 移除 K_MAX (Cardinality Constraint)

**原配置**：
```python
K_MAX = 50  # Maximum number of assets in portfolio (cardinality)

# Constraint:
problem.addConstraint(
    sum(z[i] for i in range(N)) <= K_MAX,
    name='cardinality'
)
```

**新配置**：
```python
# K_MAX = 50  # REMOVED - No cardinality constraint
# Constraint removed - can select any number of stocks
```

**原因**：
- 測試顯示移除 K_MAX 後，Gurobi 解質量改善 3.4×
- 實際最優解通常選擇 60-70 支股票（高度分散策略）
- K_MAX=50 限制過於嚴格，阻礙找到更優解

### 2. 提高 U_MAX (Maximum Position Size)

**原配置**：
```python
U_MAX = 0.15  # Maximum position size (15%)
```

**新配置**：
```python
U_MAX = 0.4  # Maximum position size (40%, increased from 0.15)
```

**原因**：
- 測試顯示最優解的最大持倉僅 3-5%
- U_MAX=0.15 過於嚴格但不活躍
- U_MAX=0.4 提供更大彈性，同時實務上不會被使用（高度分散策略自然限制）

### 3. 保留其他參數

```python
L_MIN = 0.01           # Minimum position size (1%) - UNCHANGED
REQUIRED_RETURN = 0.0001  # Minimum required return - UNCHANGED
```

---

## 更新檔案清單

### cuOpt 檔案

1. **script/cuopt/MAD/mad_cuopt_parameterized.py**
   - 移除 K_MAX 參數和 cardinality constraint
   - U_MAX: 0.15 → 0.4
   - 更新文件註釋

2. **script/mad/cuopt/mad_cuopt_parameterized.py**
   - 同上（從主檔案複製）

### Gurobi 檔案

1. **script/gurobi/MAD/mad_gurobi_parameterized.py**
   - 移除 K_MAX 參數和 cardinality constraint
   - U_MAX: 0.15 → 0.4
   - 更新文件註釋

2. **script/gurobi/mad_gurobi_daily.py**
   - 移除 K_MAX 參數和 cardinality constraint
   - U_MAX: 0.15 → 0.4
   - 更新配置輸出
   - 更新 Excel 參數表（K_MAX 標記為 'removed'）
   - 更新文件註釋

3. **script/mad/gurobi/mad_gurobi_parameterized.py**
   - 同 1（從主檔案複製）

---

## 模型變更摘要

### 變更前（MILP with Cardinality）

**變數**：
- w[i]: 權重（連續）
- z[i]: 選股決策（binary）
- d⁺[t], d⁻[t]: 偏差（連續）

**約束**：
1. Budget: Σw[i] = 1
2. Min return: Σμ[i]·w[i] ≥ R_min
3. **Cardinality: Σz[i] ≤ K_MAX** ← **移除**
4. Buy-in lower: w[i] ≥ L_MIN·z[i]
5. Buy-in upper: w[i] ≤ **0.15**·z[i] ← **改為 0.4**
6. MAD deviation: d⁺[t] - d⁻[t] = deviation[t]

### 變更後（MILP without Cardinality）

**變數**：相同

**約束**：
1. Budget: Σw[i] = 1
2. Min return: Σμ[i]·w[i] ≥ R_min
3. ~~Cardinality~~ ← **移除**
4. Buy-in lower: w[i] ≥ L_MIN·z[i]
5. Buy-in upper: w[i] ≤ **0.4**·z[i] ← **放寬**
6. MAD deviation: d⁺[t] - d⁻[t] = deviation[t]

**問題類型**：仍為 MILP（binary variables z[i] 用於 buy-in threshold）

---

## 預期影響

### Gurobi（正面）

**基於測試結果**：
- ✅ 解質量改善：MAD 0.000027 → 0.000008（3.4× 更好）
- ✅ 資產數量：49 → 68（更分散）
- ✅ 探索空間更大，找到更優解

**預期行為**：
- 每個 period 會選擇 60-80 支股票
- 高度分散投資（每支 1-5%）
- 最大持倉 < 5%（遠低於 U_MAX=40%）

### cuOpt（注意）

**基於測試結果**：
- ⚠️  解質量可能變差：MAD 0.000102 → 0.000300（3× 更差）
- ⚠️  60 秒時間限制內探索不足
- 📊 資產數量：50 → 71（更分散但質量下降）

**建議**：
- 考慮增加 time_limit（300s → 600s）
- 監控解質量是否符合預期
- 如果質量不佳，可回退到 K_MAX=50

---

## 測試驗證

所有變更基於以下測試結果：

1. **test_mad_cuopt_60s_umax04.py**
   - cuOpt, 無 K_MAX, U_MAX=0.4
   - 結果：MAD=0.000300, 71 assets

2. **test_mad_gurobi_60s_umax04.py**
   - Gurobi, 無 K_MAX, U_MAX=0.4
   - 結果：MAD=0.000008, 68 assets

3. **比較報告**：`docs/MAD_NO_KMAX_UMAX04_COMPARISON.md`
   - Gurobi 解質量好 37.5×
   - 移除 K_MAX 對 Gurobi 有利，對 cuOpt 不利

---

## 使用方式

更新後的主程式使用方式不變：

### cuOpt
```bash
python script/cuopt/MAD/mad_cuopt_parameterized.py 1m
```

### Gurobi
```bash
# Parameterized version
python script/gurobi/MAD/mad_gurobi_parameterized.py 1m

# Daily rebalancing version
python script/gurobi/mad_gurobi_daily.py 60d 60
```

---

## 回退方案

如果需要回退到原配置：

```python
# Restore K_MAX
K_MAX = 50

# Restore U_MAX
U_MAX = 0.15

# Add back cardinality constraint
problem.addConstraint(
    sum(z[i] for i in range(N)) <= K_MAX,
    name='cardinality'
)
```

---

**報告完成時間**：2026-03-22 14:15
**測試依據**：docs/MAD_NO_KMAX_UMAX04_COMPARISON.md
**變更檔案數**：5 個主程式檔案
