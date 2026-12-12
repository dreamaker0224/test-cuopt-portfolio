#!/bin/bash
# VRP Gurobi Solver - Batch Execution Script
# 執行所有三個規模的 VRP 實例

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  Vehicle Routing Problem - Gurobi Batch Solver"
echo "  執行三個規模的 CVRP 實例"
echo "════════════════════════════════════════════════════════════════"
echo ""

# 設定 Gurobi license
export GRB_LICENSE_FILE="$(pwd)/gurobi.lic"
echo "Gurobi license: $GRB_LICENSE_FILE"
echo ""

# 創建結果目錄
RESULT_DIR="results/gurobi/VRP"
mkdir -p "$RESULT_DIR"

# VRP 實例列表
INSTANCES=(
    "datasets/vrp/A-n32-k5.vrp:5:3600"        # 小規模: 32 nodes, 5 vehicles, 1hr
    "datasets/vrp/X-n670-k130.vrp:130:3600"  # 中規模: 670 nodes, 130 vehicles, 1hr
    "datasets/vrp/XL-n10001-k1570.vrp:1570:3600"  # 大規模: 10001 nodes, 1570 vehicles, 1hr
)

# 執行每個實例
for INSTANCE in "${INSTANCES[@]}"; do
    IFS=':' read -r VRP_FILE NUM_VEHICLES TIME_LIMIT <<< "$INSTANCE"

    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo "  執行實例: $(basename $VRP_FILE)"
    echo "════════════════════════════════════════════════════════════════"
    echo "  文件: $VRP_FILE"
    echo "  車輛數: $NUM_VEHICLES"
    echo "  時間限制: ${TIME_LIMIT}s"
    echo "════════════════════════════════════════════════════════════════"
    echo ""

    # 執行 Gurobi solver
    python3 script/gurobi/vrp/vrp_gurobi.py \
        "$VRP_FILE" \
        "$NUM_VEHICLES" \
        "$TIME_LIMIT" \
        2>&1 | tee "${RESULT_DIR}/$(basename $VRP_FILE .vrp)_log.txt"

    echo ""
    echo "✅ $(basename $VRP_FILE) 完成"
    echo ""
done

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  所有實例執行完成"
echo "════════════════════════════════════════════════════════════════"
echo "  結果保存在: $RESULT_DIR"
echo "════════════════════════════════════════════════════════════════"
echo ""
