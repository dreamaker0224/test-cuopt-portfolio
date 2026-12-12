#!/bin/bash
# Test cuOpt with small scale problems to find stable range

set -e

IMAGE="nvidia/cuopt:latest-cuda13.0-py3.13"
CONTAINER_NAME="cuopt-small-scale-test"
CONFIG="${1:-all}"

echo "════════════════════════════════════════════════════════════════"
echo "  cuOpt Small Scale Test"
echo "  Finding stable problem size"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Original problem: 473 stocks → FAILED (memory explosion)"
echo "Testing: 20, 50, 100, 150 stocks"
echo ""
echo "Config: $CONFIG"
echo ""

# Prepare workspace
mkdir -p docker_workspace/results
cp script/pulp/MAD/test_small_scale_cuopt.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || echo "Dataset already in workspace"

# Remove old container
docker rm -f $CONTAINER_NAME 2>/dev/null || true

# Run test
docker run --gpus all \
    --name $CONTAINER_NAME \
    -v "$(pwd)/docker_workspace:/workspace" \
    -w /workspace \
    $IMAGE \
    bash -c "
        echo 'Installing dependencies...'
        pip install pulp==3.3.0 pandas numpy --quiet
        echo ''
        echo 'Running small scale test...'
        echo ''
        python3.13 test_small_scale_cuopt.py $CONFIG
    "

# Save output
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Test completed"
echo "════════════════════════════════════════════════════════════════"

# Cleanup
docker rm -f $CONTAINER_NAME

echo ""
