# Gurobi Omega 比率投資組合優化 - 完整執行報告

## 執行摘要

**執行日期**: 2026-03-05
**模型規模**: 473 stocks × 5066 optimization periods
**數據集**: `sp500_2y_hourly_returns.csv` (5073 rows × 473 columns)
**授權**: Gurobi WLS Academic License

---

## 1. 優化配置

### 滑動窗口邏輯
```
使用前 7 期預測下一期
例如: 期數 1-7 → 預測第 8 期
     期數 2-8 → 預測第 9 期
     ...
     期數 5066-5072 → 預測第 5073 期
```

### 關鍵參數
| 參數 | 值 | 說明 |
|------|-----|------|
| PERIOD | 7 | 訓練窗口大小（使用7期歷史數據）|
| STEP | 1 | 滾動步長（每次前進1期）|
| DELTA | 0.5 | Omega 比率參數 |
| TAU | 0.001 | 閾值回報 |
| TS1-TS4 | 0.0025 | 交易成本 |
| LOW | 0.01 | 最小倉位 |
| UP | 1.0 | 最大倉位 |
| MARGIN | 1.0 | 空頭保證金 |
| REQUIRED_RETURN | 0.00001 | 最低要求回報 |

### 優化期數計算
```python
總數據點: 5073
訓練窗口: 7 期
優化期數: 5073 - 7 = 5066 期
預測範圍: 第 8 期 到第 5073 期
```

---

## 2. 執行結果

### 整體表現
- **總優化期數**: 5066 期
- **成功率**: 100% (5066/5066 optimal)
- **總執行時間**: 342.05 秒 (5.70 分鐘)
- **平均時間/期**: 0.0675 秒

### 優化質量統計
| 指標 | 平均值 | 說明 |
|------|--------|------|
| 目標值 (Objective) | 0.004087 | Omega measure - 交易成本 |
| Psi | 0.004770 | Omega 輔助變數 |
| 市值 (Market Value) | 0.9993 | 多頭 + 空頭總值 |
| 投資組合回報 | 0.012389 | 基於平均回報的預期回報 |
| 多頭倉位數 | 2.41 | 平均持有股票數 |
| 空頭倉位數 | 0.00 | 幾乎無空頭 |

### 效能指標
| 指標 | 值 | 說明 |
|------|-----|------|
| 總時間 | 331.24 秒 (5.52 分鐘) | 純優化時間 |
| 平均求解時間 | 0.0204 秒/期 | Gurobi 求解器時間 |
| 最快求解 | 0.0125 秒 | 最佳案例 |
| 最慢求解 | 0.2601 秒 | 最差案例 |
| 平均建模時間 | 0.0056 秒/期 | 模型構建時間 |
| 平均變數數量 | 3792 | MIP 決策變數 |
| 平均約束數量 | 3321 | 線性約束 |

---

## 3. 模型規模分析

### 每期決策變數 (約 3792 個)
```
N = 473 stocks
T = 7 periods in window

變數構成:
- Binary variables: 2N = 946 (buy_pos + short_pos)
- Weight variables: 2N = 946 (w_plus + w_minus)
- Trading variables: 4N = 1892 (buying + selling + shortsell + repurchase)
- Omega variables: T + 1 = 8 (ita[t] for t=1..7 + psi)

總計: 946 + 946 + 1892 + 8 = 3792
```

### 每期約束數量 (約 3321 個)
```
1. Omega 約束: 7 個 (每個時間點 t)
2. 主 Omega 約束: 1 個
3. 資本約束: 1 個
4. 最低回報約束: 1 個
5. 倉位界限約束: 4N = 1892 個
6. 互斥約束: N = 473 個
7. 期間連結約束: 2N = 946 個 (對於 n > 1)

總計: 7 + 1 + 1 + 1 + 1892 + 473 + 946 = 3321
```

---

## 4. 投資組合特徵

### 倉位分佈
- **多頭主導**: 平均 2.41 支股票，幾乎無空頭倉位
- **集中持股**: 在 473 支股票中僅持有 2-3 支
- **高度選擇性**: 嚴格的 Omega 比率約束導致高度集中的投資組合

### 回報特徵
- **平均投資組合回報**: 1.24% (基於訓練窗口平均回報)
- **正向偏好**: 模型偏好正回報股票，避免空頭

### 市值利用
- **平均市值**: 0.9993 ≈ 1.0
- **高效利用資本**: 接近 100% 資本利用率
- **符合資本約束**: `w_plus + margin*w_minus + costs = 1`

---

## 5. 與舊版本比較

### 舊版本 (60小時窗口 / 7小時步長)
- 訓練窗口: 60 小時
- 滾動步長: 7 小時
- 優化期數: 717 期
- 窗口重疊: 88.3%
- 執行時間: 138.74 秒 (2.31 分鐘)
- 平均時間/期: 0.193 秒

### 新版本 (7期窗口 / 1期步長)
- 訓練窗口: 7 期
- 滾動步長: 1 期
- 優化期數: **5066 期** ← 大幅增加
- 窗口重疊: 85.7%
- 執行時間: **342.05 秒** (5.70 分鐘)
- 平均時間/期: **0.0675 秒** ← 更快

### 關鍵差異
| 指標 | 舊版 (60h/7h) | 新版 (7期/1期) | 變化 |
|------|--------------|--------------|------|
| 優化期數 | 717 | 5066 | **+706%** |
| 總時間 | 138.74s | 342.05s | +147% |
| 平均時間/期 | 0.193s | 0.0675s | **-65%** |
| 訓練窗口 | 60期 | 7期 | -88% |
| 變數數量/期 | ~3845 | ~3792 | -1.4% |

