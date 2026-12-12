#!/bin/bash
# Run omega_cuopt with 4 threads limit

WINDOW_NAME="${1:-1d}"
WINDOW_SIZE="${2:-7}"

echo "════════════════════════════════════════════════════════════════"
echo "  Omega cuOpt - 4 Threads 測試"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "配置："
echo "  Window: $WINDOW_NAME"
echo "  Window Size: $WINDOW_SIZE periods"
echo "  CPU Threads: 4 (限制)"
echo "  GPU: 1"
echo "  Stocks: 50"
echo "  Test Periods: 10"
echo ""
echo "對比："
echo "  默認 (20 threads) vs 限制 (4 threads)"
echo ""

# Prepare workspace
mkdir -p docker_workspace/results/cuopt/trading_time
cp script/omega/cuopt/omega_cuopt_4threads.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || true

# Remove old container
docker rm -f omega-cuopt-4threads 2>/dev/null || true

# Run
echo "Starting Docker container..."
echo ""

docker run --gpus all \
    --name omega-cuopt-4threads \
    -v "$(pwd)/docker_workspace:/workspace" \
    -w /workspace \
    nvidia/cuopt:latest-cuda13.0-py3.13 \
    bash -c "
        echo 'Installing dependencies...'
        pip install pandas numpy openpyxl --quiet
        echo ''
        echo '════════════════════════════════════════════════════════════════'
        echo '  Running Omega cuOpt (4 threads, 50 stocks, 10 periods)'
        echo '════════════════════════════════════════════════════════════════'
        echo ''
        python3.13 omega_cuopt_4threads.py $WINDOW_NAME $WINDOW_SIZE
    " 2>&1 | tee docker_workspace/results/cuopt/trading_time/omega_${WINDOW_NAME}_4threads_execution.log

EXIT_CODE=$?

echo ""
echo "════════════════════════════════════════════════════════════════"
if [ $EXIT_CODE -eq 0 ]; then
    echo "  ✅ 測試完成"

    # Show timing summary
    echo ""
    echo "  時間統計："
    grep -E "(Average|Total optimization)" docker_workspace/results/cuopt/trading_time/omega_${WINDOW_NAME}_4threads_execution.log | tail -2

else
    echo "  ❌ 測試失敗 (Exit code: $EXIT_CODE)"
fi
echo "════════════════════════════════════════════════════════════════"

# Cleanup
docker rm -f omega-cuopt-4threads

echo ""
echo "結果保存在："
echo "  docker_workspace/results/cuopt/trading_time/omega_cuopt_${WINDOW_NAME}.xlsx"
echo ""
echo "執行日誌："
echo "  docker_workspace/results/cuopt/trading_time/omega_${WINDOW_NAME}_4threads_execution.log"
echo ""
