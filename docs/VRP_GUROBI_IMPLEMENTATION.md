# VRP (Vehicle Routing Problem) Gurobi Implementation

**建立時間：** 2026-03-11 06:00 (UTC+8)

## ✅ 已完成

### 1. 核心程式

**檔案：** `script/gurobi/vrp/vrp_gurobi.py`

- ✅ VRP 文件解析器 (`VRPParser`)
  - 支援 VRPLIB 標準格式
  - 解析節點坐標、需求量、容量等
  - 計算歐幾里得距離矩陣

- ✅ Gurobi MILP Solver (`VRPSolver`)
  - 使用 MTZ (Miller-Tucker-Zemlin) formulation
  - 決策變量：
    - `x[i,j,k]`: 路徑選擇（二元變量）
    - `u[i,k]`: 累積負載（連續變量）
  - 完整的約束實作：
    - 客戶訪問約束
    - 流量守恆
    - Depot 出發/返回
    - MTZ 子迴路消除
    - 容量約束
  - 自動車輛數量估算
  - 路線提取與視覺化
  - Excel 報告生成

### 2. 數據集

**位置：** `datasets/vrp/`

| 檔案 | 規模 | 節點數 | 車輛數 | 容量 | 最優值 |
|------|------|--------|--------|------|--------|
| A-n32-k5.vrp | 小 | 32 | 5 | 100 | 784 |
| X-n670-k130.vrp | 中 | 670 | 130 | 129 | - |
| XL-n10001-k1570.vrp | 大 | 10,001 | 1,570 | - | - |

### 3. 執行腳本

**檔案：** `run_vrp_gurobi.sh`

- ✅ 批次執行所有三個規模的實例
- ✅ 自動設定時間限制和車輛數
- ✅ 生成執行日誌

### 4. 驗證工具

**檔案：** `validate_vrp_data.py`

- ✅ 驗證數據文件格式
- ✅ 計算模型規模估算
- ✅ 記憶體需求估算
- ✅ 提供最佳化建議

### 5. 文檔

**檔案：** `script/gurobi/vrp/README.md`

- ✅ 數學模型說明
- ✅ 使用範例
- ✅ 輸出格式說明
- ✅ 效能分析

## 📊 模型規模分析

### 小規模 (A-n32-k5)
- 變量：~5,000 (二元) + ~155 (連續)
- 約束：~10,000
- 預估求解時間：< 1 分鐘
- 記憶體：< 100 MB

### 中等規模 (X-n670-k130)
- 變量：~58M (二元) + ~87K (連續)
- 約束：~230M
- 預估求解時間：數小時
- 記憶體：~2-5 GB

### 大規模 (XL-n10001-k1570)
- 變量：~157B (二元) + ~15.7M (連續)
- 約束：~630B
- 預估求解時間：不可行（MTZ formulation）
- 記憶體：> 100 GB

**⚠️ 重要注意：**
- MTZ formulation 對大規模問題不適用
- 需要考慮更高效的方法（列生成、啟發式）

## 🚀 使用方式

### 驗證數據（不執行求解）

```bash
python3 validate_vrp_data.py
```

### 執行單一實例

```bash
# 小規模
python3 script/gurobi/vrp/vrp_gurobi.py datasets/vrp/A-n32-k5.vrp 5 600

# 中等規模（需要較長時間）
python3 script/gurobi/vrp/vrp_gurobi.py datasets/vrp/X-n670-k130.vrp 130 3600
```

### 批次執行

```bash
./run_vrp_gurobi.sh
```

## 📁 輸出結果

結果保存在：`results/gurobi/VRP/`

每個實例生成一個 Excel 文件，包含：
- **Summary 工作表：** 整體統計資訊
- **Routes 工作表：** 詳細路線資訊

## ⚙️ Gurobi 參數

```python
TimeLimit: 600-7200 秒（依規模）
MIPGap: 0.01 (1%)
Threads: 4
```

## 🔄 後續工作

### 待完成：
- [ ] 實作 cuOpt VRP solver
- [ ] Gurobi vs cuOpt 性能比較
- [ ] 處理大規模實例的改進方法
  - [ ] 列生成 (Column Generation)
  - [ ] 分支定價 (Branch-and-Price)
  - [ ] 啟發式方法集成

### 可能的擴展：
- [ ] 時間窗口約束 (VRPTW)
- [ ] 多車型 (Heterogeneous Fleet)
- [ ] 取送貨 (Pickup and Delivery)
- [ ] 動態路徑規劃

## 📝 技術細節

### MTZ Formulation 優缺點

**優點：**
- 易於實作
- 單一整數線性規劃模型
- 適合小規模問題

**缺點：**
- O(n²k) 個變量和約束
- LP relaxation 較弱
- 大規模問題記憶體需求過高

### 建議的改進方向

1. **對於中等規模 (100-1000 節點)：**
   - 使用更緊的 formulation (如 two-commodity flow)
   - 加入有效不等式 (Valid Inequalities)
   - 使用分支切割 (Branch-and-Cut)

2. **對於大規模 (>1000 節點)：**
   - 列生成 (Column Generation)
   - 啟發式方法 (LKH, Genetic Algorithm)
   - 混合方法 (Matheuristics)

## 🎯 專案目標

**主要目的：**
比較 CPU-based (Gurobi) vs GPU-based (cuOpt) MILP solvers 在 VRP 問題上的表現。

**評估指標：**
- 求解時間
- 解的質量（與最優解的差距）
- 記憶體使用
- 可擴展性

---

**狀態：** 🟢 Gurobi 實作完成，未執行測試
**下一步：** 實作 cuOpt VRP solver
