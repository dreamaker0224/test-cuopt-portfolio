#!/usr/bin/env python3
"""
Reorder MPS file to put integer variables (z) FIRST
"""

import sys
import re

def reorder_mps_z_first(input_mps, output_mps):
    """
    Reorder MPS file to put z variables first in COLUMNS section

    Standard MPS:
      COLUMNS
        w_0 ...
        w_1 ...
        MARK 'INTORG'
        z_0 ...
        z_1 ...
        MARK 'INTEND'

    Reordered MPS:
      COLUMNS
        z_0 ...
        z_1 ...
        w_0 ...
        w_1 ...
    """
    print(f"Reordering MPS file...")
    print(f"  Input:  {input_mps}")
    print(f"  Output: {output_mps}")

    with open(input_mps, 'r') as f:
        lines = f.readlines()

    # Find sections
    columns_start = None
    intorg_start = None
    intend_end = None
    rhs_start = None

    for i, line in enumerate(lines):
        if line.startswith('COLUMNS'):
            columns_start = i
        elif "'INTORG'" in line:
            intorg_start = i
        elif "'INTEND'" in line:
            intend_end = i
        elif line.startswith('RHS'):
            rhs_start = i
            break

    if not all([columns_start, intorg_start, intend_end, rhs_start]):
        print("✗ Error: Could not find all required sections")
        print(f"  COLUMNS: {columns_start}, INTORG: {intorg_start}, INTEND: {intend_end}, RHS: {rhs_start}")
        return False

    print(f"\n  Section positions:")
    print(f"    COLUMNS: line {columns_start}")
    print(f"    INTORG:  line {intorg_start}")
    print(f"    INTEND:  line {intend_end}")
    print(f"    RHS:     line {rhs_start}")

    # Extract sections
    header = lines[:columns_start+1]  # Up to and including COLUMNS
    continuous_vars = lines[columns_start+1:intorg_start]  # w, l_p, l_m, ita, psi
    # Skip INTORG marker
    integer_vars = lines[intorg_start+1:intend_end]  # z variables
    # Skip INTEND marker
    rest = lines[rhs_start:]  # RHS, BOUNDS, ENDATA

    print(f"\n  Variable counts:")
    print(f"    Integer vars (z):    {len(integer_vars)} lines")
    print(f"    Continuous vars:     {len(continuous_vars)} lines")

    # Reconstruct with z first
    new_lines = (
        header +
        integer_vars +  # z FIRST (no MARKER needed since all vars are ordered)
        continuous_vars +  # Then continuous vars
        rest
    )

    # Write output
    with open(output_mps, 'w') as f:
        f.writelines(new_lines)

    print(f"\n✓ Reordered MPS written to: {output_mps}")

    # Verify
    with open(output_mps, 'r') as f:
        for i, line in enumerate(f):
            if line.startswith('COLUMNS'):
                # Read next 5 variable lines
                next_lines = []
                for j in range(5):
                    next_line = f.readline().strip()
                    if next_line and not next_line.startswith(' '):
                        var_name = next_line.split()[0]
                        next_lines.append(var_name)

                print(f"\n  First variables in reordered MPS: {next_lines[:5]}")

                if next_lines and next_lines[0].startswith('z_'):
                    print("  ✓ SUCCESS: z variables are now FIRST!")
                    return True
                else:
                    print("  ⚠ Warning: First variable is not z")
                    return False
                break

    return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python reorder_mps_z_first.py <input.mps> [output.mps]")
        print("\nExample:")
        print("  python reorder_mps_z_first.py omega_60d.mps omega_60d_z_first.mps")
        sys.exit(1)

    input_mps = sys.argv[1]
    output_mps = sys.argv[2] if len(sys.argv) > 2 else input_mps.replace('.mps', '_z_first.mps')

    print("="*80)
    print("Reorder MPS: Put Integer Variables (z) FIRST")
    print("="*80)
    print()

    success = reorder_mps_z_first(input_mps, output_mps)

    print()
    print("="*80)
    if success:
        print("✓ Reordering completed successfully!")
    else:
        print("✗ Reordering failed or could not verify")
    print("="*80)

    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
