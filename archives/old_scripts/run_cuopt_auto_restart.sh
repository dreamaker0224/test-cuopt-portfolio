#!/bin/bash
# 自動重啟腳本 - 每 500 periods 重啟一次以清理 GPU 資源

SCRIPT="script/cuopt/omega_cuopt_resume_from_crash.py"
START_PERIOD=3254
END_PERIOD=5066
BATCH_SIZE=500
TOTAL_PERIODS=$((END_PERIOD - START_PERIOD + 1))

echo "========================================================================"
echo "  cuOpt Auto-Restart Strategy"
echo "========================================================================"
echo "Start Period: $START_PERIOD"
echo "End Period: $END_PERIOD"
echo "Total: $TOTAL_PERIODS periods"
echo "Batch Size: $BATCH_SIZE periods (restart after each batch)"
echo "Strategy: 清理 GPU 資源，避免累積導致崩潰"
echo ""

# 合併所有結果的 Excel 文件
FINAL_EXCEL="debug_cuopt_full_results.xlsx"
echo "最終結果將合併到: $FINAL_EXCEL"
echo ""

# 計算需要多少批次
NUM_BATCHES=$(( (TOTAL_PERIODS + BATCH_SIZE - 1) / BATCH_SIZE ))
echo "將執行 $NUM_BATCHES 批次"
echo "========================================================================"
echo ""

CURRENT_PERIOD=$START_PERIOD
BATCH_NUM=1

while [ $CURRENT_PERIOD -le $END_PERIOD ]; do
    echo ""
    echo "========================================================================"
    echo "  Batch $BATCH_NUM/$NUM_BATCHES: Period $CURRENT_PERIOD"
    echo "========================================================================"

    # 執行這一批
    python3 $SCRIPT $CURRENT_PERIOD $BATCH_SIZE 2>&1 | tee -a debug_cuopt_resume_log.txt
    EXIT_CODE=$?

    # 檢查退出狀態
    if [ $EXIT_CODE -ne 0 ]; then
        echo ""
        echo "⚠️  Batch $BATCH_NUM 異常退出 (exit code: $EXIT_CODE)"

        # 檢查是否是崩潰
        if grep -q "CRASH at Period" debug_cuopt_resume_log.txt | tail -10; then
            CRASH_PERIOD=$(grep "CRASH at Period" debug_cuopt_resume_log.txt | tail -1 | grep -oP "Period \K[0-9]+")
            echo "❌ 在 Period $CRASH_PERIOD 崩潰"
            echo "💡 嘗試從下一個 period 繼續..."
            CURRENT_PERIOD=$((CRASH_PERIOD + 1))
        else
            echo "❌ 未知錯誤，停止執行"
            break
        fi
    else
        # 成功完成這一批，移動到下一批
        CURRENT_PERIOD=$((CURRENT_PERIOD + BATCH_SIZE))
    fi

    # 顯示進度
    COMPLETED=$((CURRENT_PERIOD - START_PERIOD))
    PROGRESS=$(awk "BEGIN {printf \"%.1f\", $COMPLETED / $TOTAL_PERIODS * 100}")
    echo ""
    echo "📊 總進度: $COMPLETED / $TOTAL_PERIODS periods ($PROGRESS%)"

    # 等待 5 秒，讓 GPU 完全清理
    if [ $CURRENT_PERIOD -le $END_PERIOD ]; then
        echo "⏳ 等待 5 秒，清理 GPU 資源..."
        sleep 5
    fi

    BATCH_NUM=$((BATCH_NUM + 1))
done

echo ""
echo "========================================================================"
echo "  執行完成"
echo "========================================================================"
echo "查看結果:"
echo "  ls -lh debug_cuopt_resumed*.xlsx"
echo ""
echo "合併結果 (如果需要):"
echo "  python3 merge_cuopt_results.py"
echo ""
