#!/bin/bash
# CVaR 大窗口測試 (2400d, 4800d)
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/cvar_large_windows_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "CVaR 大窗口測試 (2400d, 4800d)"
echo "=========================================="
echo "開始: $(date '+%Y-%m-%d %H:%M:%S')"
echo "日誌: ${LOG_DIR}"
echo ""

for WINDOW in 2400 4800; do
    echo "=========================================="
    echo "窗口: ${WINDOW}d"
    echo "=========================================="
    
    # cuOpt
    echo "[1/3] cuOpt ${WINDOW}d 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_cuopt_sliding_window.py ${WINDOW} > "${LOG_DIR}/cuopt_${WINDOW}d.log" 2>&1
    CUOPT_EXIT=$?
    if [ $CUOPT_EXIT -eq 0 ]; then
        echo "      cuOpt ${WINDOW}d 完成: $(date '+%H:%M:%S') ✓"
    else
        echo "      cuOpt ${WINDOW}d 失敗: $(date '+%H:%M:%S') ✗"
    fi
    
    # cuOpt Warm Start
    echo "[2/3] cuOpt Warm Start ${WINDOW}d 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_cuopt_warmstart.py ${WINDOW} > "${LOG_DIR}/warmstart_${WINDOW}d.log" 2>&1
    WS_EXIT=$?
    if [ $WS_EXIT -eq 0 ]; then
        echo "      Warm Start ${WINDOW}d 完成: $(date '+%H:%M:%S') ✓"
    else
        echo "      Warm Start ${WINDOW}d 失敗: $(date '+%H:%M:%S') ✗"
    fi
    
    # Gurobi
    echo "[3/3] Gurobi ${WINDOW}d 開始: $(date '+%H:%M:%S')"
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
