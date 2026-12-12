#!/bin/bash
# Run MAD PuLP + cuOpt optimization in Docker container
# Based on NVIDIA cuOpt official PuLP integration

set -e

# Configuration
IMAGE="nvidia/cuopt:latest-cuda13.0-py3.13"
CONTAINER_NAME="cuopt-pulp-mad"
WINDOW_NAME="${1:-1d}"

echo "════════════════════════════════════════════════════════════════"
echo "  MAD Portfolio Optimization - PuLP + cuOpt (Docker)"
echo "  Based on: https://github.com/NVIDIA/cuopt-examples"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Configuration:"
echo "  Docker Image: $IMAGE"
echo "  Container:    $CONTAINER_NAME"
echo "  Window:       $WINDOW_NAME"
echo ""

# Check if workspace directory exists
if [ ! -d "docker_workspace" ]; then
    echo "Creating docker_workspace directory..."
    mkdir -p docker_workspace
fi

# Copy necessary files to workspace
echo "Preparing workspace..."
cp script/pulp/MAD/mad_pulp_cuopt_correct.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || echo "Note: datasets directory not copied"

# Create results directory
mkdir -p docker_workspace/results

echo ""
echo "Starting Docker container with GPU support..."
echo ""

# Remove existing container if it exists
docker rm -f $CONTAINER_NAME 2>/dev/null || true

# Run optimization in Docker
docker run --gpus all \
    --name $CONTAINER_NAME \
    -v "$(pwd)/docker_workspace:/workspace" \
    -w /workspace \
    $IMAGE \
    bash -c "
        echo '════════════════════════════════════════════════════════════════'
        echo '  Installing PuLP...'
        echo '════════════════════════════════════════════════════════════════'
        echo ''
        pip install pulp==3.3.0 openpyxl pandas numpy --quiet
        echo ''
        echo 'PuLP installed successfully!'
        echo ''
        echo '════════════════════════════════════════════════════════════════'
        echo '  Running MAD Optimization with PuLP + cuOpt'
        echo '════════════════════════════════════════════════════════════════'
        echo ''
        python3.13 mad_pulp_cuopt_correct.py $WINDOW_NAME
    "

# Copy results back
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Copying results back..."
echo "════════════════════════════════════════════════════════════════"
echo ""

mkdir -p results/pulp/MAD
if [ -f docker_workspace/results/*.xlsx ]; then
    cp docker_workspace/results/*.xlsx results/pulp/MAD/
    echo "Results copied to: results/pulp/MAD/"
else
    echo "Warning: No result files found in docker_workspace/results/"
fi

# Clean up container
echo ""
echo "Cleaning up Docker container..."
docker rm -f $CONTAINER_NAME

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Done!"
echo "════════════════════════════════════════════════════════════════"
echo ""
