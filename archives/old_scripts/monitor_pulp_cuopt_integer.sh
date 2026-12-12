#!/bin/bash
# Monitor PuLP + cuOpt (Integer) execution with GPU usage

CONTAINER_NAME="cuopt-pulp-mad-integer"

echo "════════════════════════════════════════════════════════════════"
echo "  Monitoring PuLP + cuOpt Execution (Integer Variables)"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check if container exists and is running
if ! docker ps | grep -q $CONTAINER_NAME; then
    echo "❌ Container $CONTAINER_NAME is not running"
    echo ""
    echo "Checking if container exists but stopped..."
    if docker ps -a | grep -q $CONTAINER_NAME; then
        echo "✓ Container exists but stopped"
        echo ""
        echo "Last logs:"
        docker logs --tail 50 $CONTAINER_NAME
    else
        echo "✗ Container does not exist (may not have started yet)"
    fi
    exit 0
fi

echo "✅ Container is running"
echo ""

# Check GPU usage
echo "GPU Status:"
echo "──────────"
nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total --format=csv,noheader
echo ""

# Check Python process
echo "Python Process Status:"
echo "─────────────────────"
docker exec $CONTAINER_NAME ps aux | grep python3.13 | grep -v grep || echo "No Python process found"
echo ""

# Check progress
echo "Progress Indicators:"
echo "───────────────────"
SOLVED_COUNT=$(docker exec $CONTAINER_NAME grep -c "solved, avg=" /proc/1/fd/1 2>/dev/null || echo "0")
echo "Progress updates: $SOLVED_COUNT"
echo ""

echo "Recent Output:"
echo "─────────────"
docker logs --tail 20 $CONTAINER_NAME 2>&1 | grep -E "(Period|solved|FAILED|Optimization|Total)" || echo "No recent output"
echo ""

echo "════════════════════════════════════════════════════════════════"
