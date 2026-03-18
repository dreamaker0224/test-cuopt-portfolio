# Vehicle Routing Problem (VRP) - cuOpt GPU Implementation

## 📋 概述

使用 NVIDIA cuOpt GPU-accelerated routing solver 實作容量限制車輛路徑問題 (CVRP)。

## 🚀 使用方式

### 單一實例執行

```bash
python3 script/cuopt/vrp/vrp_cuopt.py <vrp_file> [num_vehicles] [time_limit]
```

**範例：**

```bash
# 小規模實例（32 個節點，5 輛車，10分鐘）
python3 script/cuopt/vrp/vrp_cuopt.py datasets/vrp/A-n32-k5.vrp 5 600

# 中等規模實例（670 個節點，130 輛車，1小時）
python3 script/cuopt/vrp/vrp_cuopt.py datasets/vrp/X-n670-k130.vrp 130 3600

# 大規模實例（10001 個節點，1570 輛車，2小時）
python3 script/cuopt/vrp/vrp_cuopt.py datasets/vrp/XL-n10001-k1570.vrp 1570 7200
```

### 批次執行所有實例

```bash
./run_vrp_cuopt.sh
```

### 比較 Gurobi vs cuOpt

```bash
python3 compare_vrp_solvers.py datasets/vrp/A-n32-k5.vrp 5 600
```

## 🔧 cuOpt API 架構

### 主要組件

1. **DataModel**: 定義 VRP 問題
   - `add_cost_matrix()`: 距離矩陣
   - `add_capacity_dimension()`: 需求和容量
   - `set_vehicle_locations()`: 車輛起終點

2. **SolverSettings**: 求解器參數
   - `time_limit`: 總時間限制
   - `climber_time_limit`: 局部搜索時間

3. **Solve()**: 求解函數
   - 返回 routing solution 物件

4. **Solution**: 解物件
   - `get_status()`: 求解狀態
   - `get_total_objective()`: 總距離
   - `get_vehicle_count()`: 使用車輛數
   - `get_route()`: 路線詳情（cudf.DataFrame）

### 數據流

```
VRP File (.vrp)
    ↓
VRPParser (重用 Gurobi 的)
    ↓
cuOpt DataModel
    ├─ Cost Matrix (cudf.DataFrame, float32)
    ├─ Capacity Dimension (cudf.Series, int32)
    └─ Vehicle Locations (cudf.Series, int32)
    ↓
routing.Solve(data_model, settings)
    ↓
Solution
    ├─ Routes (truck_id, location sequence)
    ├─ Total Distance
    └─ Vehicle Count
```

## 📊 與 Gurobi 的對比

| 特性 | Gurobi | cuOpt |
|------|--------|-------|
| **演算法** | MILP (MTZ) | Metaheuristics |
| **硬體** | CPU | GPU |
| **最優性** | 可證明 | 啟發式 |
| **建模** | 低階（變量/約束） | 高階（routing API） |
| **小規模** | 精確最優 | 高質量近似 |
| **大規模** | 記憶體爆炸 | 可擴展 |
| **速度** | 慢（指數級） | 快（GPU 並行） |

## ⚙️ 求解器參數調整

### climber_time_limit

控制局部搜索的時間，影響解質量：

```python
# 小實例 (< 100 nodes): 重質量
solver_settings.climber_time_limit = 2.0

# 中實例 (100-500 nodes): 平衡
solver_settings.climber_time_limit = 5.0

# 大實例 (> 500 nodes): 重速度
solver_settings.climber_time_limit = 10.0
```

### time_limit

總求解時間限制：
- 小規模：600s (10 min)
- 中等規模：3600s (1 hr)
- 大規模：7200s (2 hr)

## 📁 輸出格式

### Excel 報告

**Summary 工作表：**
- Instance: 實例名稱
- Solver: cuOpt GPU
- Dimension: 節點數
- Capacity: 車輛容量
- Vehicles_Available: 可用車輛
- Vehicles_Used: 實際使用
- Total_Distance: 總距離
- Total_Demand: 總需求
- Status: SUCCESS/FAILED
- Solve_Time: 求解時間
- Timestamp: 執行時間

**Routes 工作表：**
- Vehicle: 車輛編號
- Route: 節點序列
- Customers: 服務客戶數
- Demand: 總負載
- Capacity_Used_%: 容量使用率
- Distance: 路線距離

