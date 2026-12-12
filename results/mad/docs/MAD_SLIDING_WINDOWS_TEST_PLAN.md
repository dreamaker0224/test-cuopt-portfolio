# MAD 模型滑動窗口測試說明

**測試日期**: 2026-03-22
**目的**: 比較 Gurobi 和 cuOpt 在不同訓練窗口大小下的 MILP 求解性能

## 測試配置

### 滑動窗口設置

| 窗口 | 天數 | 描述 | 預期特性 |
|------|------|------|----------|
| 60d | 60 | 短期窗口 | 高波動性，需要更多分散化 |
| 120d | 120 | 中短期窗口 | 中等波動性 |
| 240d | 240 | 中期窗口 | 平衡波動性與趨勢 |
| 600d | 600 | 中長期窗口 | 更多趨勢信號，可能較集中 |
| 1200d | 1200 | 長期窗口 | 強趨勢信號，高度集中 |

### 求解器配置

**共同參數**:
- 數據集: Russell 3000 (30 年日資料，1677 股票)
- 訓練窗口起點: Period 0 (1996-03-15)
- 時間限制: 1800 秒（30 分鐘）
- 線程數: 10
- 無 K_MAX（選股數量限制）
- U_MAX = 0.4（最高持倉 40%）
- L_MIN = 0.01（最低持倉 1%）
- 最低回報要求: 0.00001

**Gurobi 特定**:
- MIPGap: 1e-4 (0.01%)

**cuOpt 特定**:
- mip_relative_gap: 0.01 (1%)
- GPU: CUDA device 0

### 問題規模

隨窗口大小變化：

| 窗口 | 變數總數 | 二元變數 | 連續變數 | 約束數量 |
|------|---------|---------|---------|---------|
| 60d | 5,151 | 1,677 | 3,474 | ~5,092 |
| 120d | 5,271 | 1,677 | 3,594 | ~5,212 |
| 240d | 5,511 | 1,677 | 3,834 | ~5,452 |
| 600d | 6,231 | 1,677 | 4,554 | ~6,172 |
| 1200d | 7,431 | 1,677 | 5,754 | ~7,372 |

公式:
- 變數總數 = 3N + 2T = 3×1677 + 2×T = 5,031 + 2T
- 約束數量 ≈ T + 3N + 1 = T + 5,032

## 執行測試

### 批次執行（推薦）

執行所有 10 個測試（5 窗口 × 2 求解器）：

```bash
./run_mad_sliding_windows_batch.sh
```

**預計總時間**: 最多 5 小時（10 測試 × 30 分鐘）
**實際時間**: 可能更短，如果某些測試提前達到最優解

**輸出**:
- 日誌目錄: `logs/mad_sliding_windows_YYYYMMDD_HHMMSS/`
- 個別日誌: `cuopt_60d.log`, `gurobi_60d.log`, ...
- 摘要報告: `summary.txt`

### 單一測試執行

如果只想測試特定窗口和求解器：

```bash
# cuOpt 測試
python test_mad_cuopt_60d_30min.py
python test_mad_cuopt_120d_30min.py
python test_mad_cuopt_240d_30min.py
python test_mad_cuopt_600d_30min.py
python test_mad_cuopt_1200d_30min.py

# Gurobi 測試
python test_mad_gurobi_60d_30min.py
python test_mad_gurobi_120d_30min.py
python test_mad_gurobi_240d_30min.py
python test_mad_gurobi_600d_30min.py
python test_mad_gurobi_1200d_30min.py
```

## 預期結果

### 基於先前 3 分鐘測試的觀察

#### 1200d 窗口（3 分鐘測試）

**Gurobi**:
- MAD: 0.000024
- 資產數: 4
- 狀態: Optimal (61 秒)
- MIP Gap: 0%

**cuOpt**:
- MAD: 0.000054
- 資產數: 3
- 狀態: FeasibleFound (180 秒)
- Gap: ~50%

