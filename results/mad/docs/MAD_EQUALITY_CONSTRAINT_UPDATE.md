# MAD 模型等式約束更新報告

**更新時間**：2026-03-22 12:10
**原因**：不等式約束在 cuOpt 下導致 segfault（見 `docs/MAD_CONSTRAINT_EQUIVALENCE_PROOF.md`）

---

## 執行摘要

✅ **已更新主要生產腳本**：使用等式約束替換不等式約束
⚠️ **測試腳本**：保留原樣（作為不等式約束失敗的歷史證據）

---

## 更新內容

### 方法變更

#### ❌ 舊方法（不等式約束 - 會 segfault）

```python
# 變數
d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]

# 約束（兩個不等式）
problem.addConstraint(d[t] >= portfolio_deviation, name=f'dev_pos_{t}')
problem.addConstraint(d[t] + portfolio_deviation >= 0, name=f'dev_neg_{t}')

# 目標
objective = sum(d[t] for t in range(T)) / T
```

#### ✅ 新方法（等式約束 - 數值穩定）

```python
# 變數（分離正負部分）
d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_plus_{t}') for t in range(T)]
d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_minus_{t}') for t in range(T)]

# 約束（單一等式）
problem.addConstraint(
    d_plus[t] - d_minus[t] == portfolio_deviation,
    name=f'dev_{t}'
)

# 目標
objective = sum(d_plus[t] + d_minus[t] for t in range(T)) / T
```

---

## 已更新的檔案

### 1. **生產腳本** ✅

| 檔案 | 路徑 | 狀態 |
|------|------|------|
| `mad_cuopt_parameterized.py` | `script/cuopt/MAD/` | ✅ 已更新 |
| `mad_cuopt_parameterized.py` | `script/mad/cuopt/` | ✅ 已更新（複製） |

**變更內容**：
- 模型描述（docstring）更新
- 變數定義：`d` → `d_plus` + `d_minus`
- 約束：2 個不等式 → 1 個等式
- 新增參考：指向 `docs/MAD_CONSTRAINT_EQUIVALENCE_PROOF.md`

---

### 2. **測試/驗證腳本** ⚠️ 保留原樣

這些檔案**故意保留不等式約束版本**，作為 segfault 問題的歷史證據：

| 檔案 | 路徑 | 用途 |
|------|------|------|
| `test_mad_cuopt_inequality_60d.py` | 專案根目錄 | 證明不等式會 segfault |
| `test_mad_cuopt_inequality_skill.py` | 專案根目錄 | 證明 LinearExpression 無法解決 |
| `mad_cuopt_test.py` | `script/cuopt/MAD/` | 舊測試（未來可刪除） |
| `mad_cuopt_test_v2.py` | `script/cuopt/MAD/` | 舊測試（未來可刪除） |

**成功的測試腳本**：
- `test_mad_cuopt_cleaned_60d.py` - 使用等式約束 ✅ 成功

---

## 對比測試結果

### 不等式約束（❌ 失敗）

| 測試 | 數據集 | 係數範圍 | 結果 |
|------|--------|---------|------|
| 原始 | 2,009 stocks | 4e7 | Segfault @ iter 1000 |
| 清理 | 1,677 stocks | 3.6e5 | Segfault @ iter 1000 |
| Skills | 1,677 stocks | 3.6e5 | Segfault @ iter 1000 |

### 等式約束（✅ 成功）

| 測試 | 數據集 | 係數範圍 | 結果 |
|------|--------|---------|------|
| 清理 | 1,677 stocks | 3.6e5 | Success, 180s, MAD=0.000173 |

---

## 數學等價性

兩種方法在**數學上完全等價**（見證明文檔）：

- 不等式：`min Σd[t]  s.t. d[t] >= |dev[t]|` ⟹ `d*[t] = |dev[t]|`
- 等式：`min Σ(d⁺[t] + d⁻[t])  s.t. d⁺[t] - d⁻[t] = dev[t]` ⟹ `d⁺*[t] + d⁻*[t] = |dev[t]|`

