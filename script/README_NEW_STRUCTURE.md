# Script 目錄重組說明

**重組日期：** 2026-03-11 06:52

## 📁 新目錄結構

```
script/
├── vrp/              # 車輛路徑問題 (Vehicle Routing Problem)
│   ├── cuopt/        # cuOpt 實作
│   └── gurobi/       # Gurobi 實作
│
├── omega/            # Omega 投資組合優化問題
│   ├── cuopt/        # cuOpt 實作 (多個版本)
│   └── gurobi/       # Gurobi 實作
│
├── mad/              # MAD (Mean Absolute Deviation) 問題
│   ├── cuopt/        # cuOpt 實作
│   ├── gurobi/       # Gurobi 實作
│   └── pulp/         # PuLP 介面實作
│
├── utils/            # 工具腳本和測試程式
│   ├── batch_run_*.sh    # 批次執行腳本
│   ├── test_*.py         # 測試程式
│   ├── diagnose_*.py     # 診斷工具
│   └── compare_*.py      # 效能比較工具
│
└── lingo/            # LINGO 原始模型（保留）
```

## 📝 檔案分類說明

### VRP (車輛路徑問題)
- **cuopt/**: `vrp_cuopt.py` - 使用 cuOpt 求解 VRP
- **gurobi/**: `vrp_gurobi.py` - 使用 Gurobi 求解 VRP

### Omega (投資組合優化)
- **cuopt/**:
  - `omega_cuopt_parameterized.py` - 參數化版本
  - `omega_cuopt_4threads.py` - 4 執行緒版本
  - `omega_cuopt_debug_trace*.py` - 除錯追蹤版本
  - `omega_cuopt_run_until_crash.py` - 壓力測試版本
  - `omega_cuopt_test*.py` - 測試版本

- **gurobi/**:
  - `omega_gurobi.py` - 標準版本
  - `omega_gurobi_parameterized.py` - 參數化版本

### MAD (平均絕對偏差)
- **cuopt/**: `mad_cuopt_parameterized.py`
- **gurobi/**: `mad_gurobi_parameterized.py`
- **pulp/**: PuLP 介面的各種實作（包含整數規劃版本）

### Utils (工具)
- 批次執行腳本
- 測試和診斷工具
- 效能比較工具
- 環境設定腳本

## ⚠️  重要注意事項

### 背景程式檢查
在清理舊結構前，**務必確認**沒有程式正在執行：

```bash
# 檢查背景程式
ps aux | grep -E "(python|cuopt|gurobi)" | grep -v grep

# 或使用
ps aux | grep omega_cuopt_run_until_crash
```

### 清理舊結構
當確認背景程式已完成後，執行：

```bash
cd /home/justin/lab/lingo-to-cuopt-parser/script
./cleanup_old_structure.sh
```

此腳本會：
1. 檢查背景程式狀態
2. 備份舊結構到 `../archives/`
3. 刪除已移動的舊檔案
4. 保留必要的檔案（如 venv）

### 目前狀態
- ✅ 新結構已建立
- ✅ 所有檔案已複製到新位置
- ⏳ 舊檔案保留中（等待背景程式完成）
- ⏸️  待執行：`cleanup_old_structure.sh`

## 🔄 更新後的執行方式

```bash
# VRP 問題
python script/vrp/cuopt/vrp_cuopt.py
python script/vrp/gurobi/vrp_gurobi.py

# Omega 問題
python script/omega/cuopt/omega_cuopt_parameterized.py
python script/omega/gurobi/omega_gurobi_parameterized.py

# MAD 問題
python script/mad/cuopt/mad_cuopt_parameterized.py
python script/mad/gurobi/mad_gurobi_parameterized.py
python script/mad/pulp/mad_pulp_cuopt.py
```

## 📊 統計資訊

- **VRP**: 2 個實作檔案
- **Omega**: 11 個實作檔案（cuOpt 7 個 + Gurobi 2 個 + 說明文件）
- **MAD**: 9 個實作檔案（包含 PuLP 介面）
- **Utils**: 17 個工具檔案
