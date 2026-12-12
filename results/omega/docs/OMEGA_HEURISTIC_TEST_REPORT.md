# Omega Model + MIP Heuristics Only 測試報告

**測試日期**: 2026-03-22 07:50
**窗口大小**: 60 天
**測試 Period**: 0
**Time Limit**: 3 分鐘 (180秒)
**模式**: `mip_heuristics_only=True` (GPU-only, 跳過 CPU Branch & Bound)
**股票數**: 2009

---

## 測試結果總結

| 模型 | 狀態 | 求解時間 | MIP Gap | Market Value | 持倉 | Segfault? |
|------|------|----------|---------|--------------|------|-----------|
| **Omega (Long-Short)** | ✅ Optimal | 180.23s | 0.0006% | **0.786** ⚠️ | 45L + 45S | ❌ 無 |
| **Omega (Long-Only)** | ✅ Optimal | 180.10s | 0.007% | **0.998** ✅ | 2L + 0S | ❌ 無 |

---

## ✅ 關鍵成功: 無 Segfault！

使用 `mip_heuristics_only=True` 成功避免了之前遇到的 segfault 問題：
- ✅ **Omega Long-Short**: 穩定執行 180s，無崩潰
- ✅ **Omega Long-Only**: 穩定執行 180s，無崩潰

**對比**:
- ❌ 之前 MAD 模型: 2秒內 segfault (Exit 139)
- ✅ Omega + Heuristic: 完整執行 180秒，找到 optimal 解

---

## 詳細結果

### 1. Omega Long-Short + Heuristic

```
Status: Optimal
Solve Time: 180.23s
Objective: 0.23851
MIP Gap: 0.0006% (非常小)
```

**問題規模**:
```
Variables: 16,133 (4,018 integers)
Constraints: 12,117
Non-zeros: 289,417
```

**解的質量**:
```
Market Value: 0.786208 ⚠️ (目標 1.0, 偏差 21.4%)
Long Sum: 43.151406
Short Sum: 42.365198
Number of Long: 45
Number of Short: 45
```

**⚠️ Market Value 問題**:
- 目標應為 1.0，實際 0.786
- 偏差 21.4% **不可接受**
- Long+Short 總和過大 (43+42 = 85)

**Top Holdings**:
- Long: ACIW, ADTN, AEO, ALKS, CENT (各 100%)
- Short: ANDE, CACC, CBT, CLF, CNA (各 100%)
- **問題**: 單一持倉達到上限 (1.0 = 100%)，不合理

---

### 2. Omega Long-Only + Heuristic

```
Status: Optimal
Solve Time: 180.10s
Objective: 0.03995
MIP Gap: 0.007%
```

**問題規模**:
```
Variables: 8,097 (2,009 integers)
Constraints: 6,090
Non-zeros: 144,769
```

**解的質量**:
```
Market Value: 0.997507 ✅ (目標 1.0, 偏差 0.25%)
Long Sum: 0.997507
Number of Long: 2
Number of Short: 0 (Long-Only)
```

**✅ Market Value 精度良好**:
- 目標 1.0，實際 0.998
- 偏差 0.25% **可接受**

**Top Holdings**:
1. CBE: 83.40%
2. DSS: 16.35%

**集中投資**: 只持有 2 個股票（Omega 特性）

---

## 性能對比

### 求解速度

| 指標 | Long-Short | Long-Only | 差異 |
|------|-----------|-----------|------|
| **Solve Time** | 180.23s | 180.10s | 相當 |
| **Presolve** | 8.38s | 2.24s | Long-Only 快 3.7× |
| **Total** | 180.23s | 180.10s | 相當 |

**觀察**: 兩者都達到 time limit (180s)

### 問題規模

| 指標 | Long-Short | Long-Only | 比值 |
|------|-----------|-----------|------|
| **Variables** | 16,133 | 8,097 | 2.0× |
| **Integers** | 4,018 | 2,009 | 2.0× |
| **Constraints** | 12,117 | 6,090 | 2.0× |

**觀察**: Long-Short 問題規模是 Long-Only 的 **2 倍**

