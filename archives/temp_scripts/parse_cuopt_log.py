#!/usr/bin/env python3
"""
Parse cuOpt log file and create Excel report
"""

import re
import pandas as pd
import sys

if len(sys.argv) < 2:
    print("Usage: python3 parse_cuopt_log.py <log_file> [excel_file]")
    sys.exit(1)

log_file = sys.argv[1]
excel_file = sys.argv[2] if len(sys.argv) > 2 else log_file.replace('.log', '.xlsx')

print("=" * 80)
print("  cuOpt Log Parser")
print("=" * 80)
print(f"Input:  {log_file}")
print(f"Output: {excel_file}")
print()

# Read log
with open(log_file, 'r') as f:
    content = f.read()

# Parse periods - split by cuOpt solve blocks
periods = []

# Find all cuOpt solve blocks (from "Solving a problem" to end of solve output)
solve_pattern = r'Solving a problem with (\d+) constraints.*?(?=Solving a problem|$)'
solve_blocks = re.findall(solve_pattern, content, re.DOTALL)

# If no blocks found with that pattern, try alternative: split by "Original problem:"
if not solve_blocks:
    # Split by "Original problem:" markers
    parts = re.split(r'(Original problem:.*?)(?=Original problem:|$)', content, flags=re.DOTALL)
    solve_blocks_text = [parts[i] + parts[i+1] for i in range(1, len(parts)-1, 2) if i+1 < len(parts)]

    # If still nothing, try one more approach: find blocks between solver initialization
    if not solve_blocks_text:
        solve_blocks_text = re.findall(r'Setting parameter.*?(?=Setting parameter|$)', content, re.DOTALL)
else:
    # Get full text blocks
    solve_blocks_text = re.findall(r'Solving a problem with.*?(?=Solving a problem|Setting parameter time_limit|$)', content, re.DOTALL)

# If still can't parse, fall back to finding all "Original problem" lines in order
if not solve_blocks_text or len(solve_blocks_text) < 5:
    solve_blocks_text = []
    # Find all sections with "Original problem:"
    orig_positions = [(m.start(), m.end()) for m in re.finditer(r'Original problem:', content)]
    for i, (start, end) in enumerate(orig_positions):
        # Extract block from start to next Original problem (or end of file)
        block_start = max(0, start - 500)  # Include some context before
        block_end = orig_positions[i+1][0] if i+1 < len(orig_positions) else len(content)
        solve_blocks_text.append(content[block_start:block_end])

for period_idx, block in enumerate(solve_blocks_text, 1):
    period_data = {'period': period_idx}

    # Original problem
    match = re.search(r'Original problem:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', block)
    if match:
        period_data['orig_constraints'] = int(match.group(1))
        period_data['orig_variables'] = int(match.group(2))
        period_data['orig_nonzeros'] = int(match.group(3))

    # Presolved problem
    match = re.search(r'Presolved problem:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', block)
    if match:
        period_data['pre_constraints'] = int(match.group(1))
        period_data['pre_variables'] = int(match.group(2))
        period_data['pre_nonzeros'] = int(match.group(3))

    # Size with cuts
    match = re.search(r'Size with cuts\s*:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', block)
    if match:
        period_data['cuts_constraints'] = int(match.group(1))
        period_data['cuts_variables'] = int(match.group(2))
        period_data['cuts_nonzeros'] = int(match.group(3))

        # Explosion ratio
        if period_data.get('pre_nonzeros'):
            ratio = period_data['cuts_nonzeros'] / period_data['pre_nonzeros']
            period_data['explosion_ratio'] = ratio

    # Cut pool size
    match = re.search(r'Cut pool size\s*:\s+(\d+)', block)
    if match:
        period_data['cut_pool_size'] = int(match.group(1))

    # Nodes explored
    match = re.search(r'Explored\s+(\d+)\s+nodes', block)
    if match:
        period_data['nodes_explored'] = int(match.group(1))

    # Root only
    if 'Optimal solution found at root node' in block:
        period_data['root_only'] = True
    elif 'Size with cuts' in block:
        period_data['root_only'] = False

    # Time (from "Time X.XX" in solve output)
    match = re.search(r'Time (\d+\.\d+)', block)
    if match:
        period_data['time'] = float(match.group(1))

    # Try alternative time format
    if 'time' not in period_data:
        match = re.search(r'total_solve_time (\d+\.\d+)', block)
        if match:
            period_data['time'] = float(match.group(1))

    # Status from solve output
    if 'Optimal solution found' in block:
        period_data['result'] = 'Optimal'

    periods.append(period_data)

# Create DataFrames
df_summary = pd.DataFrame(periods)

print(f"Parsed {len(periods)} periods\n")

# Nonzeros evolution
nz_data = []
for _, row in df_summary.iterrows():
    p = row['period']
    if pd.notna(row.get('orig_nonzeros')):
        nz_data.append({'period': p, 'stage': 'Original', 'stage_num': 1, 'nonzeros': row['orig_nonzeros']})
    if pd.notna(row.get('pre_nonzeros')):
        nz_data.append({'period': p, 'stage': 'Presolved', 'stage_num': 2, 'nonzeros': row['pre_nonzeros']})
    if pd.notna(row.get('cuts_nonzeros')):
        nz_data.append({'period': p, 'stage': 'WithCuts', 'stage_num': 3, 'nonzeros': row['cuts_nonzeros']})

df_nonzeros = pd.DataFrame(nz_data)

# Explosion analysis
if 'explosion_ratio' in df_summary.columns:
    df_explosion = df_summary[df_summary['explosion_ratio'].notna()][
        ['period', 'pre_nonzeros', 'cuts_nonzeros', 'explosion_ratio', 'cut_pool_size', 'nodes_explored']
    ].copy()
else:
    df_explosion = pd.DataFrame()

# Save to Excel
with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
    df_summary.to_excel(writer, sheet_name='Summary', index=False)
    df_nonzeros.to_excel(writer, sheet_name='Nonzeros_Evolution', index=False)
    if not df_explosion.empty:
        df_explosion.to_excel(writer, sheet_name='Explosion_Analysis', index=False)

print(f"✅ Excel created: {excel_file}\n")

# Print summary
print("=" * 80)
print("  Summary")
print("=" * 80)
print()

print("Nonzeros by period:")
for _, row in df_summary.iterrows():
    p = row['period']
    orig = row.get('orig_nonzeros', 'N/A')
    pre = row.get('pre_nonzeros', 'N/A')
    cuts = row.get('cuts_nonzeros', 'N/A')
    ratio = f"{row.get('explosion_ratio', 0):.0f}x" if pd.notna(row.get('explosion_ratio')) else "-"
    root = "✓" if row.get('root_only') else "✗"

    print(f"  Period {p}: {orig:>10} → {pre:>10} → {cuts:>15}  {ratio:>10}  Root: {root}")

print()

if not df_explosion.empty:
    print("⚠️  Explosions detected:")
    for _, row in df_explosion.iterrows():
        print(f"  Period {row['period']}: {row['pre_nonzeros']:,} → {row['cuts_nonzeros']:,} ({row['explosion_ratio']:.0f}x)")
    print()

print("=" * 80)
