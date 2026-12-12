# 專案目錄整理總結報告

**整理時間：** 2026-03-11 07:03
**專案：** lingo-to-cuopt-parser (Gurobi vs cuOpt 比較)

---

## 📋 整理概覽

本次整理將專案的 `script/` 和 `results/` 目錄按照**問題類型**重新組織，建立清晰一致的目錄結構。

---

## ✅ 完成的工作

### 1. Script 目錄重組

**原結構：** 按求解器分類 (cuopt/, gurobi/, pulp/)
**新結構：** 按問題類型分類

```
script/
├── vrp/              # 車輛路徑問題
│   ├── cuopt/        (1 檔案)
│   └── gurobi/       (1 檔案)
├── omega/            # 投資組合優化
│   ├── cuopt/        (9 檔案)
│   └── gurobi/       (4 檔案)
├── mad/              # 平均絕對偏差
│   ├── cuopt/        (1 檔案)
│   ├── gurobi/       (1 檔案)
│   └── pulp/         (7 檔案)
└── utils/            # 工具腳本 (14 檔案)
```

**總計：** 38 個檔案已重新組織

### 2. Results 目錄重組

**原結構：** 按求解器分類 (cuopt/, gurobi/, pulp/)
**新結構：** 對應 script/ 的問題類型結構

```
results/
├── vrp/              # VRP 結果
│   ├── cuopt/        (0 檔案 - 待實驗)
│   └── gurobi/       (0 檔案 - 待實驗)
├── omega/            # Omega 結果
│   ├── cuopt/        (6 檔案)
│   └── gurobi/       (27 檔案)
├── mad/              # MAD 結果
│   ├── cuopt/        (0 檔案)
│   ├── gurobi/       (1 檔案)
│   └── pulp/         (1 檔案)
└── utils/            # 測試工具 (2 檔案)
```

**總計：** 37 個結果檔案已重新組織

### 3. 根目錄執行腳本更新

已更新 7 個執行腳本的路徑參考：
- ✅ `run_vrp_cuopt.sh`
- ✅ `run_vrp_gurobi.sh`
- ✅ `run_omega_cuopt_4threads.sh`
- ✅ `run_omega_cuopt_safe.sh`
- ✅ `compare_mad_performance.sh`
- ✅ `compare_native_vs_pulp.sh`
- ✅ `explain_omega_cuopt_scale.sh`

所有腳本路徑已自動更新並備份 (*.bak)

### 4. 文件建立

**Script 相關：**
- `script/README_NEW_STRUCTURE.md` - 新結構詳細說明
- `script/cleanup_old_structure.sh` - 清理腳本

**Results 相關：**
- `results/README.md` - 結果目錄說明（已更新）
- `results/README_old.md` - 舊版備份
- `results/cleanup_old_structure.sh` - 清理腳本

**報告文件：**
- `docs/SCRIPT_REORGANIZATION_REPORT.md` - Script 整理報告
- `docs/RESULTS_REORGANIZATION_REPORT.md` - Results 整理報告
- `docs/DIRECTORY_REORGANIZATION_SUMMARY.md` - 本總結報告

---

## 📊 統計資訊

### 檔案分布

| 分類 | Script 檔案 | Results 檔案 | 總計 |
|-----|-----------|-------------|------|
| **VRP** | 2 | 0 | 2 |
| **Omega** | 13 | 33 | 46 |
| **MAD** | 9 | 2 | 11 |
| **工具/測試** | 14 | 2 | 16 |
| **總計** | 38 | 37 | 75 |

### 求解器分布

| 求解器 | Script 檔案 | Results 檔案 |
|-------|-----------|-------------|
| **cuOpt** | 11 | 6 |
| **Gurobi** | 6 | 28 |
| **PuLP** | 7 | 1 |
| **工具** | 14 | 2 |

---

## 🎯 整理效益

### 1. 結構清晰
- ✅ 按問題類型分類，直觀易懂
- ✅ Script 和 Results 結構一致
- ✅ 便於快速找到對應檔案

### 2. 易於維護
- ✅ 同問題的不同 solver 集中管理
- ✅ 新增問題類型只需建立新目錄
- ✅ 文件組織符合邏輯

