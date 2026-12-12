# VRP cuOpt Implementation

**建立時間：** 2026-03-11 06:30 (UTC+8)

## ✅ 已完成

### 1. cuOpt VRP Solver

**檔案：** `script/cuopt/vrp/vrp_cuopt.py`

- ✅ 使用 cuOpt routing API（GPU-accelerated）
- ✅ VRP 文件解析（重用 Gurobi 的 parser）
- ✅ DataModel 建構：
  - `add_cost_matrix()`: 距離矩陣
  - `add_capacity_dimension()`: 需求和容量約束
  - `set_vehicle_locations()`: Depot 設定
- ✅ SolverSettings 配置（依實例規模調整）
- ✅ 路線提取與視覺化
- ✅ Excel 報告生成

### 2. 批次執行腳本

**檔案：** `run_vrp_cuopt.sh`

- ✅ 執行所有三個規模的實例
- ✅ GPU 可用性檢查
- ✅ 自動記錄輸出

### 3. 比較工具

**檔案：** `compare_vrp_solvers.py`

- ✅ 同時執行 Gurobi 和 cuOpt
- ✅ 性能比較（時間、解質量）
- ✅ 加速比計算
- ✅ Excel 比較報告

## 🔧 cuOpt API 使用

### 核心流程

```python
from cuopt import routing
import cudf

# 1. 創建 DataModel
n_locations = 32  # 包含 depot
n_vehicles = 5
data_model = routing.DataModel(n_locations, n_vehicles)

# 2. 添加距離矩陣（需要 cudf.DataFrame）
cost_matrix = cudf.DataFrame(distances.astype(np.float32))
data_model.add_cost_matrix(cost_matrix)

# 3. 添加容量維度
demands = cudf.Series([0, 19, 21, 6, ...], dtype=np.int32)  # depot=0
capacities = cudf.Series([100, 100, 100, 100, 100], dtype=np.int32)
data_model.add_capacity_dimension("demand", demands, capacities)

# 4. 設定求解器
solver_settings = routing.SolverSettings()
solver_settings.time_limit = 600
solver_settings.climber_time_limit = 2.0  # 解質量參數

# 5. 求解
solution = routing.Solve(data_model, solver_settings)

# 6. 獲取結果
status = solution.get_status()  # 0 = SUCCESS
total_cost = solution.get_total_objective()
vehicle_count = solution.get_vehicle_count()
route_df = solution.get_route()  # cudf.DataFrame
```

### 關鍵參數

**SolverSettings:**
- `time_limit`: 總時間限制（秒）
- `climber_time_limit`: 局部搜索時間
  - 小實例 (< 100): 2.0s（重質量）
  - 中實例 (100-500): 5.0s（平衡）
  - 大實例 (> 500): 10.0s（重速度）

## 🚀 使用方式

### 1. 單一實例（cuOpt）

```bash
python3 script/cuopt/vrp/vrp_cuopt.py datasets/vrp/A-n32-k5.vrp 5 600
```

### 2. 批次執行（cuOpt）

```bash
./run_vrp_cuopt.sh
```

### 3. 比較 Gurobi vs cuOpt

```bash
# 小規模實例
python3 compare_vrp_solvers.py datasets/vrp/A-n32-k5.vrp 5 600

# 中等規模實例
python3 compare_vrp_solvers.py datasets/vrp/X-n670-k130.vrp 130 3600
```

## 📊 cuOpt vs Gurobi 差異

| 特性 | Gurobi (CPU) | cuOpt (GPU) |
|------|--------------|-------------|
| **求解器類型** | MILP (MTZ formulation) | 專用 routing solver |
| **硬體** | CPU multi-threading | GPU parallel |
| **建模方式** | 手動定義變量和約束 | 高階 routing API |
| **記憶體** | 大（O(n²k)）| 優化的內部表示 |
| **小規模 (< 100)** | 精確最優解 | 高質量啟發式 |
| **中規模 (100-1000)** | 慢，記憶體大 | 快速，GPU 加速 |
| **大規模 (> 1000)** | 不可行 | 可行（專門優化） |