**結論**: Gurobi 顯著優於 cuOpt（2.25× 更好的目標值）

### 預期趨勢

#### 窗口大小效應

1. **短期窗口 (60d-120d)**:
   - 更高的 MAD 值（更多波動）
   - 更多資產分散（可能 20-100 個股票）
   - 較難證明最優性（MIP gap 可能較大）

2. **中期窗口 (240d)**:
   - 中等 MAD 值
   - 適度集中（可能 10-30 個股票）
   - 平衡求解時間與質量

3. **長期窗口 (600d-1200d)**:
   - 較低的 MAD 值（長期平滑效應）
   - 高度集中（3-10 個股票）
   - 更容易證明最優性（問題較簡單）

#### 求解器比較

**預測**:
1. **Gurobi**:
   - 所有窗口都可能達到 Optimal
   - 提供可靠的 MIP gap 保證
   - 短期窗口可能需要更長時間

2. **cuOpt**:
   - 短期窗口可能僅達到 FeasibleFound
   - 長期窗口有機會達到 Optimal
   - 總體上較大的 gap

## 分析目標

### 關鍵指標

1. **求解質量**:
   - 目標值（MAD）
   - MIP gap（如果有）
   - 狀態（Optimal vs FeasibleFound vs TimeLimit）

2. **求解時間**:
   - 總求解時間
   - 是否達到時間限制
   - 模型構建時間

3. **投資組合特性**:
   - 資產數量
   - 集中度（>1%, >10%）
   - 最大持倉
   - 預期回報

### 比較分析

執行完成後，分析以下問題：

1. **窗口大小如何影響求解難度？**
   - 哪個窗口最難求解？
   - 變數數量與求解時間的關係？

2. **cuOpt vs Gurobi 性能差異如何隨窗口變化？**
   - 在哪個窗口 cuOpt 表現最好/最差？
   - Gap 差異趨勢？

3. **30 分鐘時間限制是否足夠？**
   - 哪些測試達到時間限制？
   - 是否需要更長時間？

4. **投資組合策略如何隨窗口變化？**
   - 集中度趨勢？
   - 風險-回報權衡？

## 後續步驟

測試完成後：

1. **生成比較報告**:
   ```bash
   python analyze_sliding_windows_results.py
   ```
   （需要創建此分析腳本）

2. **可視化結果**:
   - MAD vs 窗口大小
   - 求解時間 vs 窗口大小
   - 資產數量 vs 窗口大小
   - cuOpt vs Gurobi 性能對比

3. **文檔更新**:
   - 將結果整理到比較報告
   - 更新 CLAUDE.md 中的性能發現

## 已知限制

1. **數值穩定性**:
   - 長期窗口（1200d）可能出現極小係數（1e-19）
   - cuOpt 會警告大範圍係數

2. **cuOpt MILP 性能**:
   - 已知在 MILP 上不如 Gurobi
   - Gap 資訊不暴露為 Python 屬性（需從日誌提取）

3. **記憶體使用**:
   - 1200d 窗口問題規模較大
   - 監控 GPU/CPU 記憶體使用

## 檔案清單

**測試腳本**:
- `test_mad_cuopt_60d_30min.py`
- `test_mad_gurobi_60d_30min.py`
- `test_mad_cuopt_120d_30min.py`
- `test_mad_gurobi_120d_30min.py`
- `test_mad_cuopt_240d_30min.py`
- `test_mad_gurobi_240d_30min.py`
- `test_mad_cuopt_600d_30min.py`
- `test_mad_gurobi_600d_30min.py`
- `test_mad_cuopt_1200d_30min.py`
- `test_mad_gurobi_1200d_30min.py`

**執行腳本**:
- `run_mad_sliding_windows_batch.sh` - 批次執行所有測試

**說明文檔**:
- `MAD_SLIDING_WINDOWS_TEST_PLAN.md` - 本文檔
