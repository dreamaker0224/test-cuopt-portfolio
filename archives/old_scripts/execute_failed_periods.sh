#!/bin/bash
# 執行失敗的 periods (4265-5066)
# 策略：小批次 (200 periods) + 長等待時間 (30 秒)

echo "=========================================================================="
echo "  執行失敗的 Periods - 優化策略"
echo "=========================================================================="
echo "範圍: Period 4265-5066 (802 periods)"
echo "批次大小: 200 periods (減小以避免記憶體累積)"
echo "等待時間: 30 秒 (增加以確保 GPU 清理)"
echo ""

START_TIME=$(date +%s)

# Batch 1: 4265-4464 (200)
echo "=========================================================================="
echo "  Batch 1/5: Period 4265-4464 (200 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 4265 200 2>&1 | tee retry_batch1_4265-4464.log
echo "✅ Batch 1 完成"
echo "⏳ 等待 30 秒清理 GPU..."
sleep 30

# Batch 2: 4465-4664 (200)
echo ""
echo "=========================================================================="
echo "  Batch 2/5: Period 4465-4664 (200 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 4465 200 2>&1 | tee retry_batch2_4465-4664.log
echo "✅ Batch 2 完成"
echo "⏳ 等待 30 秒清理 GPU..."
sleep 30

# Batch 3: 4665-4864 (200)
echo ""
echo "=========================================================================="
echo "  Batch 3/5: Period 4665-4864 (200 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 4665 200 2>&1 | tee retry_batch3_4665-4864.log
echo "✅ Batch 3 完成"
echo "⏳ 等待 30 秒清理 GPU..."
sleep 30

# Batch 4: 4865-5064 (200)
echo ""
echo "=========================================================================="
echo "  Batch 4/5: Period 4865-5064 (200 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 4865 200 2>&1 | tee retry_batch4_4865-5064.log
echo "✅ Batch 4 完成"
echo "⏳ 等待 30 秒清理 GPU..."
sleep 30

# Batch 5: 5065-5066 (2)
echo ""
echo "=========================================================================="
echo "  Batch 5/5: Period 5065-5066 (2 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 5065 2 2>&1 | tee retry_batch5_5065-5066.log
echo "✅ Batch 5 完成"

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))
MINUTES=$((ELAPSED / 60))
SECONDS=$((ELAPSED % 60))

echo ""
echo "=========================================================================="
echo "  🎉 重試批次執行完成！"
echo "=========================================================================="
echo "執行時間: ${MINUTES} 分 ${SECONDS} 秒"
echo ""
echo "生成的文件:"
ls -lh retry_batch*.log 2>/dev/null
echo ""
echo "📊 統計結果:"
for log in retry_batch*.log; do
    if [ -f "$log" ]; then
        success=$(grep -c "✅ Optimal" "$log" 2>/dev/null || echo 0)
        echo "  $log: $success 成功"
    fi
done
echo ""
