#!/bin/bash
# Run omega_cuopt with safe testing limits

WINDOW_NAME="${1:-1d}"
WINDOW_SIZE="${2:-7}"

echo "════════════════════════════════════════════════════════════════"
echo "  Omega cuOpt - 測試模式（50 stocks, 10 periods）"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "⚠️  注意：使用限制規模避免崩潰"
echo ""
echo "配置："
echo "  Window: $WINDOW_NAME"
echo "  Size: $WINDOW_SIZE periods"
echo "  Stocks: 50 (limited from 473)"
echo "  Periods: 10 (limited for testing)"
echo ""
echo "原始腳本會使用全部 473 stocks → 會崩潰！"
echo "測試模式使用 50 stocks → 穩定運行"
echo ""

# Prepare workspace
mkdir -p docker_workspace/results/cuopt/trading_time
cp script/omega/cuopt/omega_cuopt_test_50stocks.py docker_workspace/
cp -r datasets docker_workspace/ 2>/dev/null || true

# Remove old container
docker rm -f omega-cuopt-test 2>/dev/null || true

# Run
echo "Starting Docker container..."
echo ""

docker run --gpus all \
    --name omega-cuopt-test \
    -v "$(pwd)/docker_workspace:/workspace" \
    -w /workspace \
    nvidia/cuopt:latest-cuda13.0-py3.13 \
    bash -c "
        echo 'Installing dependencies...'
        pip install pandas numpy openpyxl --quiet
        echo ''
        echo '════════════════════════════════════════════════════════════════'
        echo '  Running Omega cuOpt (50 stocks, 10 periods)'
        echo '════════════════════════════════════════════════════════════════'
        echo ''
        python3.13 omega_cuopt_test_50stocks.py $WINDOW_NAME $WINDOW_SIZE
    " 2>&1 | tee docker_workspace/results/cuopt/trading_time/omega_${WINDOW_NAME}_test_execution.log

EXIT_CODE=$?

echo ""
echo "════════════════════════════════════════════════════════════════"
if [ $EXIT_CODE -eq 0 ]; then
    echo "  ✅ 測試完成"
else
    echo "  ❌ 測試失敗 (Exit code: $EXIT_CODE)"
fi
echo "════════════════════════════════════════════════════════════════"

# Cleanup
docker rm -f omega-cuopt-test

echo ""
echo "結果保存在："
echo "  docker_workspace/results/cuopt/trading_time/"
echo ""
echo "📊 如果測試成功，可以逐步增加規模："
echo "   • 編輯 script/omega/cuopt/omega_cuopt_test_50stocks.py"
echo "   • 修改 MAX_STOCKS = 100 或 150"
echo "   • 修改 MAX_PERIODS = 100"
echo ""
echo "⚠️  不建議使用原始腳本（473 stocks 會崩潰）"
echo ""
