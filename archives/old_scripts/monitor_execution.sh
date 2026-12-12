#!/bin/bash
# 監控執行進度

echo "=========================================================================="
echo "  cuOpt 執行進度監控"
echo "  $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================================================="
echo ""

# 檢查進程
if pgrep -f "omega_cuopt_resume_from_crash.py" > /dev/null; then
    echo "✅ cuOpt 正在運行"
    RUNNING_PERIOD=$(ps aux | grep omega_cuopt_resume_from_crash.py | grep -v grep | grep -oP "resume_from_crash.py \K[0-9]+" | head -1)
    if [ -n "$RUNNING_PERIOD" ]; then
        echo "   當前批次起始: Period $RUNNING_PERIOD"
    fi
else
    echo "⚠️  cuOpt 未運行"
fi
echo ""

# GPU 狀態
echo "GPU 狀態:"
nvidia-smi --query-gpu=index,memory.used,memory.total,utilization.gpu --format=csv,noheader | while read line; do
    echo "  GPU $line"
done
echo ""

# 檢查各批次 log
echo "批次進度:"
for batch in batch1_3304-3803.log batch2_3804-4303.log batch3_4304-4803.log batch4_4804-5066.log; do
    if [ -f "$batch" ]; then
        completed=$(grep -c "✅ Optimal" "$batch" 2>/dev/null || echo 0)
        total=$(echo "$batch" | grep -oP '\d+-\d+' | awk -F'-' '{print $2 - $1 + 1}')
        echo "  $batch: $completed periods 完成"
    else
        echo "  $batch: 未開始"
    fi
done
echo ""

# 最新進度
if [ -f "full_execution.log" ]; then
    echo "最新輸出 (最後 20 行):"
    tail -20 full_execution.log | grep -E "(Period|Optimal|Batch|✅|❌)" || tail -10 full_execution.log
fi

echo ""
echo "=========================================================================="
echo "執行腳本: ./monitor_execution.sh"
echo "持續監控: watch -n 30 ./monitor_execution.sh"
echo "=========================================================================="
