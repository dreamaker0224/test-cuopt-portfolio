#!/bin/bash
################################################################################
# Sequential Batch Execution Script for Omega Portfolio Optimization
# Strategy: Run windows sequentially, each using all 20 CPU threads
# Total Resource Usage: 20 threads per window (100% CPU utilization)
################################################################################

set -e  # Exit on error

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PYTHON_SCRIPT="$SCRIPT_DIR/omega_gurobi_parameterized.py"
LOG_DIR="$PROJECT_ROOT/results/gurobi/trading_time/logs"
RESULTS_DIR="$PROJECT_ROOT/results/gurobi/trading_time"

# Create directories
mkdir -p "$LOG_DIR"
mkdir -p "$RESULTS_DIR"

# Window configurations (trading time based)
# Format: window_name:period_hours
declare -a WINDOWS=(
    "1d:7"      # 1 day = 7 hours
    "1w:35"     # 1 week = 5 days × 7 hours
    "1m:140"    # 1 month = 20 days × 7 hours
    "3m:420"    # 3 months = 60 days × 7 hours
    "1y:1680"   # 1 year = 240 days × 7 hours
)

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "================================================================================"
echo "  Sequential Omega Portfolio Optimization - Trading Time Windows"
echo "================================================================================"
echo ""
echo "Strategy: Sequential Execution with Maximum Resources"
echo "  - Windows run one at a time (sequential)"
echo "  - Each window uses all 20 CPU threads"
echo "  - Total CPU utilization: 20/20 threads (100%)"
echo ""
echo "Windows to process: ${#WINDOWS[@]}"
for window_config in "${WINDOWS[@]}"; do
    IFS=':' read -r window_name period <<< "$window_config"
    echo "  - $window_name (${period} hours)"
done
echo ""
echo "================================================================================"
echo ""

# Record start time
OVERALL_START=$(date +%s)

# Sequential execution
WINDOW_NUM=0
for window_config in "${WINDOWS[@]}"; do
    WINDOW_NUM=$((WINDOW_NUM + 1))
    IFS=':' read -r window_name period <<< "$window_config"

    echo ""
    echo "${BLUE}[${WINDOW_NUM}/${#WINDOWS[@]}] Processing window: ${window_name} (${period} hours)${NC}"
    echo "--------------------------------------------------------------------------------"

    LOG_FILE="$LOG_DIR/${window_name}_execution.log"
    START_TIME=$(date +%s)

    # Run optimization
    echo "Command: python3 $PYTHON_SCRIPT $window_name $period"
    echo "Threads: 20 (all CPU cores)"
    echo "Log file: $LOG_FILE"
    echo ""

    if python3 "$PYTHON_SCRIPT" "$window_name" "$period" 2>&1 | tee "$LOG_FILE"; then
        END_TIME=$(date +%s)
        ELAPSED=$((END_TIME - START_TIME))
        MINUTES=$((ELAPSED / 60))
        SECONDS=$((ELAPSED % 60))

        echo ""
        echo "${GREEN}✓ Window ${window_name} completed successfully${NC}"
        echo "  Execution time: ${MINUTES}m ${SECONDS}s"

        # Check if output file exists
        OUTPUT_FILE="$RESULTS_DIR/omega_gurobi_${window_name}.xlsx"
        if [ -f "$OUTPUT_FILE" ]; then
            FILE_SIZE=$(du -h "$OUTPUT_FILE" | cut -f1)
            echo "  Output file: $OUTPUT_FILE (${FILE_SIZE})"
        fi
    else
        END_TIME=$(date +%s)
        ELAPSED=$((END_TIME - START_TIME))
        MINUTES=$((ELAPSED / 60))
        SECONDS=$((ELAPSED % 60))

        echo ""
        echo "${RED}✗ Window ${window_name} failed${NC}"
        echo "  Execution time: ${MINUTES}m ${SECONDS}s"
        echo "  Check log: $LOG_FILE"
        echo ""
        echo "${YELLOW}Continuing with remaining windows...${NC}"
    fi

    echo "--------------------------------------------------------------------------------"
done

# Calculate total time
OVERALL_END=$(date +%s)
TOTAL_ELAPSED=$((OVERALL_END - OVERALL_START))
TOTAL_MINUTES=$((TOTAL_ELAPSED / 60))
TOTAL_SECONDS=$((TOTAL_ELAPSED % 60))

echo ""
echo "================================================================================"
echo "  All Windows Completed"
echo "================================================================================"
echo "Total execution time: ${TOTAL_MINUTES}m ${TOTAL_SECONDS}s"
echo ""
echo "Results directory: $RESULTS_DIR"
echo "Logs directory: $LOG_DIR"
echo ""

# Summary of results
echo "Result files:"
for window_config in "${WINDOWS[@]}"; do
    IFS=':' read -r window_name period <<< "$window_config"
    OUTPUT_FILE="$RESULTS_DIR/omega_gurobi_${window_name}.xlsx"
    if [ -f "$OUTPUT_FILE" ]; then
        FILE_SIZE=$(du -h "$OUTPUT_FILE" | cut -f1)
        echo "  ${GREEN}✓${NC} ${window_name}: $OUTPUT_FILE (${FILE_SIZE})"
    else
        echo "  ${RED}✗${NC} ${window_name}: Missing"
    fi
done

echo ""
echo "================================================================================"
