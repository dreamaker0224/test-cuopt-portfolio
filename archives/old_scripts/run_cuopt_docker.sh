#!/bin/bash
# 在 Docker 容器中运行 cuOpt Omega Portfolio Optimization

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  Running cuOpt Omega Optimization in Docker Container"
echo "════════════════════════════════════════════════════════════════"
echo ""

# 配置
CONTAINER_NAME="cuopt-omega"
IMAGE="nvidia/cuopt:latest-cuda13.0-py3.13"
WORK_DIR="/workspace"
PYTHON_CMD="python3.13"

# 检查 Docker 和 GPU
echo "1. Checking prerequisites..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found!"
    exit 1
fi

if ! nvidia-smi &> /dev/null; then
    echo "⚠️  Warning: nvidia-smi not available"
fi

echo "✓ Docker available"
echo ""

# 创建工作目录
echo "2. Preparing workspace..."
mkdir -p docker_workspace
mkdir -p docker_workspace/results

# 复制必要文件
echo "   Copying required files..."
cp script/cuopt/omega_cuopt_parameterized.py docker_workspace/
cp -r datasets docker_workspace/
echo "✓ Files prepared"
echo ""

# 启动容器
echo "3. Starting Docker container..."
echo "   Image: $IMAGE"
echo "   Container: $CONTAINER_NAME"
echo ""

# 停止已存在的容器
docker stop $CONTAINER_NAME 2>/dev/null || true
docker rm $CONTAINER_NAME 2>/dev/null || true

# 运行容器并执行优化
docker run --gpus all \
    --name $CONTAINER_NAME \
    -v "$(pwd)/docker_workspace:$WORK_DIR" \
    -w $WORK_DIR \
    $IMAGE \
    bash -c "
        echo '════════════════════════════════════════════════════════════════'
        echo '  Inside Docker Container - Running Omega Optimization'
        echo '════════════════════════════════════════════════════════════════'
        echo ''

        # 检查环境
        echo '1. Environment Check:'
        echo '   Python version:'
        $PYTHON_CMD --version
        echo ''
        echo '   cuOpt version:'
        $PYTHON_CMD -c 'import cuopt; print(cuopt.__version__)' || echo 'cuOpt import failed'
        echo ''
        echo '   GPU info:'
        nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || echo 'nvidia-smi not available'
        echo ''

        # 安装依赖
        echo '2. Installing dependencies...'
        $PYTHON_CMD -m pip install pandas numpy openpyxl -q
        echo '✓ Dependencies installed'
        echo ''

        # 运行优化
        echo '3. Running Omega Portfolio Optimization (1d window)...'
        echo '   This may take 30-60 minutes...'
        echo ''

        $PYTHON_CMD omega_cuopt_parameterized.py 1d 7 2>&1 | tee results/1d_docker_execution.log

        exit_code=\${PIPESTATUS[0]}

        echo ''
        echo '════════════════════════════════════════════════════════════════'
        if [ \$exit_code -eq 0 ]; then
            echo '✓ Optimization completed successfully!'
            echo ''
            echo 'Results:'
            ls -lh results/*.xlsx 2>/dev/null || echo 'No Excel files generated'
            echo ''
            echo 'Log summary:'
            tail -20 results/1d_docker_execution.log
        else
            echo '✗ Optimization failed with exit code' \$exit_code
            echo ''
            echo 'Last 30 lines of log:'
            tail -30 results/1d_docker_execution.log
        fi
        echo '════════════════════════════════════════════════════════════════'
    "

DOCKER_EXIT=$?

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Container Execution Completed"
echo "════════════════════════════════════════════════════════════════"
echo ""

if [ $DOCKER_EXIT -eq 0 ]; then
    echo "✓ Container executed successfully"
    echo ""
    echo "Results location:"
    echo "  docker_workspace/results/"
    echo ""

    if [ -f docker_workspace/results/omega_cuopt_1d.xlsx ]; then
        echo "✓ Result file generated:"
        ls -lh docker_workspace/results/omega_cuopt_1d.xlsx
    else
        echo "⚠️  No result Excel file found"
    fi

    echo ""
    echo "Log file:"
    ls -lh docker_workspace/results/1d_docker_execution.log 2>/dev/null || echo "  No log found"
else
    echo "✗ Container execution failed"
fi

echo ""
echo "════════════════════════════════════════════════════════════════"
