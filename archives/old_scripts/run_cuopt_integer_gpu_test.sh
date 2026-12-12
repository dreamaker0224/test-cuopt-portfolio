#!/bin/bash
# Test cuOpt with Integer variables to find GPU-stable range
# Goal: Find size where cuOpt uses GPU AND is stable

set -e

IMAGE="nvidia/cuopt:latest-cuda13.0-py3.13"
CONTAINER_NAME="cuopt-integer-gpu-test"
CONFIG="${1:-all}"

echo "════════════════════════════════════════════════════════════════"
echo "  cuOpt Integer Variable GPU Test"
echo "  Finding GPU-stable problem size"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Goal: CPU-based (Gurobi) vs GPU-based (cuOpt) comparison"
echo ""
echo "Requirements:"
echo "  ✓ cuOpt must use GPU (Integer variables)"
echo "  ✓ cuOpt must be stable (no crashes)"
echo "  ✓ Use PuLP for fair comparison"
echo ""
echo "Testing: 50, 100, 150 stocks with Integer(0,1) variables"
echo ""
echo "⚠️  IMPORTANT: Monitor GPU usage with: nvidia-smi -l 1"
echo ""
echo "Starting test in 2 seconds..."
sleep 2
echo ""

# Prepare workspace
mkdir -p docker_workspace/results
cp script/pulp/MAD/test_small_scale_cuopt_integer.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || echo "Dataset already in workspace"

# Remove old container
docker rm -f $CONTAINER_NAME 2>/dev/null || true

# Run test
echo "Starting Docker container with GPU support..."
echo ""

docker run --gpus all \
    --name $CONTAINER_NAME \
    -v "$(pwd)/docker_workspace:/workspace" \
    -w /workspace \
    $IMAGE \
    bash -c "
        echo 'Installing dependencies...'
        pip install pulp==3.3.0 pandas numpy --quiet
        echo ''
        echo '════════════════════════════════════════════════════════════════'
        echo '  Running Integer Variable GPU Test'
        echo '  Monitor GPU with nvidia-smi in another terminal!'
        echo '════════════════════════════════════════════════════════════════'
        echo ''
        python3.13 test_small_scale_cuopt_integer.py $CONFIG
    "

EXIT_CODE=$?

# Save output
echo ""
echo "════════════════════════════════════════════════════════════════"
if [ $EXIT_CODE -eq 0 ]; then
    echo "  ✅ Test completed successfully"
else
    echo "  ❌ Test failed or crashed (Exit code: $EXIT_CODE)"
fi
echo "════════════════════════════════════════════════════════════════"

# Cleanup
docker rm -f $CONTAINER_NAME

echo ""

if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Found GPU-stable configuration!"
    echo ""
    echo "Next step: Run full Gurobi vs cuOpt comparison"
    echo "  ./run_gurobi_vs_cuopt_comparison.sh"
else
    echo "⚠️  No GPU-stable configuration found"
    echo ""
    echo "This means cuOpt cannot reliably use GPU for this problem."
    echo "The comparison may need to use Binary variables (CPU-only)."
fi

echo ""
