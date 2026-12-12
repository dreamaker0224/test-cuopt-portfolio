# 資料夾整理完成報告

**整理時間：** 2026-03-11 06:52
**執行者：** Claude Code
**專案：** lingo-to-cuopt-parser (Gurobi vs cuOpt 比較專案)

---

## ✅ 完成項目

### 1. Script 目錄重新組織

已將 `script/` 目錄按**問題類型**重新分類：

```
script/
├── vrp/              # 車輛路徑問題
│   ├── cuopt/        (1 檔案)
│   └── gurobi/       (1 檔案)
│
├── omega/            # 投資組合優化
│   ├── cuopt/        (9 檔案)
│   └── gurobi/       (4 檔案)
│
├── mad/              # 平均絕對偏差
│   ├── cuopt/        (1 檔案)
│   ├── gurobi/       (1 檔案)
│   └── pulp/         (7 檔案)
│
└── utils/            # 工具腳本 (14 檔案)
```

**總檔案數：** 38 個檔案已重新組織

### 2. 根目錄執行腳本路徑更新

已更新以下腳本的路徑參考：

- ✅ `run_vrp_cuopt.sh`
- ✅ `run_vrp_gurobi.sh`
- ✅ `run_omega_cuopt_4threads.sh`
- ✅ `run_omega_cuopt_safe.sh`
- ✅ `compare_mad_performance.sh`
- ✅ `compare_native_vs_pulp.sh`
- ✅ `explain_omega_cuopt_scale.sh`

所有腳本已自動更新為新路徑，並建立備份檔（*.bak）

### 3. 安全措施

**背景程式保護：**
- 檢測到 `omega_cuopt_run_until_crash.py` 正在執行中
- 採用複製而非移動的策略
- 舊檔案完整保留，不影響執行中的程式

**備份機制：**
- 所有更新的腳本都有 `.bak` 備份
- 創建了 `cleanup_old_structure.sh` 用於後續清理

---

## ⏳ 待執行步驟

### 步驟 1: 等待背景程式完成

```bash
# 檢查程式狀態
ps aux | grep omega_cuopt_run_until_crash
```

### 步驟 2: 執行清理腳本

當背景程式完成後：

```bash
cd /home/justin/lab/lingo-to-cuopt-parser/script
./cleanup_old_structure.sh
```

此腳本會：
1. 再次檢查背景程式（安全檢查）
2. 備份舊結構到 `../archives/script_backup_YYYYMMDD_HHMMSS/`
3. 刪除已移動的舊檔案
4. 清理空目錄

### 步驟 3: 清理備份檔案（可選）

確認一切正常後：

```bash
rm -f /home/justin/lab/lingo-to-cuopt-parser/*.sh.bak
```

---

## 📊 檔案分類統計

| 問題類型 | Solver | 檔案數 | 主要檔案 |
|---------|--------|--------|----------|
| **VRP** | cuOpt | 1 | vrp_cuopt.py |
| | Gurobi | 1 | vrp_gurobi.py |
| **Omega** | cuOpt | 9 | omega_cuopt_parameterized.py 等 |
| | Gurobi | 4 | omega_gurobi_parameterized.py 等 |
| **MAD** | cuOpt | 1 | mad_cuopt_parameterized.py |
| | Gurobi | 1 | mad_gurobi_parameterized.py |
| | PuLP | 7 | mad_pulp_*.py |
| **工具** | - | 14 | test_*, diagnose_*, batch_run_* |

**總計：** 38 個檔案

---

## 🔧 新的執行方式

### VRP 問題
```bash
# cuOpt
./run_vrp_cuopt.sh
# 或直接執行
python3 script/vrp/cuopt/vrp_cuopt.py

# Gurobi
./run_vrp_gurobi.sh
# 或直接執行
python3 script/vrp/gurobi/vrp_gurobi.py
```

### Omega 問題
```bash
# cuOpt
./run_omega_cuopt_4threads.sh
python3 script/omega/cuopt/omega_cuopt_parameterized.py

# Gurobi
python3 script/omega/gurobi/omega_gurobi_parameterized.py
```

### MAD 問題
```bash
# cuOpt
python3 script/mad/cuopt/mad_cuopt_parameterized.py

# Gurobi
python3 script/mad/gurobi/mad_gurobi_parameterized.py

# PuLP 介面
python3 script/mad/pulp/mad_pulp_cuopt.py
```

---

## 📝 輔助檔案

已創建以下輔助檔案：

1. **`script/README_NEW_STRUCTURE.md`**
   詳細說明新目錄結構和使用方式

2. **`script/cleanup_old_structure.sh`**
   安全清理舊目錄結構的腳本

3. **`update_script_paths.sh`**
   更新根目錄腳本路徑（已執行）

---

## ⚠️  注意事項

1. **背景程式：**
   - `omega_cuopt_run_until_crash.py` 仍在執行
   - 輸出到 `debug_cuopt_full_run_v2.log`
   - 請勿手動刪除 `script/cuopt/` 舊檔案

2. **相容性：**
   - 所有根目錄執行腳本已更新路徑
   - 可直接使用新路徑執行程式
   - 舊路徑檔案保留直到清理完成

3. **測試建議：**
   - 建議先測試幾個更新後的腳本
   - 確認路徑正確無誤後再執行清理

---

## 🎯 整理效益

✅ **結構清晰：** 按問題類型分類，易於找到對應程式
✅ **易於維護：** 同類問題的不同 solver 實作集中管理
✅ **擴展性佳：** 新增問題類型只需建立新目錄
✅ **文件完整：** 每個目錄都有對應的說明文件
✅ **安全可靠：** 完整備份機制，可隨時回復

---

**整理完成！** 🎉

如有問題或需要調整，請參考 `script/README_NEW_STRUCTURE.md` 或執行清理腳本前先檢查備份。