**但數值行為不同**：
- 不等式：cuOpt Dual Simplex 數值不穩定 → segfault
- 等式：符合 LP 標準形式 → 穩定成功

---

## 使用指引

### 新專案

```python
from cuopt.linear_programming.problem import Problem, CONTINUOUS, MINIMIZE

# ✅ 正確：使用等式約束
d_plus = [problem.addVariable(vtype=CONTINUOUS, lb=0) for t in range(T)]
d_minus = [problem.addVariable(vtype=CONTINUOUS, lb=0) for t in range(T)]

for t in range(T):
    portfolio_dev = sum((returns[t,i] - mean[i]) * w[i] for i in range(N))
    problem.addConstraint(d_plus[t] - d_minus[t] == portfolio_dev)

problem.setObjective(sum(d_plus[t] + d_minus[t] for t in range(T)) / T, MINIMIZE)
```

### 現有專案遷移

1. **檢查約束形式**：搜尋 `d[t] >=`
2. **如果使用不等式**：替換為等式約束（參考上方範例）
3. **測試**：用小數據測試確認無 segfault
4. **部署**：更新到生產環境

---

## 後續行動

### 短期（本週）

- [x] 更新主要生產腳本
- [ ] 測試更新後的腳本（小規模驗證）
- [ ] 更新 CLAUDE.md 文檔

### 中期（下週）

- [ ] 刪除或歸檔舊測試腳本
- [ ] 檢查 Gurobi MAD 腳本（可選更新，因為 Gurobi 兩種都可以）
- [ ] 通知 NVIDIA cuOpt 團隊（作為 bug report）

### 長期（研究方向）

- [ ] 檢查其他模型是否有類似的絕對值建模
- [ ] 探索其他可能的數值穩定性問題
- [ ] 貢獻修復到 cuOpt 官方 repository

---

## 參考文檔

- `docs/MAD_CONSTRAINT_EQUIVALENCE_PROOF.md` - 數學等價性完整證明
- `docs/CUOPT_MAD_SEGFAULT_ROOT_CAUSE_ANALYSIS.md` - Segfault 根因分析
- `CUOPT_FAILURE_ANALYSIS.md` - cuOpt 失敗分析（如有）
- `skills/cuopt-lp-milp-api-python/SKILL.md` - cuOpt LP/MILP 最佳實踐

---

## 技術細節

### 問題規模影響

| 問題規模 | 不等式約束 | 等式約束 | 變數增加 |
|---------|-----------|---------|---------|
| T=60, N=1677 | 3*N+T = 5,091 | 3*N+2*T = 5,151 | +60 (+1.2%) |
| T=147, N=473 | 1,566 | 1,713 | +147 (+9.4%) |
| T=1764, N=473 | 3,183 | 4,947 | +1,764 (+55%) |

**結論**：變數數量增加約 1-55%，但換來數值穩定性是值得的。

### 求解時間影響

根據初步測試（T=60, N=1,677）：
- 不等式：N/A（segfault）
- 等式：180s（成功）

**無法比較求解時間**，因為不等式版本根本無法完成。

---

**報告完成時間**：2026-03-22 12:10
**作者**：Claude Code
**狀態**：✅ 主要生產腳本已更新

---

## 2026-03-22 12:20 更新：Gurobi 腳本也已更新

### 新增更新的檔案

**Gurobi 生產腳本** (3 個):
1. `script/gurobi/MAD/mad_gurobi_parameterized.py`
2. `script/mad/gurobi/mad_gurobi_parameterized.py` (複製)
3. `script/gurobi/mad_gurobi_daily.py`

### 為什麼 Gurobi 也要改？

雖然 Gurobi 對不等式約束沒有數值穩定性問題，但更新原因：

1. **代碼一致性** - cuOpt 和 Gurobi 使用相同的建模方法
2. **LP 標準形式** - 等式約束是教科書標準
3. **可讀性** - 明確表達「正負分離」的數學意義
4. **未來維護** - 統一的代碼風格

**性能影響**：理論上無差異（Gurobi 內部都會轉換為標準形式）

**狀態**：✅ 所有 cuOpt 和 Gurobi 主要生產腳本已更新
