#!/bin/bash
# 監控 60d 測試進度

echo "=========================================="
echo "60d 完整測試進度監控"
echo "時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="
echo

# 檢查進程是否還在運行
if pgrep -f "test_60d_full.py" > /dev/null; then
    echo "✓ 測試進程運行中"
else
    echo "⚠️ 測試進程未運行"
fi

echo
echo "最新進度:"
echo "----------"
tail -20 test_60d_full.log | grep -E "(Progress|P[0-9]{3}:)" | tail -10

echo
echo "錯誤統計:"
echo "----------"
grep -c "ERROR" test_60d_full.log 2>/dev/null || echo "0 errors"
echo "ERROR returncode=-6: $(grep -c 'ERROR returncode=-6' test_60d_full.log 2>/dev/null || echo 0)"
echo "TIMEOUT: $(grep -c 'TIMEOUT' test_60d_full.log 2>/dev/null || echo 0)"
echo "EXCEPTION: $(grep -c 'EXCEPTION' test_60d_full.log 2>/dev/null || echo 0)"

echo
echo "GPU 狀態:"
echo "----------"
nvidia-smi --query-gpu=index,memory.used,utilization.gpu,temperature.gpu --format=csv,noheader | head -1

echo
echo "Checkpoint 文件:"
echo "----------"
ls -lh test_60d_checkpoint_*.json 2>/dev/null | tail -3 || echo "尚未生成 checkpoint"

echo
echo "預估完成時間:"
echo "----------"
# 計算已完成的 periods
completed=$(grep -c "^  P[0-9]\{3\}: Opt" test_60d_full.log 2>/dev/null || echo 0)
total=374
if [ $completed -gt 0 ]; then
    # 計算已用時間
    start_time=$(head -5 test_60d_full.log | grep "開始時間" | grep -oP '\d{2}:\d{2}:\d{2}')
    current_time=$(date '+%H:%M:%S')

    echo "已完成: $completed / $total ($(awk "BEGIN {printf \"%.1f\", $completed/$total*100}")%)"

    # 簡單的 ETA 估算
    if [ $completed -gt 10 ]; then
        # 從日誌中提取最後的 ETA
        eta=$(grep "ETA:" test_60d_full.log | tail -1 | grep -oP '\d+\.\d+m')
        if [ ! -z "$eta" ]; then
            echo "預估剩餘時間: $eta"
        fi
    fi
else
    echo "剛開始測試..."
fi
