#!/usr/bin/env python3
"""
VRP Comparison: Gurobi vs cuOpt
比較 CPU-based (Gurobi) vs GPU-based (cuOpt) 在 VRP 問題上的性能
"""

import sys
import os
import time
import pandas as pd
from datetime import datetime

# Import solvers
sys.path.append('script/gurobi/vrp')
sys.path.append('script/cuopt/vrp')
from vrp_gurobi import VRPParser, VRPSolver as GurobiSolver
from vrp_cuopt import CuOptVRPSolver


def compare_solvers(vrp_file, num_vehicles=None, time_limit=600):
    """Compare Gurobi and cuOpt on a VRP instance"""
    print(f"\n{'='*80}")
    print(f"  VRP Comparison: Gurobi vs cuOpt")
    print(f"{'='*80}")
    print(f"Instance: {vrp_file}")
    print(f"Time limit: {time_limit}s per solver")
    print(f"{'='*80}\n")

    # Parse VRP file
    print("Loading VRP instance...")
    vrp_data = VRPParser(vrp_file).parse()
    instance_name = vrp_data.name

    if num_vehicles is None:
        import math
        total_demand = sum(vrp_data.demands.values())
        num_vehicles = math.ceil(total_demand / vrp_data.capacity) + 2

    print(f"Instance: {instance_name}")
    print(f"Nodes: {vrp_data.dimension}, Vehicles: {num_vehicles}, Capacity: {vrp_data.capacity}")
    print()

    results = {
        'instance': instance_name,
        'dimension': vrp_data.dimension,
        'vehicles': num_vehicles,
        'capacity': vrp_data.capacity,
        'time_limit': time_limit
    }

    # ========================================================================
    # Test Gurobi (CPU-based)
    # ========================================================================
    print(f"\n{'='*80}")
    print(f"  1/2: Running Gurobi (CPU-based MILP)")
    print(f"{'='*80}\n")

    try:
        gurobi_solver = GurobiSolver(vrp_data, num_vehicles=num_vehicles, time_limit=time_limit)
        gurobi_solver.build_model()
        gurobi_results = gurobi_solver.solve()

        results['gurobi'] = {
            'status': gurobi_results.get('status'),
            'solve_time': gurobi_results.get('solve_time'),
            'objective': gurobi_results.get('objective'),
            'vehicles_used': gurobi_results.get('num_routes_used'),
            'mip_gap': gurobi_results.get('mip_gap'),
        }

        print(f"✅ Gurobi: {gurobi_results.get('solve_time', 0):.2f}s, "
              f"Distance: {gurobi_results.get('objective', 0):.2f}")

    except Exception as e:
        print(f"❌ Gurobi error: {e}")
        results['gurobi'] = {'error': str(e)}

    # ========================================================================
    # Test cuOpt (GPU-based)
    # ========================================================================
    print(f"\n{'='*80}")
    print(f"  2/2: Running cuOpt (GPU-accelerated)")
    print(f"{'='*80}\n")

    try:
        cuopt_solver = CuOptVRPSolver(vrp_data, num_vehicles=num_vehicles, time_limit=time_limit)
        cuopt_solver.build_model()
        cuopt_results = cuopt_solver.solve()

        results['cuopt'] = {
            'status': cuopt_results.get('status'),
            'solve_time': cuopt_results.get('solve_time'),
            'objective': cuopt_results.get('objective'),
            'vehicles_used': cuopt_results.get('num_routes_used'),
        }

        print(f"✅ cuOpt: {cuopt_results.get('solve_time', 0):.2f}s, "
              f"Distance: {cuopt_results.get('objective', 0):.2f}")

    except Exception as e:
        print(f"❌ cuOpt error: {e}")
        import traceback
        traceback.print_exc()
        results['cuopt'] = {'error': str(e)}

    # ========================================================================
    # Comparison Summary
    # ========================================================================
    print(f"\n{'='*80}")
    print(f"  Comparison Summary")
    print(f"{'='*80}\n")

    comparison = []

    # Gurobi results
    if 'error' not in results.get('gurobi', {}):
        gurobi_time = results['gurobi']['solve_time']
        gurobi_obj = results['gurobi'].get('objective', float('inf'))
        gurobi_vehicles = results['gurobi'].get('vehicles_used', 0)

        comparison.append({
            'Solver': 'Gurobi (CPU)',
            'Time (s)': f"{gurobi_time:.2f}",
            'Distance': f"{gurobi_obj:.2f}" if gurobi_obj != float('inf') else 'N/A',
            'Vehicles': gurobi_vehicles,
            'Status': 'Success' if results['gurobi']['status'] in [2, 9] else 'Failed'
        })
    else:
        comparison.append({
            'Solver': 'Gurobi (CPU)',
            'Time (s)': 'Error',
            'Distance': 'N/A',
            'Vehicles': 0,
            'Status': 'Error'
        })

    # cuOpt results
    if 'error' not in results.get('cuopt', {}):
        cuopt_time = results['cuopt']['solve_time']
        cuopt_obj = results['cuopt'].get('objective', float('inf'))
        cuopt_vehicles = results['cuopt'].get('vehicles_used', 0)

        comparison.append({
            'Solver': 'cuOpt (GPU)',
            'Time (s)': f"{cuopt_time:.2f}",
            'Distance': f"{cuopt_obj:.2f}" if cuopt_obj != float('inf') else 'N/A',
            'Vehicles': cuopt_vehicles,
            'Status': 'Success' if results['cuopt']['status'] == 0 else 'Failed'
        })
    else:
        comparison.append({
            'Solver': 'cuOpt (GPU)',
            'Time (s)': 'Error',
            'Distance': 'N/A',
            'Vehicles': 0,
            'Status': 'Error'
        })

    df_comparison = pd.DataFrame(comparison)
    print(df_comparison.to_string(index=False))
    print()

    # Speedup analysis
    if ('error' not in results.get('gurobi', {}) and
        'error' not in results.get('cuopt', {})):

        gurobi_time = results['gurobi']['solve_time']
        cuopt_time = results['cuopt']['solve_time']

        if cuopt_time > 0:
            speedup = gurobi_time / cuopt_time
            print(f"⚡ Speedup: {speedup:.2f}x ({'cuOpt' if speedup > 1 else 'Gurobi'} is faster)")

        # Solution quality comparison
        gurobi_obj = results['gurobi'].get('objective')
        cuopt_obj = results['cuopt'].get('objective')

        if gurobi_obj and cuopt_obj:
            gap = abs(cuopt_obj - gurobi_obj) / gurobi_obj * 100
            print(f"📊 Solution gap: {gap:.2f}% (cuOpt vs Gurobi)")

    print(f"\n{'='*80}\n")

    return results, df_comparison


