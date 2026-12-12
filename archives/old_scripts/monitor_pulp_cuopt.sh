#!/bin/bash
# Monitor PuLP + cuOpt execution progress in Docker

CONTAINER_NAME="cuopt-pulp-mad"

echo "════════════════════════════════════════════════════════════════"
echo "  Monitoring PuLP + cuOpt Execution"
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
        echo "✗ Container does not exist"
        echo ""
        echo "Task may have completed. Check results:"
        ls -lh results/pulp/MAD/*cuopt* 2>/dev/null || echo "No cuOpt results found"
    fi
    exit 0
fi

echo "✅ Container is running"
echo ""

# Check Python process
echo "Python Process Status:"
echo "─────────────────────"
docker exec $CONTAINER_NAME ps aux | grep python3.13 | grep -v grep
echo ""

# Check memory usage
echo "Container Resource Usage:"
echo "────────────────────────"
docker stats --no-stream $CONTAINER_NAME
echo ""

# Check log file size
echo "Log File Status:"
echo "───────────────"
docker exec $CONTAINER_NAME ls -lh /workspace/results/*.log 2>/dev/null || echo "No log files found"
echo ""

# Check last 30 lines of log for progress indicators
echo "Recent Log Output:"
echo "─────────────────"
docker exec $CONTAINER_NAME tail -30 /workspace/results/1d_docker_execution.log 2>/dev/null || echo "No log output available"
echo ""

# Count how many problems solved (look for "Optimal solution found")
echo "Progress Indicators:"
echo "───────────────────"
SOLVED_COUNT=$(docker exec $CONTAINER_NAME grep -c "Optimal solution found" /workspace/results/1d_docker_execution.log 2>/dev/null || echo "0")
TOTAL_EXPECTED=5066
echo "Optimizations completed: $SOLVED_COUNT / $TOTAL_EXPECTED"

if [ "$SOLVED_COUNT" -gt 0 ]; then
    PERCENT=$(echo "scale=2; $SOLVED_COUNT * 100 / $TOTAL_EXPECTED" | bc)
    echo "Progress: $PERCENT%"
fi
echo ""

echo "════════════════════════════════════════════════════════════════"
