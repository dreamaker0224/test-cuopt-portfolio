# MAD 優化測試比較報告 - cuOpt vs Gurobi

**測試日期**：2026-03-22 13:51
**測試目的**：比較 cuOpt 與 Gurobi 在 MAD (Mean Absolute Deviation) 投資組合優化的表現

---

## 測試配置

### 共同參數
- **訓練窗口**：60 天（1996-03-15 至 1996-06-10）
- **股票數量**：1,677 支（Russell 3000）
- **最低回報要求**：0.00001
- **時間限制**：60 秒

---

## 測試 1：MILP 版本（有 K_MAX 和 U_MAX 限制）

### 約束條件
- **K_MAX = 50**：最多選 50 支股票（cardinality constraint）
- **L_MIN = 0.01**：最低持倉 1%（buy-in threshold）
- **U_MAX = 0.15**：最高持倉 15%（position limit）
- **Binary 變數**：1,677 個 z[i]（選股決策）
- **總變數**：5,151 個（1,677 integer + 3,474 continuous）

### cuOpt MILP 結果

```
Status: FeasibleFound
Solve Time: 60.11s (達到時間限制)
Objective (MAD): 0.000102
Market Value: 1.000000
Expected Return: 0.001017
Number of Assets: 50/50

MIP Gap: 100.00%  ← 從 console log 解析
Solution Bound: 0.000000
Nodes Explored: 9,722
Simplex Iterations: 708,030
```

**cuOpt Console 輸出**：
```
Solution objective: 0.000102 , relative_mip_gap 1.000000 solution_bound 0.000000
presolve_time 1.070424 total_solve_time 60.216422
nodes 9722 simplex_iterations 708030
```

### Gurobi MILP 結果

```
Status: TIME_LIMIT (with solution)
Solve Time: 60.01s (達到時間限制)
Objective (MAD): 0.000027
Market Value: 1.000000
Expected Return: 0.001081
Number of Assets: 49/50

MIP Gap: 100.00%
Nodes Explored: 24,671
Simplex Iterations: 5,210,867
Solution Count: 10 (持續改進)
```

### MILP 比較總結

| 指標 | cuOpt | Gurobi | 差異 |
|------|-------|--------|------|
| **狀態** | FeasibleFound | TIME_LIMIT | 兩者都找到可行解 |
| **求解時間** | 60.11s | 60.01s | 幾乎相同 |
| **目標值（MAD）** | 0.000102 | 0.000027 | **Gurobi 好 3.8×** |
| **資產數量** | 50/50 | 49/50 | cuOpt 達上限 |
| **節點探索** | 9,722 | 24,671 | Gurobi 2.5× 更多 |
| **Simplex 迭代** | 708,030 | 5,210,867 | Gurobi 7.4× 更多 |
| **MIP Gap** | 100.00% | 100.00% | **兩者相同** |
| **Gap 資訊輸出** | Console log only | Python API | Gurobi 更易訪問 |

**關鍵發現**：
- ✅ cuOpt **有** MIP gap 資訊（在 console log 中）
- ❌ cuOpt 不暴露 gap 為 Python 屬性（需解析 log）
- ⚡ Gurobi 在相同時間內探索更多、解質量更好
- 🎯 兩者 gap 都是 100%（未證明最優性）

---

## 測試 2：Pure LP 版本（移除 K_MAX 和 U_MAX 限制）

### 約束條件
- **無 K_MAX**：無選股數量限制
- **無 U_MAX**：無最高持倉限制（只受 budget = 1 限制）
- **無 Binary 變數**：移除 z[i]
- **總變數**：1,797 個（**全部連續變數**）
- **問題類型**：Pure LP

### cuOpt LP 結果

```
Status: Optimal
Solve Time: 0.12s
Objective (MAD): 0.000000
Market Value: 1.000000
Expected Return: 0.001284
Number of Assets: 58
Max Position: 9.93% (TOL)

Simplex Iterations: 605
Gap: 0.00% (LP proven optimal)
```

**持倉分布**：
- 29 個持倉 > 1%
- 2 個持倉 > 5%
- 分散投資策略

### Gurobi LP 結果