def save_comparison_report(results, df_comparison, output_file):
    """Save comparison results to Excel"""
    # Prepare summary data
    summary_data = {
        'Instance': [results['instance']],
        'Dimension': [results['dimension']],
        'Vehicles': [results['vehicles']],
        'Capacity': [results['capacity']],
        'Time_Limit': [results['time_limit']],
        'Timestamp': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
    }

    # Add Gurobi results
    if 'error' not in results.get('gurobi', {}):
        summary_data['Gurobi_Time'] = [results['gurobi']['solve_time']]
        summary_data['Gurobi_Distance'] = [results['gurobi'].get('objective')]
        summary_data['Gurobi_Vehicles'] = [results['gurobi'].get('vehicles_used')]
        summary_data['Gurobi_MIP_Gap'] = [results['gurobi'].get('mip_gap')]
    else:
        summary_data['Gurobi_Time'] = ['Error']
        summary_data['Gurobi_Distance'] = [None]
        summary_data['Gurobi_Vehicles'] = [0]
        summary_data['Gurobi_MIP_Gap'] = [None]

    # Add cuOpt results
    if 'error' not in results.get('cuopt', {}):
        summary_data['cuOpt_Time'] = [results['cuopt']['solve_time']]
        summary_data['cuOpt_Distance'] = [results['cuopt'].get('objective')]
        summary_data['cuOpt_Vehicles'] = [results['cuopt'].get('vehicles_used')]
    else:
        summary_data['cuOpt_Time'] = ['Error']
        summary_data['cuOpt_Distance'] = [None]
        summary_data['cuOpt_Vehicles'] = [0]

    # Calculate speedup
    if ('error' not in results.get('gurobi', {}) and
        'error' not in results.get('cuopt', {})):
        gurobi_time = results['gurobi']['solve_time']
        cuopt_time = results['cuopt']['solve_time']
        summary_data['Speedup'] = [gurobi_time / cuopt_time if cuopt_time > 0 else 0]
    else:
        summary_data['Speedup'] = [None]

    df_summary = pd.DataFrame(summary_data)

    # Save to Excel
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df_summary.to_excel(writer, sheet_name='Summary', index=False)
        df_comparison.to_excel(writer, sheet_name='Comparison', index=False)

    print(f"✅ Comparison report saved to: {output_file}")


def main():
    """Main execution"""
    if len(sys.argv) < 2:
        print("Usage: python compare_vrp_solvers.py <vrp_file> [num_vehicles] [time_limit]")
        print("\nExample:")
        print("  python compare_vrp_solvers.py datasets/vrp/A-n32-k5.vrp 5 600")
        sys.exit(1)

    vrp_file = sys.argv[1]
    num_vehicles = int(sys.argv[2]) if len(sys.argv) > 2 else None
    time_limit = int(sys.argv[3]) if len(sys.argv) > 3 else 600

    # Run comparison
    results, df_comparison = compare_solvers(vrp_file, num_vehicles, time_limit)

    # Save report
    output_dir = 'results/comparison/VRP'
    os.makedirs(output_dir, exist_ok=True)

    instance_name = os.path.basename(vrp_file).replace('.vrp', '')
    output_file = f"{output_dir}/comparison_{instance_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    save_comparison_report(results, df_comparison, output_file)

    return results


if __name__ == "__main__":
    main()
