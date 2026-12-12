#!/bin/bash
"""
Mean-CVaR 完整測試 - 所有數據集、所有方法
測試: Gurobi, cuOpt, cuOpt Warm Start
數據集: Russell 3000, S&P 500
窗口: 60d, 120d, 240d, 600d, 1200d
"""

set -o pipefail

echo "================================================================================"
echo "  Mean-CVaR 完整測試套件"
echo "================================================================================"
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 數據集和窗口配置
DATASETS=("russell3000" "sp500")
WINDOWS=(60 120 240 600 1200)

# 測試計數器
total_tests=0
completed_tests=0
failed_tests=0

# 1. Gurobi 測試
echo "================================================================================"
echo "階段 1/3: Gurobi 滑動窗口測試"
echo "================================================================================"
echo ""

for dataset in "${DATASETS[@]}"; do
    for window in "${WINDOWS[@]}"; do
        total_tests=$((total_tests + 1))
        echo "[Test $total_tests] Gurobi - $dataset - ${window}d"
        
        python3 script/mean-cvar/gurobi/mean_cvar_gurobi_sliding.py $window --dataset $dataset
        
        if [ $? -eq 0 ]; then
            completed_tests=$((completed_tests + 1))
            echo "  ✓ 成功"
        else
            failed_tests=$((failed_tests + 1))
            echo "  ✗ 失敗"
        fi
        echo ""
    done
done

# 2. cuOpt 測試（無 warm start）
echo "================================================================================"
echo "階段 2/3: cuOpt 滑動窗口測試（無 Warm Start）"
echo "================================================================================"
echo ""

for dataset in "${DATASETS[@]}"; do
    for window in "${WINDOWS[@]}"; do
        total_tests=$((total_tests + 1))
        echo "[Test $total_tests] cuOpt - $dataset - ${window}d"
        
        python3 script/mean-cvar/cuopt/mean_cvar_cuopt_sliding.py $window --dataset $dataset
        
        if [ $? -eq 0 ]; then
            completed_tests=$((completed_tests + 1))
            echo "  ✓ 成功"
        else
            failed_tests=$((failed_tests + 1))
            echo "  ✗ 失敗"
        fi
        echo ""
    done
done

# 3. cuOpt Warm Start 測試
echo "================================================================================"
echo "階段 3/3: cuOpt Warm Start 測試"
echo "================================================================================"
echo ""

for dataset in "${DATASETS[@]}"; do
    for window in "${WINDOWS[@]}"; do
        total_tests=$((total_tests + 1))
        echo "[Test $total_tests] cuOpt (Warm Start) - $dataset - ${window}d"
        
        python3 script/mean-cvar/cuopt/mean_cvar_cuopt_warmstart.py $window --dataset $dataset
        
        if [ $? -eq 0 ]; then
            completed_tests=$((completed_tests + 1))
            echo "  ✓ 成功"
        else
            failed_tests=$((failed_tests + 1))
            echo "  ✗ 失敗"
        fi
        echo ""
    done
done

# 總結
echo "================================================================================"
echo "測試完成總結"
echo "================================================================================"
echo "完成時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "總測試數: $total_tests"
echo "成功: $completed_tests"
echo "失敗: $failed_tests"
echo "成功率: $(awk "BEGIN {printf \"%.1f\", $completed_tests/$total_tests*100}")%"
echo ""
echo "結果位置:"
echo "  - results/mean-cvar/russell3000/"
echo "  - results/mean-cvar/sp500/"
echo "================================================================================"