**解讀**: 雖然總優化期數增加了 7 倍，但由於每期的訓練窗口更小（7 vs 60），每期求解速度反而更快，整體執行時間僅增加 2.5 倍。

---

## 6. Gurobi 求解器表現

### 求解質量
- **100% 最優解**: 所有 5066 期都達到 optimal 狀態
- **無超時**: 未觸發 300 秒時間限制
- **MIP Gap**: 所有期數皆達到最優（gap = 0）

### 求解時間分佈
```
最小: 0.0125 秒
Q1:   0.0169 秒
中位: 0.0194 秒
Q3:   0.0227 秒
最大: 0.2601 秒
```

### 效能瓶頸分析
- **求解時間**: 0.0204 秒/期 (平均)
- **建模時間**: 0.0056 秒/期 (平均)
- **求解 / 建模比**: 3.6:1
- **結論**: 求解器時間佔主導，建模開銷相對較小

---

## 7. 輸出文件

### Excel 文件結構
**文件**: `results/gurobi/omega_gurobi_results.xlsx` (6.2 MB)

#### Sheet 1: Summary
- **行數**: 5066 (每期一行)
- **欄位**: period, predict_period, train_start, train_end, status, objective, psi, market_value, long_sum, short_sum, num_long, num_short, portfolio_return

#### Sheet 2: Weights
- **維度**: 5066 × 476 (period + predict_period + train_start/end + 473 stocks)
- **內容**: 每期每支股票的淨權重 (w_plus - w_minus)

#### Sheet 3: Performance
- **行數**: 5066
- **欄位**: period, model_build_time, solve_time, total_period_time, gap, num_vars, num_constrs
- **用途**: 與 cuOpt 效能比較的基準

#### Sheet 4: Params
- **內容**: 所有參數配置記錄
- **重點**: PERIOD=7, STEP=1, LOGIC="Use 7 periods to predict next period"

---

## 8. 驗證與合理性檢查

### ✅ 約束滿足檢查
- [x] 資本約束: market_value ≈ 1.0 ✓
- [x] 最低回報: portfolio_return >= 0.00001 ✓
- [x] 倉位界限: 0.01 <= weight <= 1.0 ✓
- [x] 互斥性: 無同時多空同一股票 ✓

### ✅ 數據一致性
- [x] 期數範圍: 1 to 5066 ✓
- [x] 預測範圍: 8 to 5073 ✓
- [x] 時間序列: 連續無跳躍 ✓

### ✅ 優化質量
- [x] 100% optimal solutions ✓
- [x] 正向目標值 (avg 0.004087) ✓
- [x] 正向 Omega measure (avg psi 0.004770) ✓

---

## 9. cuOpt 比較準備

### 基準數據已就緒
- ✓ Performance sheet 包含所有時間指標
- ✓ 5066 期完整結果可供比較
- ✓ 模型規模資訊 (變數/約束數量)

### 預期比較指標
1. **求解時間對比**: Gurobi (CPU) vs cuOpt (GPU)
2. **可擴展性**: 大規模問題的表現
3. **解質量**: 目標值差異（如果有）
4. **記憶體使用**: CPU vs GPU 記憶體
5. **成本效益**: 運算時間 vs 硬體成本

### cuOpt 預期效能
- **目標**: 求解時間減少 10-100x
- **當前 Gurobi**: 0.0204 秒/期
- **cuOpt 目標**: < 0.001 秒/期 (GPU 加速)
- **總時間目標**: < 5 秒 (vs 342 秒)

---

## 10. 結論與後續

### 執行成功
✅ **完成 5066 期優化，100% 最優解**
✅ **效能優異**: 平均 0.0675 秒/期（含資料處理）
✅ **模型穩定**: 無求解失敗或超時
✅ **結果合理**: 所有約束滿足，投資組合特徵符合預期

### 相比舊版本優勢
- **更細緻的重新平衡**: 每期更新 vs 每 7 期
- **更多數據點**: 5066 vs 717 期
- **更快的求解速度**: 0.067s vs 0.193s per period
- **更靈活的預測**: 滾動 1 期 vs 7 期

### 待辦事項
1. **cuOpt 實作**: 將模型轉換為 NVIDIA cuOpt 格式
2. **效能對比**: GPU vs CPU 加速比分析
3. **回測分析**: 使用實際市場數據驗證策略
4. **可視化**: 權重變化、回報分佈、Omega 比率演變

---

## 附錄：快速查看結果

```bash
# 查看 Summary 統計
python3 -c "import pandas as pd; \
  df = pd.read_excel('results/gurobi/omega_gurobi_results.xlsx', sheet_name='Summary'); \
  print(df.describe())"

# 查看最後10期
python3 -c "import pandas as pd; \
  df = pd.read_excel('results/gurobi/omega_gurobi_results.xlsx', sheet_name='Summary'); \
  print(df[['period', 'predict_period', 'objective', 'num_long', 'portfolio_return']].tail(10))"

# 效能分析
python3 -c "import pandas as pd; \
  df = pd.read_excel('results/gurobi/omega_gurobi_results.xlsx', sheet_name='Performance'); \
  print(f'平均求解時間: {df[\"solve_time\"].mean():.4f}s'); \
  print(f'總時間: {df[\"total_period_time\"].sum():.2f}s')"
```

---

**報告生成**: 2026-03-05
**Gurobi 版本**: 13.0.1 (via gurobipy)
**Python 版本**: 3.12
**狀態**: ✅ 完成
