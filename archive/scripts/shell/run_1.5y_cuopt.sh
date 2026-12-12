#!/usr/bin/env bash
# 執行 cuOpt 1.5y 窗口測試

echo "======================================================================"
echo "cuOpt 1.5y (2520h) 窗口測試"
echo "======================================================================"
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "窗口大小: 2520 periods"
echo "預估 periods: 2553"
echo "輸出: results/cuopt/trading_time/omega_cuopt_1.5y.xlsx"
echo "GPU: GPU 0 only"
echo "Threads: 4"
echo "======================================================================"
echo ""

cd /home/justin/lab/lingo-to-cuopt-parser

python3 run_cuopt_multi_windows.py 5 \
    > results/cuopt/trading_time/1.5y_execution.log 2>&1

# 注意：run_cuopt_multi_windows.py 需要修改以支持 1.5y

exit_code=$?

echo ""
echo "======================================================================"
echo "執行完成"
echo "======================================================================"
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "退出碼: $exit_code"

if [ $exit_code -eq 0 ]; then
    echo "✅ 執行成功"
    ls -lh results/cuopt/trading_time/omega_cuopt_1.5y.xlsx
else
    echo "❌ 執行失敗"
fi