### 優勢對比

**Gurobi 優勢：**
- ✅ 可證明的最優解（對小實例）
- ✅ MIP gap 追蹤
- ✅ 通用 MILP solver（可處理各種約束）

**cuOpt 優勢：**
- ⚡ GPU 加速（大規模問題）
- 🚀 專門為 VRP 優化的演算法
- 💾 更低的記憶體需求
- 📈 更好的可擴展性

## 📁 輸出格式

### cuOpt 輸出 Excel

**Summary 工作表：**
- Instance, Solver: cuOpt GPU
- Dimension, Capacity, Vehicles
- Total_Distance, Vehicles_Used
- Status: SUCCESS
- Solve_Time

**Routes 工作表：**
- Vehicle, Route, Customers
- Demand, Capacity_Used_%
- Distance

### 比較報告 Excel

**Summary 工作表：**
- Instance 資訊
- Gurobi_Time, Gurobi_Distance
- cuOpt_Time, cuOpt_Distance
- Speedup (倍數)

**Comparison 工作表：**
- 並排比較兩個 solver 的結果

## 🎯 預期效能

根據 VRP 問題特性和硬體配置：

| 規模 | Nodes | Gurobi 時間 | cuOpt 時間 | 預期加速比 |
|------|-------|-------------|------------|-----------|
| 小 | 32 | < 1 min | < 10s | 3-5x |
| 中 | 670 | Hours | Minutes | 10-50x |
| 大 | 10,001 | Infeasible | Hours | N/A |

**注意：** 實際性能取決於：
- GPU 型號（RTX 5060 Ti）
- 問題結構（集中度、需求分佈）
- 時間限制設定

## ⚠️ 重要注意事項

### 1. cudf vs pandas

cuOpt 使用 `cudf` (GPU DataFrame) 而非 `pandas`：
```python
# 正確
cost_matrix = cudf.DataFrame(distances)

# 錯誤
cost_matrix = pd.DataFrame(distances)
```

### 2. 數據類型

cuOpt 對數據類型嚴格：
```python
# 距離矩陣：float32
distances.astype(np.float32)

# 需求和容量：int32
cudf.Series(demands, dtype=np.int32)
```

### 3. 索引系統

- **cuOpt 內部：** 0-indexed
- **我們的系統：** 1-indexed（VRPLIB 格式）
- **需要轉換：** 讀取時 -1，輸出時 +1

### 4. Depot 處理

cuOpt 默認使用索引 0 作為 depot。如果 depot 不是節點 1，需要使用：
```python
data_model.set_vehicle_locations(starts, ends)
```

## 🔄 與 Gurobi 的整合

兩個實作共享：
- ✅ VRP 文件解析器 (`VRPParser`)
- ✅ 數據結構（coordinates, demands, distances）
- ✅ 輸出格式（Excel 報告結構）
- ✅ 比較工具可同時調用兩個 solver

## 📚 參考

1. **cuOpt Documentation:**
   - Routing API: `cuopt.routing`
   - DataModel, SolverSettings, Solve

2. **VRP 演算法：**
   - cuOpt 內部使用多種啟發式方法
   - Clarke-Wright, Sweep, 2-opt, 3-opt
   - GPU 並行化的局部搜索

3. **性能優化：**
   - `climber_time_limit`: 控制解質量
   - 自適應鄰域搜索
   - GPU 記憶體管理

## 🎯 後續工作

- [ ] 執行小規模測試
- [ ] 執行中等規模測試
- [ ] 生成性能比較報告
- [ ] GPU 使用率監控
- [ ] 擴展到其他 VRP 變體：
  - [ ] 時間窗口 (VRPTW)
  - [ ] 多車型 (HVRP)
  - [ ] 取送貨 (VRPPD)

---

**狀態：** 🟢 cuOpt 實作完成，未執行測試
**GPU：** RTX 5060 Ti (16GB VRAM)
**下一步：** 執行小規模實例測試，驗證功能正確性
