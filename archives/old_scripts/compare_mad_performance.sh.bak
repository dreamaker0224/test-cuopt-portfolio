#!/bin/bash
# MAD Portfolio Optimization Performance Comparison
# Gurobi vs cuOpt with 1d sliding window

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  MAD Portfolio Optimization: Gurobi vs cuOpt Comparison"
echo "  Window: 1d (7 periods)"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Set Gurobi license
export GRB_LICENSE_FILE="$(pwd)/gurobi.lic"
echo "Gurobi license: $GRB_LICENSE_FILE"
echo ""

WINDOW="1d"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_DIR="logs/MAD"
RESULT_DIR_GUROBI="results/gurobi/MAD"
RESULT_DIR_CUOPT="results/cuopt/MAD"

# Create directories
mkdir -p "$LOG_DIR"
mkdir -p "$RESULT_DIR_GUROBI"
mkdir -p "$RESULT_DIR_CUOPT"

# ============================================================================
# Part 1: Gurobi Optimization
# ============================================================================

echo "────────────────────────────────────────────────────────────────"
echo "  Part 1/2: Running Gurobi MAD Optimization"
echo "────────────────────────────────────────────────────────────────"
echo ""

GUROBI_LOG="$LOG_DIR/mad_gurobi_${WINDOW}_${TIMESTAMP}.log"
GUROBI_START=$(date +%s)

cd script/gurobi/MAD
python3 mad_gurobi_parameterized.py $WINDOW 2>&1 | tee "../../../$GUROBI_LOG"
GUROBI_EXIT=$?
cd ../../..

GUROBI_END=$(date +%s)
GUROBI_TIME=$((GUROBI_END - GUROBI_START))

echo ""
if [ $GUROBI_EXIT -eq 0 ]; then
    echo "✓ Gurobi optimization completed successfully"
    echo "  Time: ${GUROBI_TIME}s"
    echo "  Log: $GUROBI_LOG"
else
    echo "✗ Gurobi optimization failed with exit code $GUROBI_EXIT"
fi

echo ""
echo ""

# ============================================================================
# Part 2: cuOpt Optimization
# ============================================================================

echo "────────────────────────────────────────────────────────────────"
echo "  Part 2/2: Running cuOpt MAD Optimization"
echo "────────────────────────────────────────────────────────────────"
echo ""

CUOPT_LOG="$LOG_DIR/mad_cuopt_${WINDOW}_${TIMESTAMP}.log"
CUOPT_START=$(date +%s)

cd script/cuopt/MAD
python3 mad_cuopt_parameterized.py $WINDOW 2>&1 | tee "../../../$CUOPT_LOG"
CUOPT_EXIT=$?
cd ../../..

CUOPT_END=$(date +%s)
CUOPT_TIME=$((CUOPT_END - CUOPT_START))

echo ""
if [ $CUOPT_EXIT -eq 0 ]; then
    echo "✓ cuOpt optimization completed successfully"
    echo "  Time: ${CUOPT_TIME}s"
    echo "  Log: $CUOPT_LOG"
else
    echo "✗ cuOpt optimization failed with exit code $CUOPT_EXIT"
fi

echo ""
echo ""

# ============================================================================
# Part 3: Performance Comparison
# ============================================================================

echo "════════════════════════════════════════════════════════════════"
echo "  Performance Comparison Results"
echo "════════════════════════════════════════════════════════════════"
echo ""

echo "Execution Summary:"
echo "  Gurobi: ${GUROBI_TIME}s ($(($GUROBI_TIME / 60))m $(($GUROBI_TIME % 60))s)"
echo "  cuOpt:  ${CUOPT_TIME}s ($(($CUOPT_TIME / 60))m $(($CUOPT_TIME % 60))s)"
echo ""

if [ $GUROBI_TIME -gt 0 ] && [ $CUOPT_TIME -gt 0 ]; then
    RATIO=$(echo "scale=2; $CUOPT_TIME / $GUROBI_TIME" | bc)
    echo "  Speed ratio: cuOpt is ${RATIO}x vs Gurobi"
    echo ""
fi

echo "Result files:"
if [ -f "$RESULT_DIR_GUROBI/mad_gurobi_${WINDOW}.xlsx" ]; then
    SIZE_GUROBI=$(ls -lh "$RESULT_DIR_GUROBI/mad_gurobi_${WINDOW}.xlsx" | awk '{print $5}')
    echo "  ✓ Gurobi: $RESULT_DIR_GUROBI/mad_gurobi_${WINDOW}.xlsx ($SIZE_GUROBI)"
else
    echo "  ✗ Gurobi: No result file generated"
fi

if [ -f "$RESULT_DIR_CUOPT/mad_cuopt_${WINDOW}.xlsx" ]; then
    SIZE_CUOPT=$(ls -lh "$RESULT_DIR_CUOPT/mad_cuopt_${WINDOW}.xlsx" | awk '{print $5}')
    echo "  ✓ cuOpt:  $RESULT_DIR_CUOPT/mad_cuopt_${WINDOW}.xlsx ($SIZE_CUOPT)"
else
    echo "  ✗ cuOpt:  No result file generated"
fi

echo ""
echo "Log files:"
echo "  Gurobi: $GUROBI_LOG"
echo "  cuOpt:  $CUOPT_LOG"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Comparison complete!"
echo "════════════════════════════════════════════════════════════════"
echo ""
