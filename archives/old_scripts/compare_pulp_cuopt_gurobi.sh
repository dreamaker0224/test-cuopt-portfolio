#!/bin/bash
# Compare PuLP + cuOpt vs PuLP + Gurobi performance
# MAD Portfolio Optimization - 1d window

echo "════════════════════════════════════════════════════════════════"
echo "  MAD Optimization: PuLP + cuOpt vs PuLP + Gurobi"
echo "  Based on NVIDIA cuOpt官方 PuLP integration examples"
echo "════════════════════════════════════════════════════════════════"
echo ""

echo "📊 Performance Comparison:"
echo "─────────────────────────"
echo ""

# Check if results exist
PULP_GUROBI_FILE=$(ls -t results/pulp/MAD/mad_pulp_gurobi_1d*.xlsx 2>/dev/null | head -1)
PULP_CUOPT_FILE=$(ls -t results/pulp/MAD/mad_pulp_cuopt_1d*.xlsx 2>/dev/null | head -1)

if [ -z "$PULP_GUROBI_FILE" ]; then
    echo "⚠️  PuLP + Gurobi results not found"
    GUROBI_EXISTS=false
else
    echo "✅ PuLP + Gurobi: $PULP_GUROBI_FILE"
    GUROBI_EXISTS=true
fi

if [ -z "$PULP_CUOPT_FILE" ]; then
    echo "⚠️  PuLP + cuOpt results not found (may still be running)"
    CUOPT_EXISTS=false
else
    echo "✅ PuLP + cuOpt:   $PULP_CUOPT_FILE"
    CUOPT_EXISTS=true
fi

echo ""

# Check logs for timing information
PULP_GUROBI_LOG=$(ls -t logs/MAD/mad_pulp_gurobi_1d*.log 2>/dev/null | head -1)
PULP_CUOPT_LOG=$(ls -t logs/MAD/mad_pulp_cuopt_1d*.log 2>/dev/null | head -1)

echo "📝 Execution Logs:"
echo "─────────────────"
echo ""

if [ -n "$PULP_GUROBI_LOG" ]; then
    echo "PuLP + Gurobi log:"
    grep -E "(Total time|Average time|Success rate|Total periods)" "$PULP_GUROBI_LOG" | head -5
    echo ""
fi

if [ -n "$PULP_CUOPT_LOG" ]; then
    echo "PuLP + cuOpt log:"
    grep -E "(Total time|Average time|Success rate|Total periods)" "$PULP_CUOPT_LOG" | head -5
    echo ""
fi

echo "════════════════════════════════════════════════════════════════"
echo "  Key Findings"
echo "════════════════════════════════════════════════════════════════"
echo ""

echo "🔍 Integration Approach:"
echo "──────────────────────"
echo ""
echo "  PuLP 3.3.0 內建支持 cuOpt 求解器："
echo "    from pulp import *"
echo "    solver = CUOPT(msg=0, timeLimit=300)"
echo "    problem.solve(solver)"
echo ""
echo "  這是官方支持的整合方式："
echo "    • 基於: https://github.com/NVIDIA/cuopt-examples"
echo "    • PuLP 版本要求: >= 3.3.0"
echo "    • cuOpt 通過 PuLP 標準接口調用"
echo ""

echo "⚠️  Note:"
echo "─────────"
echo "  如果 PuLP + cuOpt 正在運行中，請等待完成後再次執行此腳本"
echo "  預估時間：約與 PuLP + Gurobi 相近或更長"
echo ""

echo "════════════════════════════════════════════════════════════════"
