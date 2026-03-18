# Vehicle Routing Problem (VRP) - Gurobi Implementation

## 📋 概述

實作了經典的容量限制車輛路徑問題 (CVRP) 的 Gurobi MILP solver，使用 Miller-Tucker-Zemlin (MTZ) formulation 來消除子迴路。

## 📊 數據集

三個不同規模的 CVRP 實例（VRPLIB 格式）：

| 實例 | 節點數 | 車輛數 | 容量 | 最優值 | 難度 |
|------|--------|--------|------|--------|------|
| A-n32-k5.vrp | 32 | 5 | 100 | 784 | 小規模 |
| X-n670-k130.vrp | 670 | 130 | - | - | 中等規模 |
| XL-n10001-k1570.vrp | 10,001 | 1,570 | - | - | 大規模 |

數據位置：`datasets/vrp/`

## 🔢 數學模型

### 決策變量

- **x[i,j,k]**: 二元變量，車輛 k 是否從節點 i 行駛到節點 j
- **u[i,k]**: 連續變量，車輛 k 離開節點 i 時的累積負載

### 目標函數

最小化總行駛距離：

```
minimize Σ Σ Σ d[i,j] * x[i,j,k]
         k i j
```

其中 d[i,j] 為節點 i 到 j 的歐幾里得距離。

### 約束條件

1. **客戶訪問約束**：每個客戶必須被恰好一輛車訪問一次
   ```
   Σ Σ x[i,j,k] = 1    ∀ i ∈ Customers
   k j≠i
   ```

2. **流量守恆**：進入節點的車輛必須離開
   ```
   Σ x[i,j,k] = Σ x[j,i,k]    ∀ j, k
   i≠j        i≠j
   ```

3. **Depot 出發**：每輛車最多從 depot 出發一次
   ```
   Σ x[depot,j,k] ≤ 1    ∀ k
   j≠depot
   ```

4. **Depot 返回**：每輛車最多返回 depot 一次
   ```
   Σ x[i,depot,k] ≤ 1    ∀ k
   i≠depot
   ```

5. **MTZ 子迴路消除與容量約束**：
   ```
   u[i,k] + demand[j] ≤ u[j,k] + M(1 - x[i,j,k])    ∀ i,j ∈ Customers, k
   ```
   其中 M = capacity (Big-M)

6. **負載下界**：
   ```
   u[i,k] ≥ demand[i] * Σ x[j,i,k]    ∀ i ∈ Customers, k
                        j≠i
   ```

7. **容量上界**：
   ```
   u[i,k] ≤ capacity    ∀ i ∈ Customers, k
   ```

## 🚀 使用方式

### 單一實例執行

```bash
python3 script/gurobi/vrp/vrp_gurobi.py <vrp_file> [num_vehicles] [time_limit]
```

**參數：**
- `vrp_file`: VRP 數據文件路徑
- `num_vehicles`: 可用車輛數（可選，默認自動估算）
- `time_limit`: 求解時間限制（秒，默認 3600）

**範例：**

```bash
# 小規模實例（32 個節點，5 輛車）
python3 script/gurobi/vrp/vrp_gurobi.py datasets/vrp/A-n32-k5.vrp 5 600

# 中等規模實例（670 個節點，130 輛車）
python3 script/gurobi/vrp/vrp_gurobi.py datasets/vrp/X-n670-k130.vrp 130 3600

# 大規模實例（10001 個節點，1570 輛車）
python3 script/gurobi/vrp/vrp_gurobi.py datasets/vrp/XL-n10001-k1570.vrp 1570 7200
```

### 批次執行所有實例

```bash
./run_vrp_gurobi.sh
```

這會執行所有三個規模的實例，並將結果保存到 `results/gurobi/VRP/`。

## 📁 輸出

### Excel 報告結構

每次執行會生成一個 Excel 文件，包含兩個工作表：

#### 1. Summary（摘要）
- Instance: 實例名稱
- Dimension: 節點數量
- Capacity: 車輛容量
- Vehicles_Available: 可用車輛數
- Vehicles_Used: 實際使用車輛數
- Total_Distance: 總行駛距離
- Total_Demand: 總需求量
- Status: 求解狀態（Optimal/Feasible）
- MIP_Gap: 最優性間隙
- Solve_Time: 求解時間
- Timestamp: 執行時間

#### 2. Routes（路線詳情）
- Vehicle: 車輛編號
- Route: 完整路線（節點序列）
- Customers: 服務客戶數
- Demand: 總負載
- Capacity_Used_%: 容量使用率
- Distance: 路線距離

### 輸出範例

```
Instance: A-n32-k5
Dimension: 32
Vehicles_Available: 5
Vehicles_Used: 5
Total_Distance: 784.23
Status: Optimal

Routes:
Vehicle  1: 1 -> 5 -> 12 -> 9 -> 23 -> 1
            Customers:  4, Demand:   43/100, Distance: 156.45

Vehicle  2: 1 -> 18 -> 32 -> 22 -> 20 -> 1
            Customers:  4, Demand:   64/100, Distance: 187.32
...
```

## ⚙️ 求解器參數

Gurobi 參數設定：

```python
model.setParam('OutputFlag', 1)      # 顯示求解過程
model.setParam('TimeLimit', 3600)    # 時間限制（秒）
model.setParam('MIPGap', 0.01)       # 1% 最優性間隙
model.setParam('Threads', 4)         # 使用 4 個線程
```

## 📈 模型規模

| 實例 | 變量數 | 二元變量 | 連續變量 | 約束數 | 非零元 |
|------|--------|----------|----------|--------|--------|
| A-n32-k5 | ~5K | ~5K | ~155 | ~10K | ~30K |
| X-n670-k130 | ~58M | ~58M | ~87K | ~230M | ~700M |
| XL-n10001-k1570 | ~157B | ~157B | ~15.7M | ~630B | ~1.9T |

**注意：** 大規模實例 (XL-n10001-k1570) 需要大量記憶體（預估 >100GB），可能需要更高效的 formulation 或啟發式方法。

## 🔧 依賴項

```bash
pip install gurobipy pandas openpyxl numpy
```

需要有效的 Gurobi license。

## 📚 參考文獻

1. Miller, C. E., Tucker, A. W., & Zemlin, R. A. (1960). Integer programming formulation of traveling salesman problems. Journal of the ACM, 7(4), 326-329.

2. Dantzig, G. B., & Ramser, J. H. (1959). The truck dispatching problem. Management science, 6(1), 80-91.

3. VRPLIB: http://vrp.atd-lab.inf.puc-rio.br/index.php/en/

## 📝 注意事項

1. **MTZ formulation** 對中大規模問題會產生非常多的變量和約束
2. 可能需要考慮使用：
   - 列生成 (Column Generation)
   - 分支定價 (Branch-and-Price)
   - 啟發式方法 (Metaheuristics)
3. 大規模實例建議使用專門的 VRP solver（如 HGS, LKH）

## 🎯 後續工作

- [ ] 實作 cuOpt VRP solver
- [ ] 比較 Gurobi vs cuOpt 性能
- [ ] 實作時間窗口約束 (VRPTW)
- [ ] 實作多車型 VRP (HVRP)
- [ ] 實作取送貨 VRP (VRPPD)