## ⚠️ 重要注意

### 1. 數據類型

cuOpt 對數據類型要求嚴格：

```python
# ✅ 正確
distances = distances.astype(np.float32)
demands = cudf.Series(demands, dtype=np.int32)

# ❌ 錯誤
distances = distances.astype(np.float64)  # 應該用 float32
demands = cudf.Series(demands)  # 缺少 dtype
```

### 2. cudf vs pandas

cuOpt 使用 GPU DataFrame (cudf)：

```python
# ✅ 正確
cost_matrix = cudf.DataFrame(distances)

# ❌ 錯誤
cost_matrix = pd.DataFrame(distances)  # pandas 不行
```

cudf 可以與 pandas 互轉：
```python
# pandas -> cudf
cudf_df = cudf.from_pandas(pandas_df)

# cudf -> pandas
pandas_df = cudf_df.to_pandas()
```

### 3. 索引轉換

- **VRPLIB 格式：** 1-indexed (node 1, 2, 3, ...)
- **cuOpt 內部：** 0-indexed (0, 1, 2, ...)

我們的實作會自動處理：
- 讀入：node_id - 1
- 輸出：index + 1

### 4. GPU 記憶體

確保有足夠的 GPU VRAM：
- 小規模 (< 100): < 1 GB
- 中規模 (100-1000): 1-4 GB
- 大規模 (> 1000): 4-16 GB

檢查 GPU 狀態：
```bash
nvidia-smi
```

## 🔍 Debug 技巧

### 1. 檢查 cuOpt 版本

```python
import cuopt
print(cuopt.__version__)
```

### 2. 驗證輸入數據

```python
# 檢查 cost matrix 形狀和類型
print(cost_matrix.shape)
print(cost_matrix.dtype)  # 應該是 float32

# 檢查需求量
print(demands.dtype)  # 應該是 int32
print(demands.sum())  # 總需求
```

### 3. 監控 GPU 使用

```bash
# 持續監控
watch -n 1 nvidia-smi

# 或在另一個終端
nvidia-smi -l 1
```

### 4. 求解狀態碼

```python
status = solution.get_status()
# 0: SUCCESS - 找到解
# 其他: 參考 cuOpt 文檔
```

## 📈 預期性能

基於 RTX 5060 Ti (16GB VRAM)：

| 實例 | Nodes | Gurobi | cuOpt | 加速比 |
|------|-------|--------|-------|--------|
| A-n32-k5 | 32 | < 1 min | < 10s | ~3-5x |
| X-n670-k130 | 670 | Hours | Minutes | ~10-50x |
| XL-n10001-k1570 | 10,001 | Infeasible | Hours | N/A |

**注意：** 實際性能取決於問題結構和參數設定。

## 🛠️ 故障排除

### cudf import 錯誤

```bash
# 安裝 cudf
conda install -c rapidsai -c nvidia cudf
```

### GPU 不可用

```bash
# 檢查 CUDA
nvidia-smi

# 檢查 cuOpt
python3 -c "from cuopt import routing; print('cuOpt OK')"
```

### 記憶體不足

- 減少 `climber_time_limit`
- 降低 `time_limit`
- 使用較小的測試實例

## 📚 參考資源

1. **cuOpt Documentation:**
   - [NVIDIA cuOpt](https://docs.nvidia.com/cuopt/)
   - Routing API Reference

2. **VRPLIB:**
   - [VRP Benchmark Instances](http://vrp.atd-lab.inf.puc-rio.br/)

3. **論文：**
   - cuOpt: GPU-accelerated Vehicle Routing
   - Metaheuristics for VRP

## 🎯 後續擴展

可支援的 VRP 變體：

- ✅ CVRP (已實作)
- [ ] VRPTW (時間窗口)
- [ ] HVRP (多車型)
- [ ] VRPPD (取送貨)
- [ ] MDVRP (多 depot)

cuOpt API 支援這些變體，只需調用相應的方法：
- `set_order_time_windows()` - 時間窗口
- `set_vehicle_types()` - 多車型
- `set_pickup_delivery_pairs()` - 取送貨

---

**狀態：** 實作完成，待測試
**硬體：** RTX 5060 Ti, 16GB VRAM
**CUDA：** 13.1
**cuOpt：** 26.2.0