### 3. 擴展性強
- ✅ VRP 目錄已預留
- ✅ 支援新增其他問題類型
- ✅ 支援新增其他求解器

### 4. 安全可靠
- ✅ 採用複製策略，舊檔案保留
- ✅ 不影響執行中的背景程式
- ✅ 完整備份機制

---

## ⚠️ 重要：背景程式保護

### 當前狀態
偵測到背景程式正在執行：
```
python3 script/cuopt/omega_cuopt_run_until_crash.py
```

### 安全措施
- ✅ 所有檔案採用**複製**而非移動
- ✅ 舊目錄結構完整保留
- ✅ 不影響正在執行的程式

---

## 📝 待執行步驟

### 步驟 1: 等待背景程式完成

```bash
# 檢查程式狀態
ps aux | grep omega_cuopt_run_until_crash
```

### 步驟 2: 清理 Script 舊結構

```bash
cd /home/justin/lab/lingo-to-cuopt-parser/script
./cleanup_old_structure.sh
```

### 步驟 3: 清理 Results 舊結構

```bash
cd /home/justin/lab/lingo-to-cuopt-parser/results
./cleanup_old_structure.sh
```

### 步驟 4: 清理備份檔案（可選）

```bash
cd /home/justin/lab/lingo-to-cuopt-parser
rm -f *.sh.bak
```

---

## 📚 目錄對應關係

| 問題類型 | Script 路徑 | Results 路徑 | 執行腳本 |
|---------|------------|-------------|---------|
| **VRP** | `script/vrp/cuopt/` | `results/vrp/cuopt/` | `run_vrp_cuopt.sh` |
| | `script/vrp/gurobi/` | `results/vrp/gurobi/` | `run_vrp_gurobi.sh` |
| **Omega** | `script/omega/cuopt/` | `results/omega/cuopt/` | `run_omega_cuopt_*.sh` |
| | `script/omega/gurobi/` | `results/omega/gurobi/` | - |
| **MAD** | `script/mad/cuopt/` | `results/mad/cuopt/` | `compare_mad_*.sh` |
| | `script/mad/gurobi/` | `results/mad/gurobi/` | - |
| | `script/mad/pulp/` | `results/mad/pulp/` | `compare_pulp_*.sh` |

---

## 🔗 參考文件

### 詳細說明
- `script/README_NEW_STRUCTURE.md` - Script 目錄結構說明
- `results/README.md` - Results 目錄結構說明

### 整理報告
- `docs/SCRIPT_REORGANIZATION_REPORT.md` - Script 整理詳細報告
- `docs/RESULTS_REORGANIZATION_REPORT.md` - Results 整理詳細報告

### 清理腳本
- `script/cleanup_old_structure.sh` - 清理 Script 舊結構
- `results/cleanup_old_structure.sh` - 清理 Results 舊結構

---

## 💡 使用建議

### 執行實驗

```bash
# VRP 問題
./run_vrp_cuopt.sh          # 使用 cuOpt 求解
./run_vrp_gurobi.sh         # 使用 Gurobi 求解

# Omega 問題
./run_omega_cuopt_4threads.sh   # cuOpt 4 執行緒版本
python3 script/omega/gurobi/omega_gurobi_parameterized.py

# MAD 問題
./compare_mad_performance.sh    # 比較 Gurobi vs cuOpt
python3 script/mad/pulp/mad_pulp_cuopt.py
```

### 查看結果

```bash
# 查看所有 Omega Gurobi 結果
ls -lh results/omega/gurobi/

# 查看特定時間窗口的結果
cat results/omega/gurobi/trading_time/1d_execution.log

# 比較不同 solver 的結果
diff results/omega/gurobi/trading_time/1d_execution.log \
     results/omega/cuopt/trading_time/1d_execution.log
```

---

## ✨ 整理完成！

**Script 目錄：** 38 個檔案已重新組織 ✓
**Results 目錄：** 37 個檔案已重新組織 ✓
**執行腳本：** 7 個腳本路徑已更新 ✓
**說明文件：** 完整文件已建立 ✓

等背景程式完成後，執行清理腳本即可完成最終清理。

---

**整理日期：** 2026-03-11 07:03
**狀態：** 整理完成，待清理舊結構
