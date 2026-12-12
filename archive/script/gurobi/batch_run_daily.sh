#!/bin/bash
# 批次執行 Gurobi 優化 - 30年日資料版本
# 窗口: 60d, 120d, 240d, 600d, 1200d
# 每 20 天 rebalancing 一次

echo "================================================================================"
echo "Gurobi 批次優化 - 30年日資料 (每20天rebalancing)"
echo "================================================================================"
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 定義窗口
windows=("60d:60" "120d:120" "240d:240" "600d:600" "1200d:1200")

# 計數器
total=${#windows[@]}
current=0

# 執行每個窗口
for window in "${windows[@]}"; do
    current=$((current + 1))

    # 拆分窗口名稱和大小
    IFS=':' read -r name size <<< "$window"

    echo "--------------------------------------------------------------------------------"
    echo "[$current/$total] 執行窗口: $name (${size} days)"
    echo "--------------------------------------------------------------------------------"
    echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""

    # 執行優化
    python script/gurobi/omega_gurobi_daily.py "$name" "$size"

    exit_code=$?

    if [ $exit_code -eq 0 ]; then
        echo ""
        echo "✓ 窗口 $name 完成"
        echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
    else
        echo ""
        echo "✗ 窗口 $name 失敗 (exit code: $exit_code)"
        echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
        # 不中斷，繼續執行下一個窗口
    fi

    echo ""
done

echo "================================================================================"
echo "所有窗口執行完畢"
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "================================================================================"
echo ""
echo "結果保存於: results/gurobi/daily/"
ls -lh results/gurobi/daily/*.xlsx 2>/dev/null || echo "沒有找到輸出檔案"
echo ""
