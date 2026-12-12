#!/bin/bash
# CVaR 模型測試 - Russell 3000 數據（1200d 窗口）
# 30 分鐘時間限制，過濾零回報股票

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/cvar_russell3000_1200d_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "CVaR 模型測試 - Russell 3000 (1200d 窗口)"
echo "=========================================="
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "窗口大小: 1200 天"
echo "時間限制: 30 分鐘/測試"
echo "日誌目錄: ${LOG_DIR}"
echo ""

# cuOpt 測試
echo "=========================================="
echo "[1/2] 執行 cuOpt CVaR (1200d)..."
echo "=========================================="
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"

CUOPT_LOG="${LOG_DIR}/cvar_cuopt_1200d.log"
python3 test_cvar_cuopt_filtered_1200d.py > "${CUOPT_LOG}" 2>&1
CUOPT_EXIT=$?

echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
if [ $CUOPT_EXIT -eq 0 ]; then
    echo "✅ cuOpt CVaR 完成"
else
    echo "❌ cuOpt CVaR 失敗 (exit code: $CUOPT_EXIT)"
fi
echo "日誌: ${CUOPT_LOG}"
echo ""

# Gurobi 測試
echo "=========================================="
echo "[2/2] 執行 Gurobi CVaR (1200d)..."
echo "=========================================="
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"

GUROBI_LOG="${LOG_DIR}/cvar_gurobi_1200d.log"
python3 test_cvar_gurobi_filtered_1200d.py > "${GUROBI_LOG}" 2>&1
GUROBI_EXIT=$?

echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
if [ $GUROBI_EXIT -eq 0 ]; then
    echo "✅ Gurobi CVaR 完成"
else
    echo "❌ Gurobi CVaR 失敗 (exit code: $GUROBI_EXIT)"
fi
echo "日誌: ${GUROBI_LOG}"
echo ""

echo "=========================================="
echo "所有測試完成"
echo "=========================================="
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "日誌目錄: ${LOG_DIR}"
echo ""

# 生成簡要摘要
echo "測試摘要:" > "${LOG_DIR}/summary.txt"
echo "==========================================" >> "${LOG_DIR}/summary.txt"
echo "" >> "${LOG_DIR}/summary.txt"

echo "cuOpt CVaR (1200d):" >> "${LOG_DIR}/summary.txt"
grep -A 25 "📊 Results" "${CUOPT_LOG}" | head -30 >> "${LOG_DIR}/summary.txt"
echo "" >> "${LOG_DIR}/summary.txt"

echo "Gurobi CVaR (1200d):" >> "${LOG_DIR}/summary.txt"
grep -A 25 "📊 Results" "${GUROBI_LOG}" | head -30 >> "${LOG_DIR}/summary.txt"
echo "" >> "${LOG_DIR}/summary.txt"

echo "摘要已生成: ${LOG_DIR}/summary.txt"
cat "${LOG_DIR}/summary.txt"
