#!/bin/bash
# Continuous monitoring for MAD optimization

echo "MAD Optimization Progress Tracker"
echo "Press Ctrl+C to stop monitoring"
echo ""

while true; do
    clear
    echo "════════════════════════════════════════════════════════════════"
    echo "  MAD Optimization Progress - $(date '+%H:%M:%S')"
    echo "════════════════════════════════════════════════════════════════"
    echo ""

    # Check running processes
    GUROBI_PID=$(ps aux | grep "mad_gurobi" | grep -v grep | awk '{print $2}' | head -1)
    CUOPT_PID=$(ps aux | grep "mad_cuopt" | grep -v grep | awk '{print $2}' | head -1)

    echo "Process Status:"
    if [ -n "$GUROBI_PID" ]; then
        echo "  ✓ Gurobi running (PID: $GUROBI_PID)"
    else
        echo "  ○ Gurobi idle/completed"
    fi

    if [ -n "$CUOPT_PID" ]; then
        echo "  ✓ cuOpt running (PID: $CUOPT_PID)"
    else
        echo "  ○ cuOpt idle/completed"
    fi
    echo ""

    # Check result files
    echo "Result Files:"
    if [ -f "results/gurobi/MAD/mad_gurobi_1d.xlsx" ]; then
        SIZE=$(ls -lh results/gurobi/MAD/mad_gurobi_1d.xlsx | awk '{print $5}')
        TIME=$(stat -c %y results/gurobi/MAD/mad_gurobi_1d.xlsx | cut -d'.' -f1)
        echo "  ✓ Gurobi: $SIZE (Modified: $TIME)"
    else
        echo "  ○ Gurobi: Not ready"
    fi

    if [ -f "results/cuopt/MAD/mad_cuopt_1d.xlsx" ]; then
        SIZE=$(ls -lh results/cuopt/MAD/mad_cuopt_1d.xlsx | awk '{print $5}')
        TIME=$(stat -c %y results/cuopt/MAD/mad_cuopt_1d.xlsx | cut -d'.' -f1)
        echo "  ✓ cuOpt: $SIZE (Modified: $TIME)"
    else
        echo "  ○ cuOpt: Not ready"
    fi
    echo ""

    # Show log progress
    echo "Latest Log Entries:"
    echo "────────────────────────────────────────────────────────────────"

    if [ -f "logs/MAD_comparison_final.log" ]; then
        tail -15 logs/MAD_comparison_final.log | grep -E "(Period|Optimal|Time|cuOpt|Gurobi|Complete)" || echo "  No progress updates yet..."
    else
        echo "  No log file found"
    fi

    echo "────────────────────────────────────────────────────────────────"

    # Check if both are done
    if [ -z "$GUROBI_PID" ] && [ -z "$CUOPT_PID" ]; then
        echo ""
        echo "✓ All optimizations complete!"
        break
    fi

    sleep 10
done

echo ""
echo "Final Results:"
./monitor_mad_progress.sh
