#!/usr/bin/env python3
"""
Compare performance between Gurobi (CPU) and cuOpt (GPU) implementations
"""

import pandas as pd
import numpy as np
import os

print("=" * 100)
print("GUROBI (CPU) vs cuOpt (GPU) - PERFORMANCE COMPARISON")
print("=" * 100)
print()

# Directories
gurobi_dir = 'results/gurobi/trading_time'
cuopt_dir = 'results/cuopt/trading_time'

# Windows to compare
windows = ['1d', '1w', '1m', '3m', '1y']
window_names = {
    '1d': '1 Day (7h)',
    '1w': '1 Week (35h)',
    '1m': '1 Month (140h)',
    '3m': '3 Months (420h)',
    '1y': '1 Year (1680h)'
}

comparison_data = []

for window in windows:
    gurobi_file = f'{gurobi_dir}/omega_gurobi_{window}.xlsx'
    cuopt_file = f'{cuopt_dir}/omega_cuopt_{window}.xlsx'

    row = {'Window': window_names[window]}

    # Load Gurobi results
    if os.path.exists(gurobi_file):
        try:
            params_g = pd.read_excel(gurobi_file, sheet_name='Params')
            perf_g = pd.read_excel(gurobi_file, sheet_name='Performance')
            summary_g = pd.read_excel(gurobi_file, sheet_name='Summary')

            param_dict_g = dict(zip(params_g['Parameter'], params_g['Value']))

            row['Gurobi_Total_Min'] = param_dict_g.get('TOTAL_TIME_SECONDS', 0) / 60
            row['Gurobi_Avg_Solve'] = perf_g['solve_time'].mean()
            row['Gurobi_Success'] = f"{100*sum(summary_g['status']=='optimal')/len(summary_g):.1f}%"
            row['Gurobi_Obj'] = summary_g['objective'].mean()
        except Exception as e:
            print(f"Warning loading Gurobi {window}: {e}")
            row['Gurobi_Total_Min'] = None
            row['Gurobi_Avg_Solve'] = None
            row['Gurobi_Success'] = 'N/A'
            row['Gurobi_Obj'] = None
    else:
        print(f"Gurobi file not found: {gurobi_file}")
        row['Gurobi_Total_Min'] = None
        row['Gurobi_Avg_Solve'] = None
        row['Gurobi_Success'] = 'N/A'
        row['Gurobi_Obj'] = None

    # Load cuOpt results
    if os.path.exists(cuopt_file):
        try:
            params_c = pd.read_excel(cuopt_file, sheet_name='Params')
            perf_c = pd.read_excel(cuopt_file, sheet_name='Performance')
            summary_c = pd.read_excel(cuopt_file, sheet_name='Summary')

            param_dict_c = dict(zip(params_c['Parameter'], params_c['Value']))

            row['cuOpt_Total_Min'] = param_dict_c.get('TOTAL_TIME_SECONDS', 0) / 60
            row['cuOpt_Avg_Solve'] = perf_c['solve_time'].mean()
            row['cuOpt_Success'] = f"{100*sum(summary_c['status']=='optimal')/len(summary_c):.1f}%"
            row['cuOpt_Obj'] = summary_c['objective'].mean()
        except Exception as e:
            print(f"Warning loading cuOpt {window}: {e}")
            row['cuOpt_Total_Min'] = None
            row['cuOpt_Avg_Solve'] = None
            row['cuOpt_Success'] = 'N/A'
            row['cuOpt_Obj'] = None
    else:
        print(f"cuOpt file not found: {cuopt_file}")
        row['cuOpt_Total_Min'] = None
        row['cuOpt_Avg_Solve'] = None
        row['cuOpt_Success'] = 'N/A'
        row['cuOpt_Obj'] = None

    # Calculate speedup
    if row['Gurobi_Avg_Solve'] and row['cuOpt_Avg_Solve']:
        row['Speedup'] = row['Gurobi_Avg_Solve'] / row['cuOpt_Avg_Solve']
    else:
        row['Speedup'] = None

    comparison_data.append(row)

