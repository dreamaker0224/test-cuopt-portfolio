# cuOpt 多時間窗口測試執行計劃

**生成時間：** 2026-03-12 09:25
**目的：** 與 Gurobi 進行公平比較，測試相同的 5 個時間窗口

---

## 測試窗口總覽

| 窗口 | Period Size | 可執行數量 | 預估時間 | 狀態 | 輸出文件 |
|------|------------|----------|---------|------|---------|
| **1d** | 7 | 5,066 | 2.1 小時 | ✅ 已完成 | `omega_cuopt_1d.xlsx` |
| **1w** | 35 | 5,038 | 2.1 小時 | ⏳ 待執行 | `omega_cuopt_1w.xlsx` |
| **1m** | 140 | 4,933 | 2.0 小時 | ⏳ 待執行 | `omega_cuopt_1m.xlsx` |
| **3m** | 420 | 4,653 | 1.9 小時 | ⏳ 待執行 | `omega_cuopt_3m.xlsx` |
| **1y** | 1,680 | 3,393 | 1.4 小時 | ⏳ 待執行 | `omega_cuopt_1y.xlsx` |

**總預估時間：** 約 9.5 小時（剩餘 7.4 小時）

---

## 已完成結果

### 1d (7h window) - ✅ 完成

- **執行時間：** 2026-03-12 07:14 - 09:22 (128.2 分鐘)
- **成功率：** 100% (5,010 Optimal + 56 FeasibleFound)
- **平均求解時間：** 1.52 秒/period
- **GPU 記憶體：** 穩定（2 MB，無累積）
- **結果：** `results/cuopt/trading_time/omega_cuopt_1d.xlsx`

---

## 執行選項

### 選項 1：序列執行所有剩餘窗口（推薦）

```bash
# 一次執行所有窗口（1w, 1m, 3m, 1y）
nohup python3 run_cuopt_multi_windows.py > cuopt_multi_windows.log 2>&1 &

# 預估：7.4 小時
# 完成時間：約 2026-03-12 16:50
```

**優點：**
- ✅ 自動化，無需干預
- ✅ 序列執行，確保 GPU 不衝突
- ✅ 每個窗口之間有 30 秒冷卻時間

**缺點：**
- ⚠️ 需要連續運行 7.4 小時
- ⚠️ 如果中途失敗，需要手動重啟

### 選項 2：單獨執行每個窗口

```bash
# 執行 1w (35h window)
nohup python3 run_cuopt_multi_windows.py 1 > cuopt_1w.log 2>&1 &

# 執行 1m (140h window)
nohup python3 run_cuopt_multi_windows.py 2 > cuopt_1m.log 2>&1 &

# 執行 3m (420h window)
nohup python3 run_cuopt_multi_windows.py 3 > cuopt_3m.log 2>&1 &

# 執行 1y (1680h window)
nohup python3 run_cuopt_multi_windows.py 4 > cuopt_1y.log 2>&1 &
```

**優點：**
- ✅ 更靈活，可以分批執行
- ✅ 失敗後易於重試

**缺點：**
- ⚠️ 需要手動啟動每個窗口

### 選項 3：先執行關鍵窗口

```bash
# 先執行 1w (最佳平衡點，對應 Gurobi 的 sweet spot)
python3 run_cuopt_multi_windows.py 1

# 再執行 1y (最長窗口，最大挑戰)
python3 run_cuopt_multi_windows.py 4

# 最後執行 1m 和 3m
python3 run_cuopt_multi_windows.py 2
python3 run_cuopt_multi_windows.py 3
```

---

## 預期結果對比 (cuOpt vs Gurobi)

根據 1d 窗口的結果，預測其他窗口的性能：

| 窗口 | cuOpt 預估時間 | Gurobi 實際時間 | cuOpt vs Gurobi |
|------|--------------|----------------|----------------|
| **1d** | 1.52s/period | 0.021s/period | **72× 慢** |
| **1w** | ~1.5-2.0s | 0.053s | **~35× 慢** |
| **1m** | ~1.5-2.5s | 0.234s | **~8× 慢** |
| **3m** | ~2.0-3.0s | 0.560s | **~4× 慢** |
| **1y** | ~2.5-4.0s | 1.869s | **~2× 慢** |

**預測：**
- ✅ cuOpt 在小問題上較慢（GPU 啟動開銷）
- ✅ cuOpt 在大問題上接近 Gurobi（GPU 並行優勢）
- 📊 質量應該相似（都是最優解）

---

## 後續分析報告

完成所有窗口後，將生成：

1. **cuOpt 性能與質量分析報告**
   - 類似 Gurobi 的報告格式
   - 包含所有 5 個窗口的完整分析
   - 計算效率、求解質量、投資組合特徵

2. **cuOpt vs Gurobi 比較報告**
   - 求解時間比較
   - 求解質量比較（目標值、報酬率、分散度）
   - GPU vs CPU 的優劣勢分析
   - 推薦使用場景

---

## 建議執行

**推薦：選項 1（序列執行所有窗口）**

理由：
1. ✅ 最簡單、最自動化
2. ✅ 進程隔離策略已驗證（100% 成功率）
3. ✅ GPU 記憶體管理已解決
4. ✅ 一次完成，方便分析

**執行命令：**

```bash
nohup python3 run_cuopt_multi_windows.py > cuopt_multi_windows.log 2>&1 &

# 監控進度
tail -f cuopt_multi_windows.log

# 或檢查最新結果
ls -lh results/cuopt/trading_time/
```

---

**準備狀態：** ✅ 所有腳本已創建並可執行
