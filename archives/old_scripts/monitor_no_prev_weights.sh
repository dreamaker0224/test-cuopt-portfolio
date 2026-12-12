#!/bin/bash
while true; do
    echo "========================================" 
    echo "時間: $(date '+%Y-%m-%d %H:%M:%S')"
    
    # GPU 狀態
    echo ""
    echo "GPU 狀態:"
    nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader -i 0
    
    # 進程狀態
    echo ""
    if ps aux | grep "run_cuopt_daily_isolated_no_prev_weights" | grep -v grep > /dev/null; then
        echo "✅ 進程運行中"
    else
        echo "❌ 進程已結束"
        break
    fi
    
    # 檢查各窗口進度
    echo ""
    echo "各窗口進度:"
    for window in 60d 120d 240d 600d 1200d; do
        file="results/cuopt/daily_no_prev_weights/omega_cuopt_${window}.xlsx"
        if [ -f "$file" ]; then
            count=$(python3 -c "
import openpyxl
wb = openpyxl.load_workbook('$file')
summary = wb['Summary']
rows = list(summary.iter_rows(min_row=2, values_only=True))
completed = len([r for r in rows if r[0] is not None])
success = len([r for r in rows if r[0] and r[1] in ['Optimal', 'FeasibleFound', 'TimeLimit']])
print(f'{completed},{success}')
" 2>/dev/null)
            if [ -n "$count" ]; then
                completed=$(echo $count | cut -d',' -f1)
                success=$(echo $count | cut -d',' -f2)
                rate=$((success * 100 / completed))
                echo "  $window: $completed periods 完成, 成功率 ${rate}%"
            fi
        fi
    done
    
    echo ""
    sleep 1800  # 30 分鐘
done
