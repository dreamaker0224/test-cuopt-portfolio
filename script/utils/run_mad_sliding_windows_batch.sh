#!/bin/bash
# MAD 模型滑動窗口測試 - 批次執行腳本
# 測試 5 個窗口 (60d, 120d, 240d, 600d, 1200d)
# 每個窗口用 Gurobi 和 cuOpt 各測試一次
# 時間限制：30 分鐘/測試

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/mad_sliding_windows_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "MAD 滑動窗口測試批次執行"
echo "=========================================="
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "測試窗口: 60d, 120d, 240d, 600d, 1200d"
echo "每個窗口測試 Gurobi 和 cuOpt"
echo "時間限制: 30 分鐘/測試"
echo "日誌目錄: ${LOG_DIR}"
echo ""

# 測試窗口列表
WINDOWS=("60d" "120d" "240d" "600d" "1200d")

# 測試計數器
TOTAL_TESTS=$((${#WINDOWS[@]} * 2))
CURRENT_TEST=0

# 執行所有測試
for WINDOW in "${WINDOWS[@]}"; do
    echo "=========================================="
    echo "窗口: ${WINDOW}"
    echo "=========================================="

    # cuOpt 測試
    CURRENT_TEST=$((CURRENT_TEST + 1))
    echo ""
    echo "[${CURRENT_TEST}/${TOTAL_TESTS}] 執行 cuOpt ${WINDOW}..."
    echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"

    CUOPT_LOG="${LOG_DIR}/cuopt_${WINDOW}.log"
    python3 test_mad_cuopt_${WINDOW}_30min.py > "${CUOPT_LOG}" 2>&1
    CUOPT_EXIT=$?

    echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
    if [ $CUOPT_EXIT -eq 0 ]; then
        echo "✅ cuOpt ${WINDOW} 完成"
    else
        echo "❌ cuOpt ${WINDOW} 失敗 (exit code: $CUOPT_EXIT)"
    fi
    echo "日誌: ${CUOPT_LOG}"

    # Gurobi 測試
    CURRENT_TEST=$((CURRENT_TEST + 1))
    echo ""
    echo "[${CURRENT_TEST}/${TOTAL_TESTS}] 執行 Gurobi ${WINDOW}..."
    echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"

    GUROBI_LOG="${LOG_DIR}/gurobi_${WINDOW}.log"
    python3 test_mad_gurobi_${WINDOW}_30min.py > "${GUROBI_LOG}" 2>&1
    GUROBI_EXIT=$?

    echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
    if [ $GUROBI_EXIT -eq 0 ]; then
        echo "✅ Gurobi ${WINDOW} 完成"
    else
        echo "❌ Gurobi ${WINDOW} 失敗 (exit code: $GUROBI_EXIT)"
    fi
    echo "日誌: ${GUROBI_LOG}"

    echo ""
done

echo "=========================================="
echo "所有測試完成"
echo "=========================================="
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "日誌目錄: ${LOG_DIR}"
echo ""

# 生成摘要
echo "測試摘要:" > "${LOG_DIR}/summary.txt"
echo "=========================================" >> "${LOG_DIR}/summary.txt"
echo "" >> "${LOG_DIR}/summary.txt"

for WINDOW in "${WINDOWS[@]}"; do
    echo "窗口: ${WINDOW}" >> "${LOG_DIR}/summary.txt"
    echo "" >> "${LOG_DIR}/summary.txt"

    # cuOpt 結果
    echo "cuOpt ${WINDOW}:" >> "${LOG_DIR}/summary.txt"
    grep -A 10 "📊 Results" "${LOG_DIR}/cuopt_${WINDOW}.log" | head -20 >> "${LOG_DIR}/summary.txt"
    echo "" >> "${LOG_DIR}/summary.txt"

    # Gurobi 結果
    echo "Gurobi ${WINDOW}:" >> "${LOG_DIR}/summary.txt"
    grep -A 10 "📊 Results" "${LOG_DIR}/gurobi_${WINDOW}.log" | head -20 >> "${LOG_DIR}/summary.txt"
    echo "" >> "${LOG_DIR}/summary.txt"
    echo "=========================================" >> "${LOG_DIR}/summary.txt"
    echo "" >> "${LOG_DIR}/summary.txt"
done

echo "摘要已生成: ${LOG_DIR}/summary.txt"
cat "${LOG_DIR}/summary.txt"
