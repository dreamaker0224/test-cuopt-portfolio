#!/bin/bash
# Compare MAD optimization: Native Gurobi vs PuLP + Gurobi

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  MAD Optimization: Native API vs PuLP Modeling Language"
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
RESULT_DIR_NATIVE="results/gurobi/MAD"
RESULT_DIR_PULP="results/pulp/MAD"

# Create directories
mkdir -p "$LOG_DIR"
mkdir -p "$RESULT_DIR_NATIVE"
mkdir -p "$RESULT_DIR_PULP"

# ============================================================================
# Part 1: Native Gurobi API (Already completed)
# ============================================================================

if [ -f "$RESULT_DIR_NATIVE/mad_gurobi_${WINDOW}.xlsx" ]; then
    echo "────────────────────────────────────────────────────────────────"
    echo "  Part 1/2: Native Gurobi API"
    echo "────────────────────────────────────────────────────────────────"
    echo ""
    echo "✓ Already completed"
    echo "  File: $RESULT_DIR_NATIVE/mad_gurobi_${WINDOW}.xlsx"
    echo "  Size: $(ls -lh $RESULT_DIR_NATIVE/mad_gurobi_${WINDOW}.xlsx | awk '{print $5}')"

    # Extract time from log
    NATIVE_LOG=$(ls -t logs/MAD/mad_gurobi_1d_*.log 2>/dev/null | head -1)
    if [ -f "$NATIVE_LOG" ]; then
        NATIVE_TIME=$(grep "Total time:" "$NATIVE_LOG" | awk '{print $3}' | sed 's/s//')
        echo "  Time: ${NATIVE_TIME}s"
    fi
    echo ""
else
    echo "────────────────────────────────────────────────────────────────"
    echo "  Part 1/2: Running Native Gurobi API"
    echo "────────────────────────────────────────────────────────────────"
    echo ""

    NATIVE_LOG="$LOG_DIR/mad_gurobi_${WINDOW}_${TIMESTAMP}.log"
    NATIVE_START=$(date +%s)

    cd script/gurobi/MAD
    python3 mad_gurobi_parameterized.py $WINDOW 2>&1 | tee "../../../$NATIVE_LOG"
    NATIVE_EXIT=$?
    cd ../../..

    NATIVE_END=$(date +%s)
    NATIVE_TIME=$((NATIVE_END - NATIVE_START))

    echo ""
    if [ $NATIVE_EXIT -eq 0 ]; then
        echo "✓ Native Gurobi completed successfully"
        echo "  Time: ${NATIVE_TIME}s"
    else
        echo "✗ Native Gurobi failed with exit code $NATIVE_EXIT"
    fi
    echo ""
fi

# ============================================================================
# Part 2: PuLP + Gurobi
# ============================================================================

echo "────────────────────────────────────────────────────────────────"
echo "  Part 2/2: Running PuLP + Gurobi"
echo "────────────────────────────────────────────────────────────────"
echo ""

PULP_LOG="$LOG_DIR/mad_pulp_gurobi_${WINDOW}_${TIMESTAMP}.log"
PULP_START=$(date +%s)

cd script/pulp/MAD
python3 mad_pulp_gurobi.py $WINDOW GUROBI 2>&1 | tee "../../../$PULP_LOG"
PULP_EXIT=$?
cd ../../..

PULP_END=$(date +%s)
PULP_TIME=$((PULP_END - PULP_START))

echo ""
if [ $PULP_EXIT -eq 0 ]; then
    echo "✓ PuLP + Gurobi completed successfully"
    echo "  Time: ${PULP_TIME}s"
    echo "  Log: $PULP_LOG"
else
    echo "✗ PuLP + Gurobi failed with exit code $PULP_EXIT"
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
if [ -n "$NATIVE_TIME" ]; then
    echo "  Native Gurobi:  ${NATIVE_TIME}s ($(($NATIVE_TIME / 60))m $(($NATIVE_TIME % 60))s)"
fi
echo "  PuLP + Gurobi:  ${PULP_TIME}s ($(($PULP_TIME / 60))m $(($PULP_TIME % 60))s)"
echo ""

if [ -n "$NATIVE_TIME" ] && [ $NATIVE_TIME -gt 0 ] && [ $PULP_TIME -gt 0 ]; then
    OVERHEAD=$(echo "scale=2; ($PULP_TIME - $NATIVE_TIME) / $NATIVE_TIME * 100" | bc)
    RATIO=$(echo "scale=2; $PULP_TIME / $NATIVE_TIME" | bc)
    echo "  Modeling overhead: ${OVERHEAD}% (PuLP is ${RATIO}x vs Native)"
    echo ""
fi

echo "Result files:"
if [ -f "$RESULT_DIR_NATIVE/mad_gurobi_${WINDOW}.xlsx" ]; then
    SIZE_NATIVE=$(ls -lh "$RESULT_DIR_NATIVE/mad_gurobi_${WINDOW}.xlsx" | awk '{print $5}')
    echo "  ✓ Native: $RESULT_DIR_NATIVE/mad_gurobi_${WINDOW}.xlsx ($SIZE_NATIVE)"
else
    echo "  ✗ Native: No result file generated"
fi

if [ -f "$RESULT_DIR_PULP/mad_pulp_gurobi_${WINDOW}.xlsx" ]; then
    SIZE_PULP=$(ls -lh "$RESULT_DIR_PULP/mad_pulp_gurobi_${WINDOW}.xlsx" | awk '{print $5}')
    echo "  ✓ PuLP:   $RESULT_DIR_PULP/mad_pulp_gurobi_${WINDOW}.xlsx ($SIZE_PULP)"
else
    echo "  ✗ PuLP:   No result file generated"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Comparison complete!"
echo "════════════════════════════════════════════════════════════════"
echo ""
