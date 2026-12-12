# CVaR Portfolio Optimization - 主程式說明

**日期**: 2026-03-23
**版本**: Production

---

## 主要程式位置

### script/cvar/

**用途**: 生產環境使用，支援滑動窗口 rebalancing

#### 1. cuOpt GPU 版本
```bash
# 滑動窗口優化
python3 script/cvar/cvar_cuopt_sliding_window.py <window_size>
# 範例: python3 script/cvar/cvar_cuopt_sliding_window.py 60

# Warm start 版本
python3 script/cvar/cvar_cuopt_warmstart.py <window_size>
```

#### 2. Gurobi CPU 版本
```bash
# 滑動窗口優化
python3 script/cvar/cvar_gurobi_sliding_window.py <window_size>
# 範例: python3 script/cvar/cvar_gurobi_sliding_window.py 120
```

---

## 模型公式

**CVaR 模型 (Rockafellar & Uryasev, 2000)**:

```
Minimize: CVaR_α(w) = VaR_α + (1/(1-α)·T) · Σ_t u_t

Subject to:
  u_t + VaR + Σ_i r_ti · w_i ≥ 0,  ∀t  (CVaR 約束)
  Σ_i μ_i · w_i ≥ R_min          (最低回報)
  Σ_i w_i = 1                     (預算)
  0 ≤ w_i ≤ w_max                 (權重界限)
  u_t ≥ 0, VaR ∈ ℝ

參數:
  α = 0.95        (信心水準)
  w_max = 0.4     (單一持倉上限 40%)
  R_min = 0.0001  (最低回報要求)
```

---

## 檔案結構

### 主程式 (使用這些)
```
script/cvar/
  ├── cvar_cuopt_sliding_window.py    ← cuOpt 主程式
  ├── cvar_cuopt_warmstart.py         ← cuOpt warm start
  ├── cvar_gurobi_sliding_window.py   ← Gurobi 主程式
  ├── cvar_parameters.py              (參數定義)
  └── cvar_utils.py                   (工具函數)
```

### 已歸檔測試檔案
```
archive/test_scripts/
  ├── test_cvar_cuopt_120d.py         (已移除，僅供參考)
  ├── test_cvar_gurobi_240d.py        (已移除，僅供參考)
  └── ...                             (其他測試檔案)
```

---

## 使用範例

### 1. 執行 cuOpt 60d 窗口
```bash
cd /home/justin/lab/lingo-to-cuopt-parser
python3 script/cvar/cvar_cuopt_sliding_window.py 60
```

**輸出**: `results/cvar/sliding_window/cvar_cuopt_60d.xlsx`

### 2. 執行 Gurobi 1200d 窗口
```bash
python3 script/cvar/cvar_gurobi_sliding_window.py 1200
```

**輸出**: `results/cvar/sliding_window/cvar_gurobi_1200d.xlsx`

### 3. 批次執行所有窗口
```bash
for window in 60 120 240 600 1200 2400 4800; do
  python3 script/cvar/cvar_cuopt_sliding_window.py $window
  python3 script/cvar/cvar_gurobi_sliding_window.py $window
done
```

---

## 關鍵參數

| 參數 | 預設值 | 說明 |
|------|--------|------|
| ALPHA | 0.95 | CVaR 信心水準 (95%) |
| W_MIN | 0.0 | 最小權重 |
| W_MAX | 0.4 | 最大權重 (40%) |
| MIN_RETURN | 0.0001 | 最低期望回報 |
| TIME_LIMIT | 600s | 求解時間限制 (cuOpt) |
| NUM_THREADS | 10 | 執行緒數 |
| REBALANCE_DAYS | 20 | Rebalancing 間隔 (天) |

---

## 測試結果總結

### CVaR 性能比較 (60d - 4800d)

| 窗口 | cuOpt 平均 | Gurobi 平均 | 速度比 | 勝者 |
|------|-----------|------------|--------|------|
| 60d | 0.045s | **0.020s** | 0.44× | Gurobi 2.3× |
| 120d | 0.086s | **0.051s** | 0.59× | Gurobi 1.7× |
| 600d | **0.484s** | 0.603s | 1.25× | cuOpt 1.25× |
| 1200d | **0.942s** | 1.712s | 1.82× | cuOpt 1.82× |
| 2400d | **2.057s** | 10.786s | 5.24× | cuOpt 5.24× |
| 4800d | **3.713s** | 51.194s | 13.79× | cuOpt 13.79× |

**結論**:
- **小窗口 (< 300d)**: 使用 Gurobi
- **大窗口 (> 1000d)**: 使用 cuOpt

---

## 相關文檔

- `docs/CVAR_MODEL_INDEX.md` - CVaR 模型索引
- `results/cvar/sliding_window/CVaR_三方比較報告.md` - 完整性能比較
- `results/cvar/sliding_window/CVaR_大窗口補充報告.md` - 大窗口分析

---

**最後更新**: 2026-03-23
**維護者**: Research Team
