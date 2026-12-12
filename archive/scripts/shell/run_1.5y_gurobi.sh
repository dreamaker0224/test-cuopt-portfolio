#!/usr/bin/env bash
# 執行 Gurobi 1.5y 窗口測試

echo "======================================================================"
echo "Gurobi 1.5y (2520h) 窗口測試"
echo "======================================================================"
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "窗口大小: 2520 periods"
echo "預估 periods: 2553"
echo "輸出: results/gurobi/trading_time/omega_gurobi_1.5y.xlsx"
echo "======================================================================"
echo ""

cd /home/justin/lab/lingo-to-cuopt-parser

python3 script/gurobi/omega_gurobi_parameterized.py 1.5y 2520 \
    > results/gurobi/trading_time/1.5y_execution.log 2>&1

exit_code=$?

echo ""
echo "======================================================================"
echo "執行完成"
echo "======================================================================"
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "退出碼: $exit_code"

if [ $exit_code -eq 0 ]; then
    echo "✅ 執行成功"
    ls -lh results/gurobi/trading_time/omega_gurobi_1.5y.xlsx
else
    echo "❌ 執行失敗"
fi
