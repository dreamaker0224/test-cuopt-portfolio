#!/bin/bash
# Monitor MAD optimization progress

echo "════════════════════════════════════════════════════════════════"
echo "  MAD Optimization Progress Monitor"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Find the latest log file
LATEST_LOG=$(ls -t logs/MAD_comparison_*.log 2>/dev/null | head -1)

if [ -z "$LATEST_LOG" ]; then
    echo "No log file found yet..."
    exit 1
fi

echo "Monitoring: $LATEST_LOG"
echo ""

# Show last 30 lines
tail -30 "$LATEST_LOG"

echo ""
echo "────────────────────────────────────────────────────────────────"

# Check result files
echo "Result files:"
if [ -f "results/gurobi/MAD/mad_gurobi_1d.xlsx" ]; then
    echo "  ✓ Gurobi: $(ls -lh results/gurobi/MAD/mad_gurobi_1d.xlsx | awk '{print $5}')"
else
    echo "  ⏳ Gurobi: Not ready yet"
fi

if [ -f "results/cuopt/MAD/mad_cuopt_1d.xlsx" ]; then
    echo "  ✓ cuOpt:  $(ls -lh results/cuopt/MAD/mad_cuopt_1d.xlsx | awk '{print $5}')"
else
    echo "  ⏳ cuOpt:  Not ready yet"
fi

echo ""
echo "Use: tail -f $LATEST_LOG  (to follow in real-time)"
echo ""
