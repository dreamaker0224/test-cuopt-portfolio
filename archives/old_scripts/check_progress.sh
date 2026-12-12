#!/bin/bash
python3 << 'PYTHON'
import openpyxl
import os
from datetime import datetime

print(f"\n{'='*80}")
print(f"無 prev_weights 版本執行進度 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"{'='*80}\n")

total_completed = 0
total_success = 0
total_expected = 1774

for window in ['60d', '120d', '240d', '600d', '1200d']:
    file = f'results/cuopt/daily_no_prev_weights/omega_cuopt_{window}.xlsx'
    if os.path.exists(file):
        wb = openpyxl.load_workbook(file)
        summary = wb['Summary']
        rows = list(summary.iter_rows(min_row=2, values_only=True))
        completed = len([r for r in rows if r[0] is not None])
        success = len([r for r in rows if r[0] and r[1] in ['Optimal', 'FeasibleFound', 'TimeLimit']])
        failed = completed - success
        rate = success * 100 / completed if completed > 0 else 0
        
        total_completed += completed
        total_success += success
        
        icon = '✅' if rate == 100 else '⚠️' if rate >= 90 else '❌'
        print(f'{icon} {window}: {completed} periods, 成功 {success}, 失敗 {failed}, 成功率 {rate:.1f}%')
    else:
        print(f'⏸️  {window}: 尚未開始')

print(f"\n{'─'*80}")
print(f"總計: {total_completed}/{total_expected} periods ({total_completed/total_expected*100:.1f}%)")
print(f"整體成功率: {total_success/total_completed*100:.1f}%" if total_completed > 0 else "N/A")
print(f"{'─'*80}\n")
PYTHON
