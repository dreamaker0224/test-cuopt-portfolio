#!/bin/bash
# Parallel execution script for cuOpt portfolio optimization
# GPU-accelerated version using NVIDIA cuOpt

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║   Omega Portfolio Optimization - cuOpt GPU (Parallel Execution)      ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

# Configuration
RESULTS_DIR="results/cuopt/trading_time"
mkdir -p "$RESULTS_DIR"
LOG_FILE="$RESULTS_DIR/parallel_execution.log"

# Window configurations
declare -A WINDOWS
WINDOWS=(
    ["1d"]=7      # 1 trading day
    ["1w"]=35     # 5 trading days
    ["1m"]=140    # 20 trading days
    ["3m"]=420    # 60 trading days
    ["1y"]=1680   # 240 trading days
)

echo "System Resources:" | tee "$LOG_FILE"
echo "  CPU Cores: $(nproc)" | tee -a "$LOG_FILE"
echo "  Available Memory: $(free -h | grep Mem | awk '{print $7}')" | tee -a "$LOG_FILE"
echo "  GPU Info:" | tee -a "$LOG_FILE"
if command -v nvidia-smi &> /dev/null; then
    nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader | while read line; do
        echo "    $line" | tee -a "$LOG_FILE"
    done
else
    echo "    nvidia-smi not found - GPU detection skipped" | tee -a "$LOG_FILE"
fi
echo "" | tee -a "$LOG_FILE"

echo "Starting parallel optimization with cuOpt GPU at $(date)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Function to run single optimization
run_optimization() {
    local window_name=$1
    local window_size=$2
    local output_file="$RESULTS_DIR/omega_cuopt_${window_name}.xlsx"
    local log_file="$RESULTS_DIR/${window_name}_execution.log"

    echo "[$window_name] Starting cuOpt GPU optimization (Period=$window_size)..." | tee -a "$LOG_FILE"

    local start_time=$(date +%s)

    python3 script/cuopt/omega_cuopt_parameterized.py "$window_name" "$window_size" > "$log_file" 2>&1
    local exit_code=$?

    local end_time=$(date +%s)
    local duration=$((end_time - start_time))

    if [ $exit_code -eq 0 ]; then
        echo "[$window_name] ✓ Completed in ${duration}s ($((duration/60))m)" | tee -a "$LOG_FILE"
        return 0
    else
        echo "[$window_name] ✗ Failed with exit code $exit_code" | tee -a "$LOG_FILE"
        return 1
    fi
}

# Export function for parallel execution
export -f run_optimization
export RESULTS_DIR
export LOG_FILE

# Start all optimizations in parallel using background processes
PIDS=()
TOTAL_START=$(date +%s)

echo "Launching 5 parallel cuOpt GPU optimization tasks..." | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

for window_name in "1d" "1w" "1m" "3m" "1y"; do
    window_size=${WINDOWS[$window_name]}
    run_optimization "$window_name" "$window_size" &
    PIDS+=($!)
    echo "  ✓ Launched $window_name (PID: ${PIDS[-1]})" | tee -a "$LOG_FILE"
done

echo "" | tee -a "$LOG_FILE"
echo "All tasks launched. Waiting for completion..." | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Wait for all processes and track results
SUCCESS_COUNT=0
FAIL_COUNT=0

for i in "${!PIDS[@]}"; do
    pid=${PIDS[$i]}
    wait $pid
    exit_code=$?

    if [ $exit_code -eq 0 ]; then
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
done

TOTAL_END=$(date +%s)
TOTAL_DURATION=$((TOTAL_END - TOTAL_START))

echo "" | tee -a "$LOG_FILE"
echo "╔══════════════════════════════════════════════════════════════════════╗" | tee -a "$LOG_FILE"
echo "║                  Parallel Execution Summary (cuOpt GPU)               ║" | tee -a "$LOG_FILE"
echo "╚══════════════════════════════════════════════════════════════════════╝" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"
echo "  Total windows: 5" | tee -a "$LOG_FILE"
echo "  Successful: $SUCCESS_COUNT" | tee -a "$LOG_FILE"
echo "  Failed: $FAIL_COUNT" | tee -a "$LOG_FILE"
echo "  Total time: ${TOTAL_DURATION}s ($((TOTAL_DURATION / 60)) minutes)" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"
echo "  Results directory: $RESULTS_DIR/" | tee -a "$LOG_FILE"
echo "  Log file: $LOG_FILE" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# List completed files
echo "Completed files:" | tee -a "$LOG_FILE"
ls -lh "$RESULTS_DIR"/*.xlsx 2>/dev/null | awk '{print "  "$9" ("$5")"}' | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Generate comparison summary if all succeeded
if [ $SUCCESS_COUNT -eq 5 ]; then
    echo "Generating comparison summary..." | tee -a "$LOG_FILE"

    python3 << 'EOF'
import pandas as pd
import os

results_dir = 'results/cuopt/trading_time'
windows = ['1d', '1w', '1m', '3m', '1y']
window_names = {
    '1d': '1 Day (7h)',
    '1w': '1 Week (35h)',
    '1m': '1 Month (140h)',
    '3m': '3 Months (420h)',
    '1y': '1 Year (1680h)'
}

print("\n" + "=" * 90)
print("COMPARISON SUMMARY - cuOpt GPU Trading Time Based Windows")
print("=" * 90 + "\n")

comparison_data = []
for window in windows:
    filepath = f'{results_dir}/omega_cuopt_{window}.xlsx'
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
                'Avg_Positions': summary['num_long'].mean(),
            })
        except Exception as e:
            print(f"⚠ Warning: {filepath}: {e}")

if comparison_data:
    df = pd.DataFrame(comparison_data)
    print(df.to_string(index=False))

    comparison_file = f'{results_dir}/comparison_summary.xlsx'
    df.to_excel(comparison_file, index=False)
    print(f"\n✓ Comparison saved to: {comparison_file}")
else:
    print("No results to compare.")
EOF
fi

echo "" | tee -a "$LOG_FILE"
echo "╔══════════════════════════════════════════════════════════════════════╗" | tee -a "$LOG_FILE"
echo "║                    All Tasks Complete! (cuOpt GPU)                    ║" | tee -a "$LOG_FILE"
echo "╚══════════════════════════════════════════════════════════════════════╝" | tee -a "$LOG_FILE"
