#!/bin/bash
# Run cuOpt locally with output capture and Excel logging

WINDOW_NAME="${1:-1d}"
WINDOW_SIZE="${2:-7}"

OUTPUT_LOG="cuopt_trace_${WINDOW_NAME}.log"
EXCEL_FILE="cuopt_trace_${WINDOW_NAME}.xlsx"

echo "════════════════════════════════════════════════════════════════"
echo "  cuOpt Local Trace with Excel Logging"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Configuration:"
echo "  Window: $WINDOW_NAME ($WINDOW_SIZE periods)"
echo "  Output log: $OUTPUT_LOG"
echo "  Excel file: $EXCEL_FILE"
echo ""

# Run and capture output
python3 omega_cuopt_local_trace.py $WINDOW_NAME $WINDOW_SIZE 2>&1 | tee $OUTPUT_LOG

# Parse log and create Excel
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Parsing log to Excel..."
echo "════════════════════════════════════════════════════════════════"

python3 << 'PYTHON_SCRIPT'
import re
import pandas as pd
import sys

log_file = sys.argv[1]
excel_file = sys.argv[2]

print(f"Reading log: {log_file}")

with open(log_file, 'r') as f:
    content = f.read()

# Parse periods
periods = []
period_blocks = re.split(r'Period \d+/', content)

for i, block in enumerate(period_blocks[1:], 1):
    period_data = {'period': i}

    # Original problem
    match = re.search(r'Original problem:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', block)
    if match:
        period_data['original_constraints'] = int(match.group(1))
        period_data['original_variables'] = int(match.group(2))
        period_data['original_nonzeros'] = int(match.group(3))

    # Presolved
    match = re.search(r'Presolved problem:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', block)
    if match:
        period_data['presolved_constraints'] = int(match.group(1))
        period_data['presolved_variables'] = int(match.group(2))
        period_data['presolved_nonzeros'] = int(match.group(3))

    # With cuts
    match = re.search(r'Size with cuts\s*:\s+(\d+)\s+constraints,\s+(\d+)\s+variables,\s+(-?\d+)\s+nonzeros', block)
    if match:
        period_data['withcuts_constraints'] = int(match.group(1))
        period_data['withcuts_variables'] = int(match.group(2))
        period_data['withcuts_nonzeros'] = int(match.group(3))
        period_data['has_cuts'] = True

        # Calculate explosion ratio
        if period_data.get('presolved_nonzeros'):
            ratio = period_data['withcuts_nonzeros'] / period_data['presolved_nonzeros']
            period_data['explosion_ratio'] = f"{ratio:.0f}x"
    else:
        period_data['has_cuts'] = False

    # Cut pool
    match = re.search(r'Cut pool size\s*:\s+(\d+)', block)
    if match:
        period_data['cut_pool_size'] = int(match.group(1))

    # Nodes
    match = re.search(r'Explored\s+(\d+)\s+nodes', block)
    if match:
        period_data['nodes_explored'] = int(match.group(1))

    # Root only
    if 'Optimal solution found at root node' in block:
        period_data['root_only'] = True
    else:
        period_data['root_only'] = False

    # Status
    if '✅' in block:
        period_data['status'] = 'Success'
    elif '❌' in block:
        period_data['status'] = 'Failed'

    periods.append(period_data)

# Create DataFrame
df = pd.DataFrame(periods)

# Save to Excel
print(f"Saving to Excel: {excel_file}")

with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
    # Summary sheet
    df.to_excel(writer, sheet_name='Summary', index=False)

    # Nonzeros evolution sheet
    nz_data = []
    for _, row in df.iterrows():
        if pd.notna(row.get('original_nonzeros')):
            nz_data.append({
                'period': row['period'],
                'stage': 'Original',
                'nonzeros': row['original_nonzeros']
            })
        if pd.notna(row.get('presolved_nonzeros')):
            nz_data.append({
                'period': row['period'],
                'stage': 'Presolved',
                'nonzeros': row['presolved_nonzeros']
            })
        if pd.notna(row.get('withcuts_nonzeros')):
            nz_data.append({
                'period': row['period'],
                'stage': 'WithCuts',
                'nonzeros': row['withcuts_nonzeros']
            })

    df_nz = pd.DataFrame(nz_data)
    df_nz.to_excel(writer, sheet_name='Nonzeros_Evolution', index=False)

    # Explosion analysis
    explosion = df[df['has_cuts'] == True][['period', 'presolved_nonzeros', 'withcuts_nonzeros', 'explosion_ratio', 'cut_pool_size', 'nodes_explored']]
    explosion.to_excel(writer, sheet_name='Explosion_Analysis', index=False)

print("✅ Excel created successfully")
print(f"\n📊 Summary:")
print(df[['period', 'original_nonzeros', 'presolved_nonzeros', 'withcuts_nonzeros', 'has_cuts', 'status']].to_string(index=False))

PYTHON_SCRIPT

python3 -c "$(cat << 'EOF'
import sys
# The parsing script
EOF
)" $OUTPUT_LOG $EXCEL_FILE

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Completed!"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📄 Output log: $OUTPUT_LOG"
echo "📊 Excel file: $EXCEL_FILE"
echo ""
echo "Open $EXCEL_FILE to analyze nonzeros explosion"
echo ""
