#!/bin/bash
# Real-time monitor for cuOpt 1d execution (single instance, no parallel)

PID=3039013
LOG_FILE="results/cuopt/trading_time/1d_execution.log"
RESULT_FILE="results/cuopt/trading_time/omega_cuopt_1d.xlsx"

echo "════════════════════════════════════════════════════════════════"
echo "  cuOpt 1d Optimization Monitor (Single Instance)"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "PID: $PID"
echo "Log: $LOG_FILE"
echo "Expected periods: 5066"
echo ""

# Check if process exists
if ! ps -p $PID > /dev/null 2>&1; then
    echo "❌ Process $PID not found!"
    exit 1
fi

echo "✓ Process is running"
echo ""
echo "Progress updates (every 30 seconds):"
echo "────────────────────────────────────────────────────────────────"

LAST_COUNT=0
START_TIME=$(date +%s)

while ps -p $PID > /dev/null 2>&1; do
    if [ -f "$LOG_FILE" ]; then
        # Count completed optimizations
        CURRENT_COUNT=$(grep -c "Optimal solution found" "$LOG_FILE" 2>/dev/null || echo "0")

        if [ "$CURRENT_COUNT" -gt "$LAST_COUNT" ]; then
            CURRENT_TIME=$(date +%s)
            ELAPSED=$((CURRENT_TIME - START_TIME))

            if [ $CURRENT_COUNT -gt 0 ]; then
                AVG_TIME=$(echo "scale=2; $ELAPSED / $CURRENT_COUNT" | bc)
                REMAINING=$((5066 - CURRENT_COUNT))
                EST_REMAINING=$(echo "scale=0; $AVG_TIME * $REMAINING / 60" | bc)
                PERCENT=$(echo "scale=2; $CURRENT_COUNT * 100 / 5066" | bc)

                echo "[$(date '+%H:%M:%S')] Period $CURRENT_COUNT/5066 ($PERCENT%) | Avg: ${AVG_TIME}s/period | ETA: ${EST_REMAINING}min"
            else
                echo "[$(date '+%H:%M:%S')] Starting..."
            fi

            LAST_COUNT=$CURRENT_COUNT
        fi
    fi

    sleep 30
done

END_TIME=$(date +%s)
TOTAL_ELAPSED=$((END_TIME - START_TIME))
TOTAL_MIN=$((TOTAL_ELAPSED / 60))

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Process Completed"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Final count
FINAL_COUNT=$(grep -c "Optimal solution found" "$LOG_FILE" 2>/dev/null || echo "0")
echo "Completed periods: $FINAL_COUNT/5066"
echo "Total time: ${TOTAL_MIN} minutes (${TOTAL_ELAPSED}s)"

if [ "$FINAL_COUNT" -gt 0 ]; then
    AVG_FINAL=$(echo "scale=3; $TOTAL_ELAPSED / $FINAL_COUNT" | bc)
    echo "Average time per period: ${AVG_FINAL}s"
fi

# Check for result file
echo ""
if [ -f "$RESULT_FILE" ]; then
    FILE_SIZE=$(ls -lh "$RESULT_FILE" | awk '{print $5}')
    echo "✓ Result file created: $RESULT_FILE ($FILE_SIZE)"

    # Show summary from log
    echo ""
    echo "Summary from log:"
    tail -20 "$LOG_FILE" | grep -A 10 "Summary Statistics:"
else
    echo "❌ Result file not found"
    echo ""
    echo "Last 20 lines of log:"
    tail -20 "$LOG_FILE"
fi

# Check exit reason
if [ "$FINAL_COUNT" -lt 5066 ]; then
    echo ""
    echo "⚠️  WARNING: Execution incomplete"
    echo "   Completed: $FINAL_COUNT/5066 ($(echo "scale=1; $FINAL_COUNT * 100 / 5066" | bc)%)"
    echo ""
    echo "Checking for errors..."
    if grep -q "Segmentation fault\|MemoryError\|killed\|error\|Error" "$LOG_FILE"; then
        echo "Errors found in log:"
        grep -i "error\|killed\|fault" "$LOG_FILE" | tail -5
    fi
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
