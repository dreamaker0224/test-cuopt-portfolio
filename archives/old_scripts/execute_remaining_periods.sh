#!/bin/bash
# 從 Period 3304 繼續執行剩餘的 periods
# 自動分批，每批 500 periods

echo "=========================================================================="
echo "  cuOpt Resume Execution - Period 3304 ~ 5066"
echo "=========================================================================="
echo "已完成: Period 1 ~ 3303 (測試批次)"
echo "剩餘: Period 3304 ~ 5066 (1,763 periods)"
echo "策略: 每 500 periods 重啟一次清理 GPU"
echo ""

START_TIME=$(date +%s)

# Batch 1: 3304-3803
echo "=========================================================================="
echo "  Batch 1/4: Period 3304-3803 (500 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 3304 500 2>&1 | tee batch1_3304-3803.log
echo "✅ Batch 1 完成"
echo "⏳ 等待 5 秒清理 GPU..."
sleep 5

# Batch 2: 3804-4303
echo ""
echo "=========================================================================="
echo "  Batch 2/4: Period 3804-4303 (500 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 3804 500 2>&1 | tee batch2_3804-4303.log
echo "✅ Batch 2 完成"
echo "⏳ 等待 5 秒清理 GPU..."
sleep 5

# Batch 3: 4304-4803
echo ""
echo "=========================================================================="
echo "  Batch 3/4: Period 4304-4803 (500 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 4304 500 2>&1 | tee batch3_4304-4803.log
echo "✅ Batch 3 完成"
echo "⏳ 等待 5 秒清理 GPU..."
sleep 5

# Batch 4: 4804-5066
echo ""
echo "=========================================================================="
echo "  Batch 4/4: Period 4804-5066 (263 periods)"
echo "=========================================================================="
python3 script/cuopt/omega_cuopt_resume_from_crash.py 4804 263 2>&1 | tee batch4_4804-5066.log
echo "✅ Batch 4 完成"

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))
MINUTES=$((ELAPSED / 60))
SECONDS=$((ELAPSED % 60))

echo ""
echo "=========================================================================="
echo "  🎉 所有批次執行完成！"
echo "=========================================================================="
echo "執行時間: ${MINUTES} 分 ${SECONDS} 秒"
echo ""
echo "生成的文件:"
ls -lh debug_cuopt_resumed*.xlsx batch*.log 2>/dev/null
echo ""
echo "📊 查看結果:"
echo "  python3 -c \"import pandas as pd; df = pd.read_excel('debug_cuopt_resumed.xlsx', sheet_name='Summary'); print(f'Total: {len(df)} periods, Success: {len(df[df[\\\"Status\\\"]==\\\"Optimal\\\"])} periods')\""
echo ""
