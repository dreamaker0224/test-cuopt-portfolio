# Results 目錄結構說明

此目錄包含 Omega 比率投資組合優化的所有結果檔案。

## 目錄結構

```
results/
├── gurobi/          # Gurobi 優化器結果
│   ├── omega_gurobi_results.xlsx              # 完整優化結果 (929 KB)
│   ├── GUROBI_EXECUTION_REPORT.md             # 初步執行報告
│   └── GUROBI_FULL_EXECUTION_REPORT.md        # 完整執行報告
│
└── cuopt/           # NVIDIA cuOpt 優化器結果 (待實作)
    └── (未來的 cuOpt 結果將放置於此)
```

## Gurobi 結果說明

### omega_gurobi_results.xlsx
完整的優化結果 Excel 檔案，包含 4 個 sheets:

1. **Summary**: 5066 期優化摘要
   - 目標值、psi、市值、倉位數、回報率

2. **Weights**: 5066 × 473 投資組合權重矩陣
   - 每期每支股票的淨權重 (多頭 - 空頭)

3. **Performance**: 效能指標
   - 建模時間、求解時間、MIP gap
   - 用於與 cuOpt 比較

4. **Params**: 所有參數記錄
   - PERIOD, DELTA, TAU, 交易成本等

### 執行報告
- **GUROBI_FULL_EXECUTION_REPORT.md**: 完整規模報告 (473 stocks × 5066 periods)

## 執行摘要

### Gurobi 完整優化
- **規模**: 473 stocks × 5066 periods
- **邏輯**: 使用前 7 期預測下一期 (例如: 1-7 期 → 預測第 8 期)
- **時間**: 342.05 秒 (5.70 分鐘)
- **成功率**: 100% (5066/5066 optimal)
- **平均求解時間**: 0.0675 秒/期
- **授權**: WLS Academic License

## 未來工作

### cuOpt 實作
`results/cuopt/` 目錄預留給 NVIDIA cuOpt 優化器的結果:
- GPU 加速版本
- 預期效能提升 10-100x
- 相同的輸出格式以便比較

### 比較分析
完成 cuOpt 實作後，將創建:
- `results/comparison_report.md`: Gurobi vs cuOpt 詳細比較
- `results/performance_analysis.xlsx`: 效能對比圖表

## 查看結果

```bash
# Excel 結果
libreoffice results/gurobi/omega_gurobi_results.xlsx

# 執行報告
cat results/gurobi/GUROBI_FULL_EXECUTION_REPORT.md

# 使用 Python 查看
python3 -c "import pandas as pd; \
  df = pd.read_excel('results/gurobi/omega_gurobi_results.xlsx', \
                     sheet_name='Summary'); \
  print(df.describe())"
```

---

**最後更新**: 2026-03-05
**狀態**: Gurobi 完成 ✓ | cuOpt 待實作
