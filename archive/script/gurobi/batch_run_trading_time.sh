#!/bin/bash
# Batch execution script for trading-time-based window sizes

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║   Omega Portfolio Optimization - Trading Time Based Windows          ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

# Define window sizes (based on trading days)
declare -A WINDOWS
WINDOWS=(
    ["1d"]=7      # 1 trading day × 7 hours
    ["1w"]=35     # 5 trading days × 7 hours
    ["1m"]=140    # 20 trading days × 7 hours
    ["3m"]=420    # 60 trading days × 7 hours
    ["1y"]=1680   # 240 trading days × 7 hours
)

# Results directory
RESULTS_DIR="results/gurobi/trading_time"
mkdir -p "$RESULTS_DIR"

# Log file
LOG_FILE="$RESULTS_DIR/batch_execution.log"
echo "Batch execution started at $(date)" > "$LOG_FILE"
echo "Configuration: Trading-time-based windows" >> "$LOG_FILE"
echo "  1d = 7h (1 trading day)" >> "$LOG_FILE"
echo "  1w = 35h (5 trading days)" >> "$LOG_FILE"
echo "  1m = 140h (20 trading days)" >> "$LOG_FILE"
echo "  3m = 420h (60 trading days)" >> "$LOG_FILE"
echo "  1y = 1680h (240 trading days)" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"

# Check if we're in the right directory
if [ ! -f "datasets/sp500_2y_hourly_returns.csv" ]; then
    echo "❌ Error: Please run this script from project root directory"
    exit 1
fi

# Execute each window size
TOTAL_START=$(date +%s)
SUCCESS_COUNT=0
FAIL_COUNT=0

for window_name in "1d" "1w" "1m" "3m" "1y"; do
    window_size=${WINDOWS[$window_name]}

    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  Window: $window_name (${window_size} periods)"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""

    START_TIME=$(date +%s)

    # Run optimization
    python3 script/gurobi/omega_gurobi_parameterized.py "$window_name" "$window_size" 2>&1 | tee -a "$LOG_FILE"

    EXIT_CODE=${PIPESTATUS[0]}
    END_TIME=$(date +%s)
    DURATION=$((END_TIME - START_TIME))

    if [ $EXIT_CODE -eq 0 ]; then
        echo "✓ Window $window_name completed successfully in ${DURATION}s" | tee -a "$LOG_FILE"
        # Move result to trading_time directory
        if [ -f "results/gurobi/omega_gurobi_${window_name}.xlsx" ]; then
            mv "results/gurobi/omega_gurobi_${window_name}.xlsx" "$RESULTS_DIR/"
            echo "  ✓ Result moved to $RESULTS_DIR/" | tee -a "$LOG_FILE"
        fi
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo "✗ Window $window_name failed with exit code $EXIT_CODE" | tee -a "$LOG_FILE"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
done

TOTAL_END=$(date +%s)
TOTAL_DURATION=$((TOTAL_END - TOTAL_START))

echo ""
echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║                     Batch Execution Summary                           ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""
echo "  Total windows: $((SUCCESS_COUNT + FAIL_COUNT))"
echo "  Successful: $SUCCESS_COUNT"
echo "  Failed: $FAIL_COUNT"
echo "  Total time: ${TOTAL_DURATION}s ($((TOTAL_DURATION / 60)) minutes)"
echo ""
echo "  Results saved to: $RESULTS_DIR/"
echo "  Log file: $LOG_FILE"
echo ""

# Generate comparison summary
echo "Generating comparison summary..."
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

print("\n" + "=" * 80)
print("COMPARISON SUMMARY - Trading Time Based Windows")
print("=" * 80 + "\n")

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
                'Period_Size': param_dict.get('PERIOD', 'N/A'),
                'Num_Opt_Periods': param_dict.get('NUM_PERIODS', 'N/A'),
                'Total_Time_min': param_dict.get('TOTAL_TIME_SECONDS', 0) / 60,
                'Avg_Solve_Time_s': performance['solve_time'].mean(),
                'Success_Rate': f"{100*sum(summary['status']=='optimal')/len(summary):.1f}%",
                'Avg_Objective': summary['objective'].mean(),
                'Avg_Long_Positions': summary['num_long'].mean(),
                'Avg_Short_Positions': summary['num_short'].mean(),
            })
        except Exception as e:
            print(f"⚠ Warning: Could not read {filepath}: {e}")
    else:
        print(f"⏳ File not found (still processing): {filepath}")

if comparison_data:
    df_comparison = pd.DataFrame(comparison_data)
    print(df_comparison.to_string(index=False))

    # Save comparison
    comparison_file = f'{results_dir}/comparison_summary.xlsx'
    df_comparison.to_excel(comparison_file, index=False)
    print(f"\n✓ Comparison summary saved to: {comparison_file}")
else:
    print("No results to compare yet.")
EOF

echo ""
echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║                        Batch Complete!                                ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""
