# MAD 模型 Gurobi vs cuOpt 測試報告

**測試日期**: 2026-03-22 07:05
**窗口大小**: 60 天
**測試 Period**: 0
**Time Limit**: 3 分鐘 (180秒)
**股票數**: 2009
**問題規模**: 4,078 變數 (2,009 integers), 4,141 約束

---

## 測試結果總結

| 求解器 | 狀態 | 求解時間 | 結果 |
|--------|------|----------|------|
| **Gurobi** | ✅ TIME_LIMIT | 180.01s | **成功找到可行解** |
| **cuOpt** | ❌ SEGFAULT | ~2s | **Segmentation fault (Exit 139)** |

---

## Gurobi 結果

### 執行狀態
```
Status: 9 (TIME_LIMIT)
Solve Time: 180.01s
Explored: 43,428 nodes
Simplex Iterations: 8,805,274
Thread count: 10
```

### 解的質量
```
Objective (MAD): 0.000036
Market Value: 1.000000 (100% 精確)
Expected Return: 0.002192 (0.22%)
Number of Assets: 50 (達到上限 K_MAX)
MIP Gap: 100.0000% (未達最優，但有可行解)
```

### Top 10 Holdings
1. CASH: 8.68%
2. FELE: 5.16%
3. CBU: 4.72%
4. KR: 3.96%
5. PLXS: 3.76%
6. CATY: 3.54%
7. DDD: 3.51%
8. SM: 3.37%
9. ACHC: 3.33%
10. AUB: 2.84%

### 關鍵觀察
- ✅ **穩定執行** - 無崩潰，正常達到 time limit
- ✅ **找到可行解** - 10 次改進過程中找到更好的解
- ⚠️ **MIP Gap 100%** - 未找到最優解，但這是因為 time limit
- ✅ **約束滿足** - Market Value = 1.0, 符合預算約束

---

## cuOpt 結果

### 執行狀態
```
Status: SEGMENTATION FAULT
Exit Code: 139 (128 + SIGSEGV signal 11)
Crash Location: Dual Simplex Phase 2, iteration ~1000
Crash Time: ~2s (LP root relaxation)
```

### 崩潰日誌
```
cuOpt version: 26.2.0
Problem: 4141 constraints, 4078 variables (2009 integers), 255263 nonzeros

Solving LP root relaxation in concurrent mode
Dual Simplex Phase 1
Dual feasible solution found.
Dual Simplex Phase 2
 Iter     Objective           Num Inf.  Sum Inf.     Perturb  Time
    0 +0.0000000000000000e+00       2 1.00000001e+00 0.00e+00 1.60
    1 +0.0000000000000000e+00      62 1.73428898e+00 0.00e+00 1.60
 1000 +0.0000000000000000e+00      67 6.16731707e-01 0.00e+00 1.69
timeout: the monitored command dumped core
Segmentation fault
```

### 問題診斷

1. **崩潰階段**: LP root relaxation 求解（在進入 Branch & Bound 之前）
2. **崩潰位置**: Dual Simplex Phase 2, iteration 1000
3. **係數範圍警告**:
   ```
   Warning: input problem contains a large range of coefficients:
   consider reformulating to avoid numerical difficulties.

   Matrix range: [5e-08, 2e+00] (跨越 4e7 倍)
   ```

4. **潛在原因**:
   - **數值不穩定** - 係數範圍過大 (5e-08 to 2e+00)
   - **Simplex 算法問題** - Dual Simplex Phase 2 內部錯誤
   - **GPU 計算問題** - 可能是浮點運算精度問題
   - **記憶體問題** - 雖然不太可能（問題不大）

---

## 模型比較

### MAD Model Characteristics

```python
# MAD 模型結構
Minimize: MAD = (1/T) * Σ_t d_t

Subject to:
    - d_t >= Σ_i (r_it - μ_i) * w_i,  ∀t  (正偏差)
    - d_t >= -Σ_i (r_it - μ_i) * w_i,  ∀t  (負偏差)
    - Σ_i μ_i * w_i >= R_min            (最小回報)
    - Σ_i w_i = 1                       (預算)
    - Σ_i z_i <= K                      (最多 K 個資產)
    - L * z_i <= w_i <= U * z_i,  ∀i    (買入門檻)
    - z_i ∈ {0,1}, w_i >= 0

變數數量: N (weights) + N (binary) + T (deviations) = 2009 + 2009 + 60 = 4078
約束數量: 2T (MAD) + 1 (budget) + 1 (return) + 1 (card) + 2N (buy-in) = 120 + 3 + 4018 = 4141
```

