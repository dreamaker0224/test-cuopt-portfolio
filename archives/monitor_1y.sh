#!/bin/bash
# Monitor 1y optimization progress and notify when complete

LOG_FILE="results/gurobi/trading_time/1y_execution.log"
PID=3520195
RESULTS_DIR="results/gurobi/trading_time"

echo "============================================================"
echo "  Monitoring 1y Optimization Task (PID: $PID)"
echo "============================================================"
echo ""

# Check if process is still running
if ! ps -p $PID > /dev/null 2>&1; then
    echo "❌ Process $PID is not running!"
    echo "Task may have completed or crashed."
    exit 1
fi

echo "✓ Process is running"
echo ""

# Monitor loop
LAST_LINE=""
CHECK_INTERVAL=60  # Check every 60 seconds

while ps -p $PID > /dev/null 2>&1; do
    # Get current progress
    if [ -f "$LOG_FILE" ]; then
        CURRENT_LINE=$(grep "Period [0-9]*/[0-9]*:" "$LOG_FILE" | tail -1)

        if [ "$CURRENT_LINE" != "$LAST_LINE" ] && [ -n "$CURRENT_LINE" ]; then
            # Extract period number
            CURRENT_PERIOD=$(echo "$CURRENT_LINE" | grep -oP 'Period \K[0-9]+')
            TOTAL_PERIODS=$(echo "$CURRENT_LINE" | grep -oP 'Period [0-9]+/\K[0-9]+')

            if [ -n "$CURRENT_PERIOD" ] && [ -n "$TOTAL_PERIODS" ]; then
                PERCENT=$(awk "BEGIN {printf \"%.2f\", ($CURRENT_PERIOD/$TOTAL_PERIODS)*100}")

                echo "[$(date '+%H:%M:%S')] Progress: $CURRENT_PERIOD/$TOTAL_PERIODS ($PERCENT%)"
                LAST_LINE="$CURRENT_LINE"
            fi
        fi
    fi

    sleep $CHECK_INTERVAL
done

echo ""
echo "============================================================"
echo "  ✓ 1y Optimization Task Completed!"
echo "============================================================"
echo ""

# Check if output file exists
OUTPUT_FILE="results/gurobi/omega_gurobi_1y.xlsx"
if [ -f "$OUTPUT_FILE" ]; then
    # Move to trading_time directory
    mv "$OUTPUT_FILE" "$RESULTS_DIR/omega_gurobi_1y.xlsx"
    echo "✓ Results moved to $RESULTS_DIR/omega_gurobi_1y.xlsx"
fi

# Show final log summary
echo ""
echo "Final execution summary:"
tail -15 "$LOG_FILE"

echo ""
echo "============================================================"
echo "  Generating Complete Comparison Report..."
echo "============================================================"
echo ""

# Generate comparison summary using the embedded Python script
python3 << 'EOF'
import pandas as pd
import os

results_dir = 'results/gurobi/trading_time'
windows = ['1d', '1w', '1m', '3m', '1y']
window_names = {
    '1d': '1 Day (7h)',
    '1w': '1 Week (35h)',
    '1m': '1 Month (140h)',
    '3m': '3 Months (420h)',
    '1y': '1 Year (1680h)'
}

print("\n" + "=" * 100)
print(" " * 25 + "COMPLETE COMPARISON SUMMARY - All 5 Windows")
print("=" * 100 + "\n")

comparison_data = []
for window in windows:
    filepath = f'{results_dir}/omega_gurobi_{window}.xlsx'
    if os.path.exists(filepath):
        try:
            params = pd.read_excel(filepath, sheet_name='Params')
            summary = pd.read_excel(filepath, sheet_name='Summary')
            performance = pd.read_excel(filepath, sheet_name='Performance')

            param_dict = dict(zip(params['Parameter'], params['Value']))

            comparison_data.append({
                'Window': window_names[window],
                'Period': int(param_dict.get('PERIOD', 0)),
                'Opt_Periods': int(param_dict.get('NUM_PERIODS', 0)),
                'Time_min': param_dict.get('TOTAL_TIME_SECONDS', 0) / 60,
                'Avg_Solve_s': performance['solve_time'].mean(),
                'Success': f"{100*sum(summary['status']=='optimal')/len(summary):.1f}%",
                'Avg_Obj': summary['objective'].mean(),
                'Avg_Return': summary['portfolio_return'].mean(),
                'Avg_Positions': summary['num_long'].mean(),
            })
            print(f"✓ Loaded: {window_names[window]}")
        except Exception as e:
            print(f"⚠ Warning loading {filepath}: {e}")
    else:
        print(f"✗ Missing: {window_names[window]}")

if comparison_data:
    df = pd.DataFrame(comparison_data)
    print("\n" + "=" * 100)
    print(df.to_string(index=False))
    print("=" * 100 + "\n")

    comparison_file = f'{results_dir}/comparison_summary_complete.xlsx'
    df.to_excel(comparison_file, index=False)
    print(f"✓ Complete comparison saved to: {comparison_file}")
    print("")
else:
    print("No results to compare.")
EOF

echo ""
echo "============================================================"
echo "  🎉 ALL TASKS COMPLETE!"
echo "============================================================"
echo ""
echo "All results available in: $RESULTS_DIR/"
ls -lh "$RESULTS_DIR"/*.xlsx
echo ""
