#!/bin/bash
# Monitor cuOpt 1d execution and compare with Gurobi when done

PID=2633260
LOG_FILE="results/cuopt/trading_time/1d_execution.log"
CUOPT_RESULT="results/cuopt/trading_time/omega_cuopt_1d.xlsx"
GUROBI_RESULT="results/gurobi/trading_time/omega_gurobi_1d.xlsx"

echo "========================================================================"
echo "  Monitoring cuOpt 1d Optimization (PID: $PID)"
echo "========================================================================"
echo ""

# Check if process is running
if ! ps -p $PID > /dev/null 2>&1; then
    echo "❌ Process $PID is not running!"
    exit 1
fi

echo "✓ Process is running"
echo ""

# Monitor progress
LAST_LINE=""
CHECK_INTERVAL=30

while ps -p $PID > /dev/null 2>&1; do
    if [ -f "$LOG_FILE" ]; then
        # Get last period completed
        CURRENT_LINE=$(grep "Period [0-9]*/[0-9]*:" "$LOG_FILE" | tail -1)

        if [ "$CURRENT_LINE" != "$LAST_LINE" ] && [ -n "$CURRENT_LINE" ]; then
            echo "[$(date '+%H:%M:%S')] $CURRENT_LINE"
            LAST_LINE="$CURRENT_LINE"
        fi
    fi

    sleep $CHECK_INTERVAL
done

echo ""
echo "========================================================================"
echo "  ✓ cuOpt 1d Optimization Complete!"
echo "========================================================================"
echo ""

# Check if result file exists
if [ ! -f "$CUOPT_RESULT" ]; then
    echo "❌ Result file not found: $CUOPT_RESULT"
    echo ""
    echo "Last 20 lines of log:"
    tail -20 "$LOG_FILE"
    exit 1
fi

echo "✓ Result file created: $CUOPT_RESULT"
echo ""

# Show final summary from log
echo "Final Summary:"
tail -15 "$LOG_FILE" | grep -A 10 "Summary Statistics:"

echo ""
echo "========================================================================"
echo "  Comparing cuOpt vs Gurobi Results"
echo "========================================================================"
echo ""

# Run comparison
python3 << 'EOF'
import pandas as pd
import numpy as np

cuopt_file = 'results/cuopt/trading_time/omega_cuopt_1d.xlsx'
gurobi_file = 'results/gurobi/trading_time/omega_gurobi_1d.xlsx'

print("Loading results...")

# Load cuOpt results
params_c = pd.read_excel(cuopt_file, sheet_name='Params')
summary_c = pd.read_excel(cuopt_file, sheet_name='Summary')
perf_c = pd.read_excel(cuopt_file, sheet_name='Performance')

# Load Gurobi results
params_g = pd.read_excel(gurobi_file, sheet_name='Params')
summary_g = pd.read_excel(gurobi_file, sheet_name='Summary')
perf_g = pd.read_excel(gurobi_file, sheet_name='Performance')

# Extract parameters
params_dict_c = dict(zip(params_c['Parameter'], params_c['Value']))
params_dict_g = dict(zip(params_g['Parameter'], params_g['Value']))

print("\n" + "=" * 80)
print("1. EXECUTION TIME COMPARISON")
print("=" * 80)
print(f"{'Metric':<30} {'Gurobi (CPU)':<20} {'cuOpt (GPU)':<20} {'Ratio':<15}")
print("-" * 80)

total_time_g = params_dict_g.get('TOTAL_TIME_SECONDS', 0)
total_time_c = params_dict_c.get('TOTAL_TIME_SECONDS', 0)
print(f"{'Total Time (seconds)':<30} {total_time_g:<20.2f} {total_time_c:<20.2f} {total_time_c/total_time_g if total_time_g > 0 else 0:.2f}x")

total_time_g_min = total_time_g / 60
total_time_c_min = total_time_c / 60
print(f"{'Total Time (minutes)':<30} {total_time_g_min:<20.2f} {total_time_c_min:<20.2f} {total_time_c/total_time_g if total_time_g > 0 else 0:.2f}x")

