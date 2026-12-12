# VRP Quick Reference

## 快速開始

### 1. 驗證數據
```bash
python3 validate_vrp_data.py
```

### 2. 測試小實例

**Gurobi (CPU):**
```bash
python3 script/gurobi/vrp/vrp_gurobi.py datasets/vrp/A-n32-k5.vrp 5 600
```

**cuOpt (GPU):**
```bash
python3 script/cuopt/vrp/vrp_cuopt.py datasets/vrp/A-n32-k5.vrp 5 600
```

### 3. 比較性能
```bash
python3 compare_vrp_solvers.py datasets/vrp/A-n32-k5.vrp 5 600
```

---

## 檔案位置

| 類型 | 檔案 |
|------|------|
| **數據** | `datasets/vrp/*.vrp` |
| **Gurobi** | `script/gurobi/vrp/vrp_gurobi.py` |
| **cuOpt** | `script/cuopt/vrp/vrp_cuopt.py` |
| **比較** | `compare_vrp_solvers.py` |
| **驗證** | `validate_vrp_data.py` |
| **結果** | `results/gurobi/VRP/`<br>`results/cuopt/VRP/`<br>`results/comparison/VRP/` |
| **文檔** | `docs/VRP_*.md`<br>`script/*/vrp/README.md` |

---

## 測試實例

| 實例 | 節點 | 車輛 | 參數 |
|------|------|------|------|
| A-n32-k5 | 32 | 5 | `5 600` |
| X-n670-k130 | 670 | 130 | `130 3600` |
| XL-n10001-k1570 | 10,001 | 1,570 | `1570 7200` |

---

## 命令參數

```bash
<script> <vrp_file> [num_vehicles] [time_limit]
```

- `vrp_file`: VRP 文件路徑
- `num_vehicles`: 車輛數（可選，默認自動估算）
- `time_limit`: 時間限制（秒，默認 3600）

---

## 批次執行

```bash
# Gurobi 所有實例
./run_vrp_gurobi.sh

# cuOpt 所有實例
./run_vrp_cuopt.sh
```

---

## 檢查環境

### Gurobi
```bash
# 檢查 license
ls gurobi.lic

# 測試
python3 -c "import gurobipy as gp; print('Gurobi OK')"
```

### cuOpt
```bash
# 檢查 GPU
nvidia-smi

# 測試
python3 -c "from cuopt import routing; print('cuOpt OK')"
```

---

## 監控

### CPU 使用（Gurobi）
```bash
# 另開終端
htop
```

### GPU 使用（cuOpt）
```bash
# 另開終端
watch -n 1 nvidia-smi
```

---

## 輸出位置

### Gurobi
```
results/gurobi/VRP/vrp_<instance>_<timestamp>.xlsx
```

### cuOpt
```
results/cuopt/VRP/vrp_cuopt_<instance>_<timestamp>.xlsx
```

### 比較
```
results/comparison/VRP/comparison_<instance>_<timestamp>.xlsx
```

---

## 故障排除

### Gurobi License
```bash
export GRB_LICENSE_FILE="$(pwd)/gurobi.lic"
```

### cudf import error
```bash
conda install -c rapidsai -c nvidia cudf
```

### 記憶體不足
- 使用較小的測試實例
- 降低時間限制
- 減少車輛數量

---

## 下一步

1. ✅ 驗證數據：`python3 validate_vrp_data.py`
2. ✅ 測試小實例（兩個 solver）
3. ✅ 比較結果
4. ⏳ 生成報告
5. ⏳ 測試中等規模實例（可選）

---

**快速幫助：**
```bash
# 顯示使用方式
python3 script/gurobi/vrp/vrp_gurobi.py
python3 script/cuopt/vrp/vrp_cuopt.py
python3 compare_vrp_solvers.py
```
