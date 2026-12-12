#!/bin/bash
"""
Mean-CVaR cuOpt - 批次測試所有窗口
測試窗口: 60d, 120d, 240d, 600d, 1200d
時間限制: 30分鐘/期
風險厭惡係數 λ: 0.5
CVaR 置信水平 α: 0.95
算法: PDLP (Stable2)
Threads: 19
"""

# 確保管道中的任何錯誤都被捕獲
set -o pipefail

SCRIPT_DIR="script/mean-cvar/cuopt"
RESULTS_DIR="results/mean-cvar/cuopt"
LOG_DIR="results/mean-cvar/cuopt/logs"

# Create directories
mkdir -p "$RESULTS_DIR"
mkdir -p "$LOG_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
SUMMARY_FILE="$RESULTS_DIR/summary_$TIMESTAMP.txt"

echo "================================================================================"
echo "  Mean-CVaR cuOpt - 批次測試"
echo "================================================================================"
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "時間限制: 1800秒 (30分鐘)"
echo "最低回報: 0.0001 (0.01%)"
echo "風險厭惡係數 λ: 0.5"
echo "CVaR 置信水平 α: 0.95"
echo "算法: PDLP (Stable2)"
echo "Threads: 19"
echo ""

# Window sizes
WINDOWS=("60d" "120d" "240d" "600d" "1200d")

# Initialize summary
echo "Mean-CVaR cuOpt - 測試總結" > "$SUMMARY_FILE"
echo "================================================================================" >> "$SUMMARY_FILE"
echo "測試時間: $(date '+%Y-%m-%d %H:%M:%S')" >> "$SUMMARY_FILE"
echo "算法: PDLP (Stable2)" >> "$SUMMARY_FILE"
echo "風險厭惡係數 λ: 0.5" >> "$SUMMARY_FILE"
echo "CVaR 置信水平 α: 0.95" >> "$SUMMARY_FILE"
echo "Threads: 19" >> "$SUMMARY_FILE"
echo "" >> "$SUMMARY_FILE"
echo "窗口 | 狀態 | 時間(s) | Exit Code | 可行解" >> "$SUMMARY_FILE"
echo "------|------|---------|-----------|-------" >> "$SUMMARY_FILE"

# Run each window size
for ((i=0; i<${#WINDOWS[@]}; i++)); do
    WINDOW="${WINDOWS[$i]}"

    echo ""
    echo "================================================================================"
    echo "[$(($i+1))/${#WINDOWS[@]}] 測試窗口: $WINDOW"
    echo "================================================================================"

    LOG_FILE="$LOG_DIR/mean_cvar_cuopt_${WINDOW}_${TIMESTAMP}.log"

    # 記錄開始時間
    echo "========== 開始時間: $(date '+%Y-%m-%d %H:%M:%S') ==========" | tee -a "$LOG_FILE"

    START_TIME=$(date +%s)

    python3 script/mean-cvar/cuopt/mean_cvar_cuopt.py "$WINDOW" 2>&1 | tee -a "$LOG_FILE"
    EXIT_CODE=$?

    END_TIME=$(date +%s)
    ELAPSED=$((END_TIME - START_TIME))

    # 記錄結束時間和退出碼
    {
        echo ""
        echo "========== 結束時間: $(date '+%Y-%m-%d %H:%M:%S') =========="
        echo "Exit Code: $EXIT_CODE"
        echo "耗時: ${ELAPSED}s"
        echo ""
    } | tee -a "$LOG_FILE"

    if [ $EXIT_CODE -eq 0 ]; then
        echo "✓ $WINDOW 完成 (耗時: ${ELAPSED}s)" | tee -a "$LOG_FILE"
        echo "$WINDOW | 成功 | ${ELAPSED} | $EXIT_CODE | ✓" >> "$SUMMARY_FILE"
    else
        echo "✗ $WINDOW 失敗 (exit code: $EXIT_CODE)" | tee -a "$LOG_FILE"
        # 記錄系統日誌中的錯誤（如 segfault）
        {
            echo "========== 系統日誌 =========="
            dmesg | tail -10
            echo "============================="
        } | tee -a "$LOG_FILE"
        echo "$WINDOW | 失敗 | ${ELAPSED} | $EXIT_CODE | ✗" >> "$SUMMARY_FILE"
    fi

    echo ""
done

echo ""
echo "================================================================================"
echo "所有測試完成"
echo "================================================================================"
echo "完成時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "結果位置:"
echo "  - 詳細結果: $RESULTS_DIR/"
echo "  - 日誌: $LOG_DIR/"
echo "  - 總結: $SUMMARY_FILE"
echo ""
