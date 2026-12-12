#!/bin/bash
# Run Gurobi vs cuOpt comparison in Docker environment
# Both solvers run in same environment for fair comparison

set -e

N_STOCKS="${1:-50}"
K_MAX="${2:-20}"
N_PERIODS="${3:-100}"

IMAGE="nvidia/cuopt:latest-cuda13.0-py3.13"
CONTAINER_NAME="gurobi-cuopt-comparison"

echo "════════════════════════════════════════════════════════════════"
echo "  Gurobi vs cuOpt Fair Performance Comparison"
echo "  Running both solvers in Docker for consistent environment"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Configuration:"
echo "  Stocks: $N_STOCKS"
echo "  K_MAX: $K_MAX"
echo "  Test periods: $N_PERIODS"
echo ""
echo "⚠️  IMPORTANT: Monitor GPU with: watch -n 1 nvidia-smi"
echo ""
echo "Starting test in 2 seconds..."
sleep 2
echo ""

# Prepare workspace
mkdir -p docker_workspace/results
cp script/pulp/MAD/gurobi_vs_cuopt_comparison.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || echo "Dataset already in workspace"

# Remove old container
docker rm -f $CONTAINER_NAME 2>/dev/null || true

# Run comparison in Docker
echo "Starting Docker container with GPU support..."
echo ""

docker run --gpus all \
    --name $CONTAINER_NAME \
    -v "$(pwd)/docker_workspace:/workspace" \
    -w /workspace \
    $IMAGE \
    bash -c "
        echo 'Installing dependencies...'
        pip install pulp==3.3.0 pandas numpy gurobipy --quiet
        echo ''
        echo '════════════════════════════════════════════════════════════════'
        echo '  Running Gurobi vs cuOpt Comparison'
        echo '  Both solvers in same Docker environment'
        echo '════════════════════════════════════════════════════════════════'
        echo ''
        python3.13 gurobi_vs_cuopt_comparison.py $N_STOCKS $K_MAX $N_PERIODS
    " 2>&1 | tee docker_workspace/results/gurobi_vs_cuopt_docker_comparison.log

EXIT_CODE=$?

echo ""
echo "════════════════════════════════════════════════════════════════"
if [ $EXIT_CODE -eq 0 ]; then
    echo "  ✅ Comparison completed successfully"
else
    echo "  ❌ Comparison failed (Exit code: $EXIT_CODE)"
fi
echo "════════════════════════════════════════════════════════════════"

# Cleanup
docker rm -f $CONTAINER_NAME

echo ""
echo "Results saved to:"
echo "  docker_workspace/results/gurobi_vs_cuopt_docker_comparison.log"
echo ""