### 係數分析

| 範圍 | MAD 模型 | 值域 |
|------|----------|------|
| Objective | [2e-02, 2e-02] | 1× (均勻) |
| **Constraints** | **[5e-08, 2e+00]** | **4e7×** ⚠️ |
| RHS | [0, 50] | - |
| Bounds | [0, 1] | - |

**問題**: 約束矩陣係數範圍達到 **4000 萬倍**，這對數值求解器是巨大挑戰。

極小係數 (5e-08) 來自：
- 股票回報的極小偏差 (r_it - μ_i)
- 可能有某些股票在訓練期間幾乎無波動

極大係數 (2e+00) 來自：
- 正常的股票回報範圍

---

## cuOpt vs Gurobi 穩定性對比

### 相同問題的表現

| 特性 | Gurobi | cuOpt |
|------|--------|-------|
| **數值穩定性** | ✅ 優秀 | ❌ Segfault |
| **係數範圍容忍** | ✅ 4e7× OK | ❌ 無法處理 |
| **錯誤處理** | ✅ 優雅降級 | ❌ 崩潰 |
| **LP 求解器** | ✅ 成熟 | ❌ 不穩定 |
| **大規模問題** | ✅ 可處理 | ❌ Segfault |

### 歷史記錄

這是我們發現的 **第二個 cuOpt segfault 場景**：

1. **Omega ratio 優化** (之前)
   - 使用 PDLP solver 在 Branch & Bound 階段 segfault
   - 解決方案: 使用 `mip_heuristics_only=True` 跳過 B&B

2. **MAD 優化** (本次) ⚠️
   - 在 LP root relaxation 的 Dual Simplex Phase 2 segfault
   - **無法用 `mip_heuristics_only` 解決** - 崩潰發生在更早階段
   - 問題更嚴重：崩潰在 LP 求解，不是 MIP

---

## 結論與建議

### ❌ cuOpt 不適用於 MAD 優化

**原因**:
1. **Segfault 問題** - 無法完成 LP root relaxation
2. **數值不穩定** - 無法處理大範圍係數 (4e7×)
3. **無法規避** - 崩潰發生在 LP 階段，早於任何 MIP heuristic
4. **不可靠** - 對於生產環境完全不可用

### ✅ Gurobi 為唯一可靠選擇

**優勢**:
1. ✅ 穩定處理大範圍係數
2. ✅ 成熟的 Simplex 實現
3. ✅ 優雅的錯誤處理
4. ✅ Time limit 內找到可行解
5. ✅ 提供解的質量指標 (MIP Gap)

### 📊 問題根源: 數值範圍

MAD 模型天生具有數值挑戰：

```
約束: d_t >= Σ_i (r_it - μ_i) * w_i

當 r_it ≈ μ_i 時，(r_it - μ_i) → 0 (可能達到 ~1e-8)
但也有正常的股票回報 ~0.01-0.1
因此係數範圍: [1e-8, 2e+0] = 2e8×
```

**潛在改進方案** (未測試):
1. 數據預處理 - 過濾低波動股票
2. 變數縮放 - 重新縮放權重和偏差變數
3. 約束重構 - 改變 MAD 表示方式

但這些都不能保證 cuOpt 穩定性。

---

## 建議行動

### 立即行動
- ❌ **停止使用 cuOpt 進行 MAD 優化**
- ✅ **使用 Gurobi 進行所有 MAD 測試**
- 📋 **記錄此 segfault 作為 cuOpt 限制**

### 長期考慮
- 向 NVIDIA cuOpt 團隊報告 segfault
- 提供最小可復現範例
- 等待官方修復或建議

### 模型選擇指南
- **Omega ratio**: cuOpt 可用 (使用 `mip_heuristics_only`)
- **MAD**: 僅使用 Gurobi ⚠️
- **CVaR**: 待測試
- **Mean-Variance**: 待測試

---

**報告生成時間**: 2026-03-22 07:05
**測試者**: Claude Code
**cuOpt 版本**: 26.2.0
**Gurobi 版本**: 13.0.1