```
Status: Optimal
Solve Time: 0.01s
Objective (MAD): 0.000000
Market Value: 1.000000
Expected Return: 0.000010
Number of Assets: 1
Max Position: 99.74% (UNG)

Simplex Iterations: 138
Gap: 0.00% (LP proven optimal)
```

**持倉分布**：
- 1 個持倉 = 99.74%
- 集中投資策略

### LP 比較總結

| 指標 | cuOpt LP | Gurobi LP | 差異 |
|------|----------|-----------|------|
| **求解時間** | 0.12s | 0.01s | **Gurobi 12× 更快** |
| **目標值（MAD）** | 0.000000 | 0.000000 | **相同（最優）** |
| **資產數量** | 58 | 1 | 不同策略 |
| **Simplex 迭代** | 605 | 138 | Gurobi 4.4× 更少 |
| **Gap** | 0.00% | 0.00% | 兩者都證明最優 |
| **最優解唯一性** | ❌ | ❌ | **多個最優解** |

**關鍵發現**：
- 🎯 MAD = 0 有**多個最優解**（分散 vs 集中）
- ⚡ LP 比 MILP 快 **500×** (0.12s vs 60s)
- 🔍 cuOpt 選擇分散解，Gurobi 選擇集中解
- ✅ 兩者都達到全局最優（LP 保證）

---

## 整體結論

### 1. MIP Gap 資訊

| Solver | Gap 可用性 | 訪問方式 | 易用性 |
|--------|----------|---------|--------|
| **cuOpt** | ✅ 有 | Console log 解析 | ⭐⭐ |
| **Gurobi** | ✅ 有 | Python API (model.MIPGap) | ⭐⭐⭐⭐⭐ |

**建議**：cuOpt 應該將 `relative_mip_gap` 和 `solution_bound` 暴露為 Python 屬性。

### 2. MILP 性能（60秒時間限制）

- **解質量**：Gurobi 勝出（MAD 0.000027 vs 0.000102，好 3.8×）
- **探索效率**：Gurobi 勝出（節點 2.5×，迭代 7.4×）
- **Gap**：兩者都是 100%（未證明最優）
- **結論**：Gurobi 的 MILP solver 更高效

### 3. LP 性能（無限制）

- **速度**：Gurobi 勝出（0.01s vs 0.12s，快 12×）
- **最優性**：兩者都達到全局最優（Gap = 0%）
- **解策略**：不同（cuOpt 分散，Gurobi 集中），都最優
- **結論**：LP 問題極快，Gurobi 稍快但差距不大

### 4. MILP vs LP 對比

| 問題類型 | 變數 | Binary 變數 | cuOpt 時間 | Gurobi 時間 | 加速比 |
|----------|------|------------|-----------|------------|-------|
| **MILP** | 5,151 | 1,677 | 60.11s | 60.01s | 1× |
| **LP** | 1,797 | 0 | 0.12s | 0.01s | **500×** |

**啟示**：Binary 變數（cardinality + buy-in）是計算瓶頸。

### 5. 實務建議

**選擇 cuOpt 當**：
- ❌ 不推薦用於 MILP（解質量較差）
- ✅ 可用於 LP（速度尚可）

**選擇 Gurobi 當**：
- ✅ MILP 優化（更好的解質量和探索效率）
- ✅ LP 優化（最快）
- ✅ 需要 gap 資訊易於訪問

### 6. cuOpt 改進建議

1. **暴露 MIP gap**：將 `relative_mip_gap` 作為 `problem.MIPGap` 屬性
2. **暴露 solution bound**：將 `solution_bound` 作為 `problem.ObjBound` 屬性
3. **提升 MILP 效率**：改進 branch & bound 探索策略
4. **文檔化 gap 訪問**：說明如何從 log 中獲取 gap

---

**報告生成時間**：2026-03-22 13:51
**測試腳本**：
- `test_mad_cuopt_60s_timelimit.py` (MILP)
- `test_mad_gurobi_60s_timelimit.py` (MILP)
- `test_mad_cuopt_60s_no_limits.py` (LP)
- `test_mad_gurobi_60s_no_limits.py` (LP)
