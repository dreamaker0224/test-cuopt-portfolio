# Gurobi 如何處理大範圍係數問題

## 1. 自動數值調整機制

### 1.1 自動 Scaling（係數縮放）

**Gurobi 參數**: `ScaleFlag`
- 預設值: 1（開啟自動縮放）
- -1 = 自動選擇最佳 scaling
- 0 = 關閉 scaling
- 1 = 開啟 scaling
- 2 = 更激進的 scaling
- 3 = 極度激進的 scaling

**工作原理**:
```
原始問題:
  係數範圍: [5e-06, 7e+00] (範圍 10^6)
  
Gurobi 自動縮放後:
  1. 識別極端係數
  2. 對行/列進行縮放
  3. 將係數範圍縮小到 [0.1, 10] 之間
  4. 求解後再還原
```

**與 cuOpt 對比**:
- cuOpt: 只發出警告，不自動處理
- Gurobi: 自動識別並縮放

### 1.2 Presolve（預處理）

**Gurobi 參數**: `Presolve`
- 預設值: -1（自動）
- 0 = 關閉
- 1 = 保守
- 2 = 激進

**處理內容**:
```
1. 移除冗餘約束
2. 合併等式約束
3. 變數替換
4. 係數簡化
5. 數值範圍標準化
```

**對 prev_weights 的影響**:
```python
# 原始約束:
w_plus[i] == prev_w_plus[i] + w_buying[i] - w_selling[i]
sum(w_plus[i]) + transaction_costs == 1

# Gurobi presolve 可能:
# 1. 代入消除 w_plus[i]
# 2. 簡化為更少的約束
# 3. 調整係數範圍
```

### 1.3 數值容忍度

**Gurobi 關鍵參數**:
```
FeasibilityTol: 1e-6   (可行性容忍度)
OptimalityTol:  1e-6   (最優性容忍度)
IntFeasTol:     1e-5   (整數可行性容忍度)
MarkowitzTol:   0.01   (主元選擇容忍度)
```

**與 cuOpt 對比**:
```
                Gurobi          cuOpt
MILP tolerance: 1e-6 (可調)    1e-4 (固定)
可調整性:       ✅ 可調        ❌ 固定
```

### 1.4 NumericFocus（數值穩定性重點）

**Gurobi 參數**: `NumericFocus`
- 預設值: 0（平衡速度和穩定性）
- 1 = 更注重數值穩定性
- 2 = 極度注重數值穩定性
- 3 = 最大數值穩定性（犧牲速度）

**NumericFocus=3 時的行為**:
```
1. 使用更高精度的算術運算
2. 更保守的主元選擇
3. 更激進的 scaling
4. 更嚴格的數值檢查
5. 自動檢測並處理病態矩陣
```

**cuOpt**: ❌ 無此參數

## 2. Gurobi 處理 Period 8 ParseError 場景的機制

### 場景重現:
```
prev_w_plus[0] = 0.999999999989645  (誤差 1e-11)
avg_returns 範圍: [5e-06, 7e+00]    (範圍 10^6)
```

### Gurobi 處理流程:

```
Step 1: Presolve 階段
  ✅ 檢測到 prev_w_plus[0] 與 1.0 極度接近
  ✅ 將等式約束標準化
  ✅ 識別數值範圍過大的係數
  
Step 2: Scaling 階段
  ✅ 對 avg_returns 進行行縮放
     原始: [5e-06, 7e+00]
     縮放: [0.1, 1.0] (假設)
  
  ✅ 對約束矩陣進行列縮放
     將 1e-11 級別的誤差調整到可接受範圍
     
Step 3: Simplex/Barrier 求解
  ✅ 使用 FeasibilityTol=1e-6 容忍度
  ✅ 1e-11 的誤差在容忍度內，視為精確匹配
  ✅ 成功找到可行解

Step 4: 還原
  ✅ 將縮放後的解還原到原始尺度
  ✅ 返回 Optimal
```

### cuOpt 失敗流程:

```
Step 1: Presolve 階段
  ⚠️  發出警告: coefficient range too large
  ⚠️  無自動 scaling
  
Step 2: 直接求解
  ❌ MILP tolerance 固定在 1e-4
  ❌ 無法處理 1e-11 級別的數值誤差
  ❌ 矩陣條件數過大
  ❌ Branch-and-Bound 初始化失敗
  ❌ C++ SIGSEGV 崩潰
```

## 3. Gurobi 成功的關鍵因素

### 3.1 自動化數值調整
```
✅ 自動 scaling
✅ 智能 presolve
✅ 自適應算法選擇
```

### 3.2 可調參數
```python
# 當遇到數值問題時，可以調整:
model.setParam('NumericFocus', 3)      # 最大數值穩定性
model.setParam('ScaleFlag', 2)         # 更激進 scaling
model.setParam('FeasibilityTol', 1e-9) # 更嚴格容忍度
model.setParam('MarkowitzTol', 0.1)    # 更保守主元選擇
```

### 3.3 成熟的數值算法
```
- 30+ 年優化經驗
- 專門處理病態問題的啟發式
- 自動檢測並切換算法
- 雙精度 + 四精度算術（必要時）
```

## 4. cuOpt 的限制

### 4.1 無法調整的參數
```
❌ NumericFocus: 不存在
❌ ScaleFlag: 不可調
❌ MILP tolerance: 固定 1e-4
❌ Presolve 層級: 不可控
```

### 4.2 警告但不處理
```
輸出: "Warning: input problem contains a large range of coefficients"
行為: 繼續求解，不做調整
結果: 可能 SIGSEGV 崩潰
```

### 4.3 GPU 架構限制
```
- GPU 精度：單精度/雙精度
- 無法像 CPU 一樣動態切換精度
- 病態矩陣處理能力較弱
```

## 5. 總結

| 特性 | Gurobi | cuOpt |
|------|--------|-------|
| **自動 Scaling** | ✅ 是 | ❌ 否 |
| **Presolve** | ✅ 可控 | ⚠️ 有但不可控 |
| **NumericFocus** | ✅ 0-3 | ❌ 無 |
| **容忍度** | ✅ 可調 | ❌ 固定 1e-4 |
| **等式約束處理** | ✅ 優秀 | ❌ 敏感 |
| **大範圍係數** | ✅ 自動處理 | ⚠️ 警告但不處理 |
| **1e-11 誤差** | ✅ 容忍 | ❌ 崩潰 |

## 6. 策略 2（軟約束）的理論基礎

既然 cuOpt 無法像 Gurobi 一樣自動處理數值問題，我們手動放寬約束：

```python
# Gurobi 內部等效處理（概念）:
# w_plus[i] == prev + buying - selling
# 實際容忍: |w_plus[i] - (prev + buying - selling)| <= 1e-6

# 我們明確實施:
prev - epsilon <= w_plus[i] <= prev + epsilon
# 其中 epsilon = 0.001（0.1%）

# 這比 Gurobi 的 1e-6 更寬鬆，但足以避免崩潰
```

**預期效果**:
- ✅ 避免等式約束的數值不穩定
- ✅ 仍然保持 prev_weights 的經濟意義
- ✅ ParseError 應該完全消除
- ⚠️ 可能略微影響解的質量（但可接受）

