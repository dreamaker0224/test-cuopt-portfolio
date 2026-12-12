# NVIDIA cuOpt 實作說明

本目錄包含將 Gurobi Omega Portfolio Optimization 轉換為 NVIDIA cuOpt GPU 加速版本的實作。

## 檔案說明

### 主要檔案
- **`omega_cuopt_parameterized.py`** - cuOpt GPU 版本的 Omega portfolio optimization
- **`batch_run_parallel.sh`** - 並行執行所有視窗的批次腳本
- **`test_cuopt_simple.py`** - 簡單測試腳本，驗證 cuOpt 是否正常運作

### 與 Gurobi 版本的主要差異

| 特性 | Gurobi | cuOpt |
|------|--------|-------|
| **硬體** | CPU（多線程） | GPU 加速 |
| **變數定義** | `model.addVars()` | `problem.addVariable()` (逐一添加) |
| **約束** | `model.addConstr()` | `problem.addConstraint()` |
| **目標函數** | `model.setObjective()` | `problem.setObjective()` |
| **求解** | `model.optimize()` | `problem.solve(settings)` |
| **結果提取** | `var.X` | `var.getValue()` |
| **狀態** | `model.status` | `problem.Status.name` |
| **目標值** | `model.ObjVal` | `problem.ObjValue` |

## 使用方法

### 1. 環境需求

```bash
# 必須有 NVIDIA GPU 和 cuOpt 套件
pip install cuopt
# 或依照 NVIDIA 官方文檔安裝
```

### 2. 快速測試

先執行簡單測試確認 cuOpt 正常運作：

```bash
python3 script/cuopt/test_cuopt_simple.py
```

預期輸出：
```
✓ All tests passed! cuOpt GPU is working correctly.
  You can now run full optimizations with batch_run_parallel.sh
```

### 3. 單一視窗執行

```bash
# 執行 1 天 (7h) 視窗
python3 script/cuopt/omega_cuopt_parameterized.py 1d 7

# 執行 1 週 (35h) 視窗
python3 script/cuopt/omega_cuopt_parameterized.py 1w 35

# 執行 1 月 (140h) 視窗
python3 script/cuopt/omega_cuopt_parameterized.py 1m 140
```

### 4. 並行執行所有視窗

```bash
./script/cuopt/batch_run_parallel.sh
```

這將並行執行 5 個視窗：
- 1d (7h)
- 1w (35h)
- 1m (140h)
- 3m (420h)
- 1y (1680h)

結果儲存在 `results/cuopt/trading_time/`

## 輸出結果

每個視窗會生成一個 Excel 檔案，包含：
- **Summary** - 每期優化摘要（狀態、目標值、持倉數等）
- **Weights** - 每期的投資組合權重
- **Performance** - 效能指標（建模時間、求解時間等）
- **Params** - 參數設定

## API 轉換範例

### Gurobi → cuOpt

#### 1. 創建問題
```python
# Gurobi
model = gp.Model("omega")
model.setParam('Threads', 4)

# cuOpt
problem = Problem("omega")
settings = SolverSettings()
settings.set_parameter("time_limit", 300)
```

#### 2. 添加變數
```python
# Gurobi
x = model.addVars(N, vtype=GRB.CONTINUOUS, lb=0, ub=1, name="x")

# cuOpt
x = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=1, name=f"x_{i}")
     for i in range(N)]
```

#### 3. 添加約束
```python
# Gurobi
model.addConstr(gp.quicksum(x[i] for i in range(N)) == 1, name="budget")

# cuOpt
problem.addConstraint(sum(x[i] for i in range(N)) == 1, name="budget")
```

#### 4. 設定目標
```python
# Gurobi
model.setObjective(gp.quicksum(c[i] * x[i] for i in range(N)), GRB.MAXIMIZE)

# cuOpt
problem.setObjective(sum(c[i] * x[i] for i in range(N)), sense=MAXIMIZE)
```

#### 5. 求解
```python
# Gurobi
model.optimize()

# cuOpt
problem.solve(settings)
```

#### 6. 提取結果
```python
# Gurobi
if model.status == GRB.OPTIMAL:
    x_vals = [x[i].X for i in range(N)]
    obj_val = model.ObjVal

# cuOpt
if problem.Status.name == "Optimal":
    x_vals = [x[i].getValue() for i in range(N)]
    obj_val = problem.ObjValue
```

## 效能比較

執行 `batch_run_parallel.sh` 後，可以比較 Gurobi（CPU）與 cuOpt（GPU）的效能差異：

```bash
# Gurobi 結果
ls -lh results/gurobi/trading_time/

# cuOpt 結果
ls -lh results/cuopt/trading_time/

# 比較求解時間
python3 script/cuopt/compare_performance.py
```

## 注意事項

1. **GPU 記憶體**: 大規模問題可能需要大量 GPU 記憶體
2. **並行執行**: GPU 並行可能比 CPU 並行資源消耗更高
3. **API 差異**: cuOpt 變數需逐一添加，不支援批次 `addVars()`
4. **負數表達式**: cuOpt 不支援 `-expr`，需改寫約束（例如：`ita[t] >= -x + c` → `ita[t] + x >= c`）

## 參考資料

- [cuOpt 官方文檔](https://docs.nvidia.com/cuopt/)
- [cuOpt Python API](https://docs.nvidia.com/cuopt/user-guide/latest/cuopt-python/lp-qp-milp/lp-qp-milp-api.html)
- [cuOpt Examples](https://docs.nvidia.com/cuopt/user-guide/latest/cuopt-python/lp-qp-milp/lp-qp-milp-examples.html)

## 問題排除

### 錯誤：`ModuleNotFoundError: No module named 'cuopt'`
```bash
pip install cuopt
# 或參考 NVIDIA 官方安裝指引
```

### 錯誤：`CUDA not available`
確認：
1. 系統有 NVIDIA GPU
2. 已安裝 CUDA toolkit
3. cuOpt 支援的 GPU 型號

### 錯誤：`'dict' object has no attribute 'settings_dict'`
這是舊版 API 錯誤，已在新版本中修正。確保使用最新的 `omega_cuopt_parameterized.py`。

---

**生成日期**: 2026-03-07
**基於**: Gurobi omega_gurobi_parameterized.py
**GPU 加速**: NVIDIA cuOpt
