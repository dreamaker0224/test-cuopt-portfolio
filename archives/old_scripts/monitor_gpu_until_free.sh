#!/bin/bash
# 監控 GPU 直到空閒，然後通知

THRESHOLD=2000  # MB
CHECK_INTERVAL=60  # seconds

echo "=========================================================================="
echo "  GPU 空閒監控"
echo "=========================================================================="
echo "閾值: GPU 記憶體使用 < ${THRESHOLD} MB"
echo "檢查間隔: ${CHECK_INTERVAL} 秒"
echo ""

while true; do
    MEMORY_USED=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
    TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

    echo "[$TIMESTAMP] GPU 0 記憶體: ${MEMORY_USED} MB"

    if [ $MEMORY_USED -lt $THRESHOLD ]; then
        echo ""
        echo "=========================================================================="
        echo "  ✅ GPU 已空閒！記憶體使用: ${MEMORY_USED} MB"
        echo "=========================================================================="
        echo ""
        echo "可以執行剩餘的 periods 了！"
        echo ""
        echo "執行指令:"
        echo "  ./execute_failed_periods.sh"
        echo ""
        break
    fi

    sleep $CHECK_INTERVAL
done
