#!/bin/bash
# CVaR Sliding Window 批次執行
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/cvar_sliding_window_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "CVaR Sliding Window 批次執行"
echo "=========================================="
echo "開始: $(date '+%Y-%m-%d %H:%M:%S')"
echo "窗口: 60d, 120d, 240d, 600d, 1200d"
echo "日誌: ${LOG_DIR}"
echo ""

for WINDOW in 60 120 240 600 1200; do
    echo "[${WINDOW}d] cuOpt 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_cuopt_sliding_window.py ${WINDOW} > "${LOG_DIR}/cuopt_${WINDOW}d.log" 2>&1
    echo "[${WINDOW}d] cuOpt 完成: $(date '+%H:%M:%S')"

    echo "[${WINDOW}d] Gurobi 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_gurobi_sliding_window.py ${WINDOW} > "${LOG_DIR}/gurobi_${WINDOW}d.log" 2>&1
    echo "[${WINDOW}d] Gurobi 完成: $(date '+%H:%M:%S')"
    echo ""
done

echo "=========================================="
echo "完成: $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="
