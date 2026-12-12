#!/bin/bash
# CVaR Gurobi 全窗口執行腳本
# 執行 5 個窗口：60d, 120d, 240d, 600d, 1200d

echo "================================================================================================"
echo "CVaR Portfolio Optimization (Gurobi) - 全窗口執行"
echo "================================================================================================"
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 切換到腳本目錄
cd ~/lab/lingo-to-cuopt-parser/script/gurobi/

# 定義窗口
WINDOWS=("60d 60" "120d 120" "240d 240" "600d 600" "1200d 1200")

# 總開始時間
TOTAL_START=$(date +%s)

# 依序執行每個窗口
for window_config in "${WINDOWS[@]}"; do
    # 解析窗口名稱和大小
    window_name=$(echo $window_config | cut -d' ' -f1)
    window_size=$(echo $window_config | cut -d' ' -f2)

    echo ""
    echo "================================================================================"
    echo "執行窗口: $window_name ($window_size days)"
    echo "================================================================================"
    echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""

    # 執行優化
    WINDOW_START=$(date +%s)
    python3 cvar_gurobi_daily.py $window_name $window_size 2>&1 | tee "../../results/gurobi/daily/cvar_${window_name}_execution.log"
    EXIT_CODE=$?
    WINDOW_END=$(date +%s)
    WINDOW_TIME=$((WINDOW_END - WINDOW_START))

    echo ""
    if [ $EXIT_CODE -eq 0 ]; then
        echo "✅ $window_name 完成 - 耗時: $((WINDOW_TIME / 60)) 分 $((WINDOW_TIME % 60)) 秒"
    else
        echo "❌ $window_name 失敗 (Exit code: $EXIT_CODE)"
    fi
    echo "================================================================================"
done

# 總結
TOTAL_END=$(date +%s)
TOTAL_TIME=$((TOTAL_END - TOTAL_START))

echo ""
echo "================================================================================================"
echo "✅ 所有窗口執行完成！"
echo "================================================================================================"
echo "總耗時: $((TOTAL_TIME / 3600)) 小時 $(((TOTAL_TIME % 3600) / 60)) 分 $((TOTAL_TIME % 60)) 秒"
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "結果位置: ~/lab/lingo-to-cuopt-parser/results/gurobi/daily/cvar_gurobi_*.xlsx"
echo "================================================================================================"