# Create DataFrame
df = pd.DataFrame(comparison_data)

# Display results
print("1. TOTAL EXECUTION TIME")
print("-" * 100)
print(f"{'Window':<15} {'Gurobi (min)':<15} {'cuOpt (min)':<15} {'Speedup':<15}")
print("-" * 100)
for _, row in df.iterrows():
    g_time = f"{row['Gurobi_Total_Min']:.2f}" if row['Gurobi_Total_Min'] else "N/A"
    c_time = f"{row['cuOpt_Total_Min']:.2f}" if row['cuOpt_Total_Min'] else "N/A"

    if row['Gurobi_Total_Min'] and row['cuOpt_Total_Min']:
        speedup = row['Gurobi_Total_Min'] / row['cuOpt_Total_Min']
        speedup_str = f"{speedup:.2f}x"
    else:
        speedup_str = "N/A"

    print(f"{row['Window']:<15} {g_time:<15} {c_time:<15} {speedup_str:<15}")

print()
print("2. AVERAGE SOLVE TIME PER PERIOD")
print("-" * 100)
print(f"{'Window':<15} {'Gurobi (s)':<15} {'cuOpt (s)':<15} {'Speedup':<15}")
print("-" * 100)
for _, row in df.iterrows():
    g_solve = f"{row['Gurobi_Avg_Solve']:.4f}" if row['Gurobi_Avg_Solve'] else "N/A"
    c_solve = f"{row['cuOpt_Avg_Solve']:.4f}" if row['cuOpt_Avg_Solve'] else "N/A"
    speedup_str = f"{row['Speedup']:.2f}x" if row['Speedup'] else "N/A"

    print(f"{row['Window']:<15} {g_solve:<15} {c_solve:<15} {speedup_str:<15}")

print()
print("3. SOLUTION QUALITY")
print("-" * 100)
print(f"{'Window':<15} {'Gurobi Obj':<15} {'cuOpt Obj':<15} {'Difference':<15}")
print("-" * 100)
for _, row in df.iterrows():
    g_obj = f"{row['Gurobi_Obj']:.6f}" if row['Gurobi_Obj'] is not None else "N/A"
    c_obj = f"{row['cuOpt_Obj']:.6f}" if row['cuOpt_Obj'] is not None else "N/A"

    if row['Gurobi_Obj'] is not None and row['cuOpt_Obj'] is not None:
        diff = abs(row['Gurobi_Obj'] - row['cuOpt_Obj'])
        diff_str = f"{diff:.6f}"
    else:
        diff_str = "N/A"

    print(f"{row['Window']:<15} {g_obj:<15} {c_obj:<15} {diff_str:<15}")

print()
print("4. SUCCESS RATES")
print("-" * 100)
print(f"{'Window':<15} {'Gurobi':<15} {'cuOpt':<15}")
print("-" * 100)
for _, row in df.iterrows():
    print(f"{row['Window']:<15} {row['Gurobi_Success']:<15} {row['cuOpt_Success']:<15}")

# Calculate overall statistics
print()
print("=" * 100)
print("OVERALL STATISTICS")
print("=" * 100)

valid_speedups = [row['Speedup'] for row in comparison_data if row['Speedup'] is not None]
if valid_speedups:
    print(f"Average Speedup (cuOpt vs Gurobi): {np.mean(valid_speedups):.2f}x")
    print(f"Median Speedup: {np.median(valid_speedups):.2f}x")
    print(f"Min Speedup: {np.min(valid_speedups):.2f}x")
    print(f"Max Speedup: {np.max(valid_speedups):.2f}x")
else:
    print("No valid speedup data available")

# Save comparison to Excel
output_file = 'results/gurobi_vs_cuopt_comparison.xlsx'
df.to_excel(output_file, index=False)
print(f"\n✓ Detailed comparison saved to: {output_file}")

print()
print("=" * 100)
