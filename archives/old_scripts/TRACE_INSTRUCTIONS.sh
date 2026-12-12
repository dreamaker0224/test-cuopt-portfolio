#!/bin/bash
# Complete workflow to trace cuOpt and analyze nonzeros explosion

cat << 'EOF'
════════════════════════════════════════════════════════════════
  cuOpt Trace 完整流程 - 本地執行
════════════════════════════════════════════════════════════════

目標：實時追蹤 cuOpt nonzeros 爆炸問題

步驟：
  1. 執行 cuOpt 並捕獲輸出
  2. 解析 log 文件
  3. 生成 Excel 報告

════════════════════════════════════════════════════════════════

📝 步驟 1: 執行 cuOpt 並保存輸出

命令：
  python3 omega_cuopt_simple.py 2>&1 | tee cuopt_output.log

說明：
  • 直接在本地執行（不用 Docker）
  • cuOpt 輸出會顯示在控制台
  • 同時保存到 cuopt_output.log 文件
  • 測試 10 個 periods，50 stocks，4 threads

執行時間：約 1-2 分鐘

════════════════════════════════════════════════════════════════

📊 步驟 2: 解析 log 並生成 Excel

命令：
  python3 parse_cuopt_log.py cuopt_output.log

說明：
  • 自動解析 log 文件
  • 提取 nonzeros 數據
  • 生成 cuopt_output.xlsx

輸出 Excel 包含：
  - Summary: 每個 period 的完整信息
  - Nonzeros_Evolution: Nonzeros 變化時間軸
  - Explosion_Analysis: 爆炸事件詳細分析

════════════════════════════════════════════════════════════════

📁 生成的文件：

  cuopt_output.log     - cuOpt 完整輸出
  cuopt_output.xlsx    - Excel 分析報告

════════════════════════════════════════════════════════════════

🔍 在 Excel 中你可以看到：

Summary 工作表：
  • period: 期數
  • orig_nonzeros: 原始問題的 nonzeros
  • pre_nonzeros: Presolve 後的 nonzeros
  • cuts_nonzeros: 添加切割平面後的 nonzeros
  • explosion_ratio: 爆炸倍數
  • root_only: 是否只在 root node 找到解

Nonzeros_Evolution 工作表：
  • 每個階段的 nonzeros
  • 可以畫圖看變化趨勢

Explosion_Analysis 工作表：
  • 只顯示發生爆炸的 periods
  • 詳細的爆炸倍數和原因

════════════════════════════════════════════════════════════════

💡 期望結果：

正常 periods（大部分）：
  Original → Presolved → Root 找到解
  例如：2,011 → 2,499 → 完成  ✓

異常 periods（少數）：
  Original → Presolved → 添加 Cuts → 爆炸！
  例如：2,011 → 2,499 → 862,906,652  ✗

異常特徵：
  • 需要 Branch & Bound
  • 添加切割平面
  • Nonzeros 增加 100,000+ 倍

════════════════════════════════════════════════════════════════

🚀 快速執行（一鍵完成）：

  # 執行並解析
  python3 omega_cuopt_simple.py 2>&1 | tee cuopt_output.log && \
  python3 parse_cuopt_log.py cuopt_output.log

  # 查看結果
  libreoffice cuopt_output.xlsx

或 Excel：
  open cuopt_output.xlsx  # macOS
  start cuopt_output.xlsx # Windows

════════════════════════════════════════════════════════════════

⚠️  系統需求：

  ✓ cuOpt 已安裝在本地
  ✓ Python 3.8+
  ✓ pandas, numpy, openpyxl

安裝依賴：
  pip install pandas numpy openpyxl

════════════════════════════════════════════════════════════════

📋 檢查清單：

  □ datasets/sp500_2y_hourly_returns.csv 存在
  □ cuOpt 可以 import
  □ omega_cuopt_simple.py 在當前目錄
  □ parse_cuopt_log.py 在當前目錄

準備好了嗎？執行：

  python3 omega_cuopt_simple.py 2>&1 | tee cuopt_output.log

════════════════════════════════════════════════════════════════
EOF
