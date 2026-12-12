#!/bin/bash
# Explain the difference between original and safe version

cat << 'EOF'
════════════════════════════════════════════════════════════════
  omega_cuopt_parameterized.py 規模說明
════════════════════════════════════════════════════════════════

📊 原始腳本配置（omega_cuopt_parameterized.py）：

  DATA_FILE = 'datasets/sp500_2y_hourly_returns.csv'
  MAX_STOCKS = None    ← 使用全部 473 stocks
  MAX_PERIODS = None   ← 使用全部 ~5066 periods

  問題規模：
  ├─ 股票數：473
  ├─ 時間點：5073
  ├─ 滾動窗口：~5066 次優化
  └─ 每次優化變數數：~3,000+ (包含整數變數)

════════════════════════════════════════════════════════════════

⚠️  預期結果：會崩潰！

  根據測試結果：
  ├─ 473 stocks → cuOpt 100% 崩潰
  ├─ 150 stocks → cuOpt 80% 成功
  ├─ 100 stocks → cuOpt 72% 成功
  └─ 50 stocks  → cuOpt 64% 成功

  崩潰原因：
  ├─ 整數溢位（負數 nonzeros: -4622）
  ├─ 記憶體爆炸（667,136,192 nonzeros）
  └─ Segmentation Fault（記憶體管理 Bug）

════════════════════════════════════════════════════════════════

✅ 測試版本配置（omega_cuopt_test_50stocks.py）：

  MAX_STOCKS = 50      ← 限制為 50 stocks
  MAX_PERIODS = 10     ← 限制為 10 periods

  問題規模：
  ├─ 股票數：50
  ├─ 時間點：5073
  ├─ 滾動窗口：10 次優化（測試）
  └─ 每次優化變數數：~350 (可管理)

  預期結果：64% 成功率（可能有些 period 失敗）

════════════════════════════════════════════════════════════════

📈 與 Gurobi 對比：

  Gurobi 原始結果（已完成）：
  ├─ omega_gurobi_1d.xlsx  (6.2MB) - 473 stocks, ~5066 periods
  ├─ omega_gurobi_1w.xlsx  (6.3MB) - 473 stocks, ~5038 periods
  ├─ omega_gurobi_1m.xlsx  (6.2MB) - 473 stocks, ~4933 periods
  ├─ omega_gurobi_3m.xlsx  (5.8MB) - 473 stocks, ~4653 periods
  └─ omega_gurobi_1y.xlsx  (4.4MB) - 473 stocks, ~1753 periods

  Gurobi 特點：
  ├─ 100% 成功率
  ├─ 使用全部 473 stocks
  ├─ 穩定快速（平均 0.01-0.02s per period）
  └─ 無崩潰問題

  cuOpt 限制：
  ├─ 只能用 50-150 stocks（更大會崩潰）
  ├─ 64-80% 成功率（不穩定）
  ├─ 較慢（0.05-0.3s per period）
  └─ 記憶體管理有 Bug

════════════════════════════════════════════════════════════════

💡 建議執行方式：

1. 快速測試（推薦）：
   ./run_omega_cuopt_safe.sh 1d 7

   結果：50 stocks, 10 periods, ~5-10 分鐘

2. 中等規模（如果測試成功）：
   編輯 script/omega/cuopt/omega_cuopt_test_50stocks.py
   修改：
     MAX_STOCKS = 100
     MAX_PERIODS = 100

   ./run_omega_cuopt_safe.sh 1d 7

3. 不建議：直接運行原始腳本
   ❌ python omega_cuopt_parameterized.py 1d 7

   會使用 473 stocks → 100% 崩潰

════════════════════════════════════════════════════════════════

🎯 結論：

  為了與 Gurobi 公平對比：

  選項 A：使用相同規模（473 stocks）
  ├─ Gurobi：✅ 成功（6.2MB 結果）
  └─ cuOpt：❌ 崩潰（無法完成）

  選項 B：使用 cuOpt 能處理的規模（50 stocks）
  ├─ Gurobi：✅ 成功，極快
  └─ cuOpt：⚠️  64% 成功，較慢

  無論哪種方式，cuOpt 都無法與 Gurobi 競爭。

════════════════════════════════════════════════════════════════

📄 相關文件：

  原始腳本：
    script/omega/cuopt/omega_cuopt_parameterized.py
    (473 stocks, 會崩潰)

  測試版本：
    script/omega/cuopt/omega_cuopt_test_50stocks.py
    (50 stocks, 10 periods, 穩定)

  執行腳本：
    ./run_omega_cuopt_safe.sh [window] [size]

  Gurobi 結果：
    results/gurobi/trading_time/*.xlsx

════════════════════════════════════════════════════════════════
EOF
