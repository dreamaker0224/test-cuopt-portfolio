#!/bin/bash
# Run full Gurobi vs cuOpt comparison
# Prerequisites: Must have found GPU-stable configuration first

set -e

# Default configuration (adjust based on GPU stability test results)
N_STOCKS="${1:-100}"
K_MAX="${2:-30}"
N_PERIODS="${3:-100}"

echo "════════════════════════════════════════════════════════════════"
echo "  Gurobi vs cuOpt Fair Performance Comparison"
echo "  CPU-based vs GPU-based MILP Solvers"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Configuration:"
echo "  Stocks: $N_STOCKS"
echo "  K_MAX: $K_MAX"
echo "  Test periods: $N_PERIODS"
echo ""
echo "Fairness criteria:"
echo "  ✓ Same modeling language (PuLP)"
echo "  ✓ Same problem (MAD portfolio)"
echo "  ✓ Same data"
echo "  ✓ Same problem size"
echo ""
echo "Solver configurations:"
echo "  Gurobi: CPU-based with Binary variables"
echo "  cuOpt:  GPU-based with Integer(0,1) variables"
echo ""
echo "⚠️  IMPORTANT: Monitor GPU with: watch -n 1 nvidia-smi"
echo ""
echo "Starting comparison test in 2 seconds..."
sleep 2
echo ""

# Prepare workspace
mkdir -p docker_workspace/results
cp script/pulp/MAD/gurobi_vs_cuopt_comparison.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || echo "Dataset already in workspace"

# Test Gurobi first (outside Docker)
echo "════════════════════════════════════════════════════════════════"
echo "  Step 1/2: Testing Gurobi (CPU-based)"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check if we can run Gurobi locally
if python3 -c "import pulp; import gurobipy" 2>/dev/null; then
    echo "Running Gurobi test locally..."
    cd docker_workspace
    python3 gurobi_vs_cuopt_comparison.py $N_STOCKS $K_MAX $N_PERIODS 2>&1 | tee results/gurobi_vs_cuopt_full_comparison.log
    cd ..
else
    echo "⚠️  Gurobi not available locally, will run both in Docker"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo "  Running both solvers in Docker environment"
    echo "════════════════════════════════════════════════════════════════"
    echo ""

    # Need to install Gurobi in cuOpt container
    docker run --gpus all \
        --rm \
        -v "$(pwd)/docker_workspace:/workspace" \
        -w /workspace \
        nvidia/cuopt:latest-cuda13.0-py3.13 \
        bash -c "
            echo 'Installing dependencies...'
            pip install pulp==3.3.0 pandas numpy gurobipy --quiet
            echo ''
            echo 'Running comparison test...'
            echo ''
            python3.13 gurobi_vs_cuopt_comparison.py $N_STOCKS $K_MAX $N_PERIODS
        " 2>&1 | tee docker_workspace/results/gurobi_vs_cuopt_full_comparison.log
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Test completed!"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Results saved to:"
echo "  docker_workspace/results/gurobi_vs_cuopt_full_comparison.log"
echo ""
echo "To view results:"
echo "  cat docker_workspace/results/gurobi_vs_cuopt_full_comparison.log"
echo ""
