#!/bin/bash
# 完成剩餘的 600d 和 1200d 測試
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/cvar_remaining_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "CVaR Sliding Window - 完成剩餘測試"
echo "=========================================="
echo "開始: $(date '+%Y-%m-%d %H:%M:%S')"
echo "窗口: 600d, 1200d"
echo "日誌: ${LOG_DIR}"
echo ""

for WINDOW in 600 1200; do
    echo "=========================================="
    echo "窗口: ${WINDOW}d"
    echo "=========================================="
    
    echo "[1/2] cuOpt ${WINDOW}d 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_cuopt_sliding_window.py ${WINDOW} > "${LOG_DIR}/cuopt_${WINDOW}d.log" 2>&1
    CUOPT_EXIT=$?
    
    if [ $CUOPT_EXIT -eq 0 ]; then
        echo "      cuOpt ${WINDOW}d 完成: $(date '+%H:%M:%S') ✓"
    else
        echo "      cuOpt ${WINDOW}d 失敗: $(date '+%H:%M:%S') ✗"
    fi
    
    echo "[2/2] Gurobi ${WINDOW}d 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_gurobi_sliding_window.py ${WINDOW} > "${LOG_DIR}/gurobi_${WINDOW}d.log" 2>&1
    GUROBI_EXIT=$?
    
    if [ $GUROBI_EXIT -eq 0 ]; then
        echo "      Gurobi ${WINDOW}d 完成: $(date '+%H:%M:%S') ✓"
    else
        echo "      Gurobi ${WINDOW}d 失敗: $(date '+%H:%M:%S') ✗"
    fi
    
    echo ""
done

echo "=========================================="
echo "完成: $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="