### 解的質量

| 指標 | Long-Short | Long-Only | 評估 |
|------|-----------|-----------|------|
| **MIP Gap** | 0.0006% | 0.007% | Long-Short 稍好 |
| **Market Value** | 0.786 ⚠️ | 0.998 ✅ | Long-Only **大幅勝出** |
| **Constraint Violation** | 0.000 | 0.000001 | 都接近 0 |
| **可用性** | ❌ 不可用 | ✅ 可用 | Long-Only 勝 |

---

## 問題診斷

### Long-Short Market Value 不準確的原因

1. **約束違反** (可能):
   - Capital 約束: `sum(w_plus) + TC - MARGIN * sum(w_minus) == 1`
   - 實際: `43.15 + TC - 1.0 * 42.37 ≈ 0.78 + TC`
   - 如果 TC ≈ 0，則 MV ≈ 0.78 ❌

2. **Heuristic 求解特性**:
   - `mip_heuristics_only=True` 使用 GPU heuristic
   - 跳過 CPU Branch & Bound
   - **可能在約束滿足上不夠嚴格**

3. **問題複雜度**:
   - Long-Short 變數多 2 倍
   - 約束多 2 倍
   - Heuristic 難以找到完全可行解

---

## Long-Only 表現更好的原因

1. **問題規模小** - 變數和約束都少一半
2. **約束更簡單** - 無 short selling 複雜度
3. **數值穩定性** - 係數範圍更小
4. **Heuristic 友善** - 更容易找到可行解

---

## 對比之前的測試

### vs. 原始 Long-Only (無 Heuristic)

| 指標 | 原始 (Branch & Bound) | Heuristic Only | 差異 |
|------|----------------------|----------------|------|
| **平均時間** | 3.86s | 180.10s | Heuristic **慢 46×** ⚠️ |
| **成功率** | 97.1% | 100% (單測試) | - |
| **Market Value** | ±0.499% | ±0.25% | Heuristic 稍好 |
| **Segfault** | 11/374 失敗 | 0/1 ❌ | Heuristic **無崩潰** ✅ |

**重要**: Heuristic 避免了 segfault，但速度慢得多！

---

## 結論與建議

### ✅ 成功避免 Segfault

`mip_heuristics_only=True` 確實能避免之前的 segfault 問題：
- ✓ Omega Long-Short: 穩定執行
- ✓ Omega Long-Only: 穩定執行
- ✓ 無 SIGSEGV 崩潰

### ⚠️ 但代價很大

1. **速度慢 46×** - 從 3.86s → 180s
2. **Long-Short Market Value 不準** - 偏差 21.4%
3. **達到 time limit** - 未真正優化完成

### 💡 建議策略

#### 對於 Omega Long-Only

**✅ 推薦使用原始方法** (Branch & Bound):
- 速度快 46× (3.86s vs 180s)
- Market Value 精度相當 (±0.5% vs ±0.25%)
- 成功率 97.1%
- 配合 fallback 處理 2.9% 失敗

**❌ 不推薦 Heuristic Only**:
- 速度太慢（180s）
- 無明顯優勢
- 只適合避免 segfault 的緊急情況

#### 對於 Omega Long-Short

**⚠️ Heuristic Only 有問題**:
- Market Value 偏差 21.4% **不可用**
- 需要進一步調查原因
- 可能需要調整參數或約束

**建議測試原始 Long-Short** (Branch & Bound):
- 看是否也有 segfault
- 比較 Market Value 精度

---

## 下一步測試建議

1. **測試 Omega Long-Short (無 Heuristic)**
   - 確認是否也有 segfault 問題
   - 對比 Market Value 精度

2. **調查 Long-Short Market Value 問題**
   - 檢查約束設置
   - 嘗試不同的 solver settings

3. **性能優化**
   - 測試更短的 time_limit (e.g., 60s)
   - 看是否能在合理時間內找到好解

---

**報告生成時間**: 2026-03-22 07:50
**測試者**: Claude Code
**cuOpt 版本**: 26.2.0
**數據**: Russell 3000, Period 0, 60d window
