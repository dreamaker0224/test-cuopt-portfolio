#!/bin/bash
# 檢查 cuOpt 軟約束版本測試進度

echo "=========================================="
echo "cuOpt 軟約束版本測試進度"
echo "=========================================="
echo "時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo

# 檢查進程狀態
PID=101126
if ps -p $PID > /dev/null; then
    echo "✅ 主進程運行中 (PID: $PID)"

    # 檢查當前求解的 period
    CURRENT=$(ps aux | grep "solve_single_period_daily_soft_constraint.py" | grep -v grep | head -1 | grep -oP "solve_single_period_daily_soft_constraint.py \K\d+")
    if [ -n "$CURRENT" ]; then
        echo "📊 當前 period: $CURRENT"
    fi
else
    echo "⚠️  主進程已結束"
fi

echo
echo "=========================================="
echo "Log 文件最後 30 行:"
echo "=========================================="
tail -30 run_cuopt_daily_soft_constraint.log 2>/dev/null || echo "Log 文件不存在"

echo
echo "=========================================="
echo "GPU 使用狀況:"
echo "=========================================="
nvidia-smi --query-gpu=index,memory.used,utilization.gpu,temperature.gpu --format=csv

echo
echo "=========================================="
echo "已生成的結果文件:"
echo "=========================================="
ls -lh results/cuopt/daily_soft_constraint/*.xlsx 2>/dev/null || echo "尚未生成結果文件"
