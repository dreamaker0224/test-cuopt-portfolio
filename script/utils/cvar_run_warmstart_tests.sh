#!/bin/bash
# CVaR Warm Start 測試 - 所有窗口
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/cvar_warmstart_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "CVaR Warm Start 測試"
echo "=========================================="
echo "開始: $(date '+%Y-%m-%d %H:%M:%S')"
echo "窗口: 60d, 120d, 240d, 600d, 1200d"
echo "日誌: ${LOG_DIR}"
echo ""

for WINDOW in 60 120 240 600 1200; do
    echo "[${WINDOW}d] 🔥 Warm Start 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_cuopt_warmstart.py ${WINDOW} > "${LOG_DIR}/warmstart_${WINDOW}d.log" 2>&1
    echo "[${WINDOW}d] 🔥 Warm Start 完成: $(date '+%H:%M:%S')"
    echo ""
done

echo "=========================================="
echo "完成: $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="
