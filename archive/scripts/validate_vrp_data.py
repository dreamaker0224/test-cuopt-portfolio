#!/usr/bin/env python3
"""
VRP Data Validator - 驗證 VRP 數據解析是否正確
不執行求解，只驗證數據讀取
"""

import sys
sys.path.append('script/gurobi/vrp')
from vrp_gurobi import VRPParser

def validate_vrp_file(filename):
    """驗證 VRP 文件"""
    print(f"\n{'='*80}")
    print(f"  驗證 VRP 文件: {filename}")
    print(f"{'='*80}\n")

    try:
        # 解析文件
        vrp = VRPParser(filename).parse()

        print("✅ 文件解析成功！\n")
        print(f"實例資訊:")
        print(f"  名稱: {vrp.name}")
        print(f"  類型: CVRP")
        print(f"  節點數: {vrp.dimension}")
        print(f"  容量: {vrp.capacity}")
        print(f"  距離類型: {vrp.edge_weight_type}")
        print(f"  Depot: 節點 {vrp.depot}")

        # 驗證坐標
        print(f"\n節點坐標:")
        print(f"  已讀取 {len(vrp.coordinates)} 個節點坐標")
        if vrp.coordinates:
            sample = list(vrp.coordinates.items())[:3]
            for node_id, (x, y) in sample:
                print(f"    節點 {node_id}: ({x}, {y})")
            if len(vrp.coordinates) > 3:
                print(f"    ... (共 {len(vrp.coordinates)} 個節點)")

        # 驗證需求
        print(f"\n需求量:")
        print(f"  已讀取 {len(vrp.demands)} 個節點需求")
        total_demand = sum(vrp.demands.values())
        print(f"  總需求: {total_demand}")
        print(f"  Depot 需求: {vrp.demands.get(vrp.depot, 'N/A')}")

        # 估算所需車輛
        import math
        min_vehicles = math.ceil(total_demand / vrp.capacity)
        print(f"\n估算車輛數:")
        print(f"  最少需要: {min_vehicles} 輛")
        print(f"  建議配置: {min_vehicles + 2} 輛（含冗餘）")

        # 計算距離矩陣統計
        distances = vrp.calculate_distances()
        print(f"\n距離矩陣:")
        print(f"  維度: {distances.shape}")
        print(f"  平均距離: {distances[distances > 0].mean():.2f}")
        print(f"  最大距離: {distances.max():.2f}")
        print(f"  最小距離: {distances[distances > 0].min():.2f}")

        # 估算模型規模
        n = vrp.dimension
        k = min_vehicles + 2
        num_x_vars = k * n * (n - 1)  # Binary variables
        num_u_vars = k * (n - 1)       # Continuous variables
        num_vars = num_x_vars + num_u_vars

        print(f"\n估算模型規模:")
        print(f"  決策變量總數: {num_vars:,}")
        print(f"    - 二元變量 (x): {num_x_vars:,}")
        print(f"    - 連續變量 (u): {num_u_vars:,}")

        # 約束數量估算
        visit_constrs = n - 1
        flow_constrs = k * n
        depot_constrs = 2 * k
        mtz_constrs = k * (n - 1) * (n - 2)
        load_constrs = k * (n - 1)
        capacity_constrs = k * (n - 1)
        total_constrs = visit_constrs + flow_constrs + depot_constrs + mtz_constrs + load_constrs + capacity_constrs

        print(f"  約束總數（估算）: {total_constrs:,}")
        print(f"    - 訪問約束: {visit_constrs:,}")
        print(f"    - 流量守恆: {flow_constrs:,}")
        print(f"    - Depot 約束: {depot_constrs:,}")
        print(f"    - MTZ 子迴路消除: {mtz_constrs:,}")
        print(f"    - 負載約束: {load_constrs:,}")
        print(f"    - 容量約束: {capacity_constrs:,}")

        # 記憶體估算（非常粗略）
        est_mem_mb = (num_vars * 8 + total_constrs * 8) / 1024 / 1024
        est_mem_gb = est_mem_mb / 1024

        print(f"\n估算記憶體需求:")
        if est_mem_gb < 1:
            print(f"  約 {est_mem_mb:.0f} MB")
        else:
            print(f"  約 {est_mem_gb:.1f} GB")

        if est_mem_gb > 10:
            print(f"  ⚠️  警告: 記憶體需求較大，可能需要高配置機器")

        if n > 1000:
            print(f"\n  ⚠️  注意: 此為大規模實例，MTZ formulation 可能不適用")
            print(f"  建議考慮:")
            print(f"    - 使用列生成 (Column Generation)")
            print(f"    - 使用啟發式方法 (Metaheuristics)")
            print(f"    - 使用專用 VRP solver")

        print(f"\n{'='*80}")
        print(f"  驗證完成")
        print(f"{'='*80}\n")

        return True

    except Exception as e:
        print(f"\n❌ 錯誤: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """驗證所有 VRP 文件"""
    vrp_files = [
        'datasets/vrp/A-n32-k5.vrp',
        'datasets/vrp/X-n670-k130.vrp',
        'datasets/vrp/XL-n10001-k1570.vrp'
    ]

    print(f"\n{'='*80}")
    print(f"  VRP 數據驗證工具")
    print(f"{'='*80}")

    results = {}
    for vrp_file in vrp_files:
        success = validate_vrp_file(vrp_file)
        results[vrp_file] = success

    # 總結
    print(f"\n{'='*80}")
    print(f"  驗證總結")
    print(f"{'='*80}\n")

    for vrp_file, success in results.items():
        status = "✅ 通過" if success else "❌ 失敗"
        print(f"{status}: {vrp_file}")

    print()


if __name__ == "__main__":
    main()