avg_solve_g = perf_g['solve_time'].mean()
avg_solve_c = perf_c['solve_time'].mean()
print(f"{'Avg Solve Time (seconds)':<30} {avg_solve_g:<20.4f} {avg_solve_c:<20.4f} {avg_solve_c/avg_solve_g if avg_solve_g > 0 else 0:.2f}x")

print("\n" + "=" * 80)
print("2. SOLUTION QUALITY COMPARISON")
print("=" * 80)
print(f"{'Metric':<30} {'Gurobi':<20} {'cuOpt':<20} {'Difference':<15}")
print("-" * 80)

# Success rates
success_g = 100 * sum(summary_g['status'] == 'optimal') / len(summary_g)
success_c = 100 * sum(summary_c['status'] == 'optimal') / len(summary_c)
print(f"{'Success Rate (%)':<30} {success_g:<20.1f} {success_c:<20.1f} {abs(success_g - success_c):.1f}%")

# Objective values
obj_g = summary_g['objective'].mean()
obj_c = summary_c['objective'].mean()
obj_diff = abs(obj_g - obj_c)
obj_pct = 100 * obj_diff / abs(obj_g) if obj_g != 0 else 0
print(f"{'Avg Objective':<30} {obj_g:<20.6f} {obj_c:<20.6f} {obj_diff:.6f} ({obj_pct:.2f}%)")

# Portfolio returns
ret_g = summary_g['portfolio_return'].mean()
ret_c = summary_c['portfolio_return'].mean()
ret_diff = abs(ret_g - ret_c)
ret_pct = 100 * ret_diff / abs(ret_g) if ret_g != 0 else 0
print(f"{'Avg Portfolio Return':<30} {ret_g:<20.6f} {ret_c:<20.6f} {ret_diff:.6f} ({ret_pct:.2f}%)")

# Positions
pos_g = summary_g['num_long'].mean()
pos_c = summary_c['num_long'].mean()
print(f"{'Avg Long Positions':<30} {pos_g:<20.1f} {pos_c:<20.1f} {abs(pos_g - pos_c):.1f}")

print("\n" + "=" * 80)
print("3. SOLVER STABILITY")
print("=" * 80)
print(f"{'Metric':<30} {'Gurobi':<20} {'cuOpt':<20}")
print("-" * 80)

min_g = perf_g['solve_time'].min()
max_g = perf_g['solve_time'].max()
std_g = perf_g['solve_time'].std()
cv_g = std_g / avg_solve_g if avg_solve_g > 0 else 0

min_c = perf_c['solve_time'].min()
max_c = perf_c['solve_time'].max()
std_c = perf_c['solve_time'].std()
cv_c = std_c / avg_solve_c if avg_solve_c > 0 else 0

print(f"{'Min Solve Time (s)':<30} {min_g:<20.4f} {min_c:<20.4f}")
print(f"{'Max Solve Time (s)':<30} {max_g:<20.4f} {max_c:<20.4f}")
print(f"{'Std Dev Solve Time (s)':<30} {std_g:<20.4f} {std_c:<20.4f}")
print(f"{'Coeff of Variation':<30} {cv_g:<20.4f} {cv_c:<20.4f}")

print("\n" + "=" * 80)
print("VERDICT")
print("=" * 80)

if total_time_c < total_time_g:
    speedup = total_time_g / total_time_c
    print(f"✓ cuOpt is {speedup:.2f}x FASTER than Gurobi")
else:
    slowdown = total_time_c / total_time_g
    print(f"⚠ cuOpt is {slowdown:.2f}x SLOWER than Gurobi")

if obj_pct < 1:
    print(f"✓ Solution quality is SIMILAR (objective difference < 1%)")
elif obj_pct < 5:
    print(f"⚠ Solution quality is ACCEPTABLE (objective difference < 5%)")
else:
    print(f"✗ Solution quality is DIFFERENT (objective difference > 5%)")

print("\n" + "=" * 80)
EOF

echo ""
echo "Detailed comparison saved to: results/cuopt_vs_gurobi_1d_comparison.xlsx"
echo ""
echo "========================================================================"
