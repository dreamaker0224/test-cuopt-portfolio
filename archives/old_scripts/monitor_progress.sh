#!/bin/bash
# 監控 cuOpt 執行進度

LOG_FILE="debug_cuopt_full_run_v2.log"

echo "==================================================================="
echo "  cuOpt 執行進度監控"
echo "==================================================================="
echo

# 檢查是否有進程在運行
if pgrep -f "omega_cuopt_run_until_crash.py" > /dev/null; then
    echo "✅ 程序正在運行"
else
    echo "⚠️  程序未運行"
fi
echo

# 統計完成的 periods
total=$(grep -c "^Period.*5066" "$LOG_FILE" 2>/dev/null || echo 0)
success=$(grep -c "✅ Optimal" "$LOG_FILE" 2>/dev/null || echo 0)

echo "已完成: $success periods (成功求解)"
echo "已執行: $total periods (包含失敗)"
echo

# 顯示最近 5 個 periods
echo "最近執行的 periods:"
grep "^Period.*5066" "$LOG_FILE" 2>/dev/null | tail -5 | while read line; do
    period=$(echo "$line" | grep -oP "Period \K[0-9]+")
    echo "  - Period $period"
done
echo

# 最後輸出
echo "最後 10 行輸出:"
tail -10 "$LOG_FILE" 2>/dev/null
echo

# Excel 檔案大小
if [ -f "debug_cuopt_run_until_crash.xlsx" ]; then
    size=$(du -h "debug_cuopt_run_until_crash.xlsx" | cut -f1)
    echo "Excel 檔案大小: $size"
fi

echo "==================================================================="
