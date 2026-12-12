#!/bin/bash
python3 << 'PYTHON'
import openpyxl
import os
import numpy as np
from datetime import datetime

print(f"\n{'='*80}")
print(f"軟約束版本執行進度 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"{'='*80}\n")

windows = [('60d', 374), ('120d', 371), ('240d', 365), ('600d', 347), ('1200d', 317)]

total_completed = 0
total_success = 0
total_expected = 1774

for window_name, expected in windows:
    file = f'results/cuopt/daily_soft_constraint/omega_cuopt_{window_name}.xlsx'
    if os.path.exists(file):
        wb = openpyxl.load_workbook(file)
        summary = wb['Summary']
        rows = list(summary.iter_rows(min_row=2, values_only=True))
        completed_rows = [r for r in rows if r[0] is not None]
        
        completed = len(completed_rows)
        success = len([r for r in completed_rows if r[1] in ['Optimal', 'FeasibleFound', 'TimeLimit']])
        failed = completed - success
        
        total_completed += completed
        total_success += success
        
        # 統計狀態
        statuses = {}
        for r in completed_rows:
            status = r[1]
            statuses[status] = statuses.get(status, 0) + 1
        
        parse_errors = statuses.get('ParseError', 0)
        
        if completed >= expected:
            icon = '✅'
            status_text = f"完成 {completed}/{expected}"
        else:
            icon = '⏳'
            status_text = f"進行中 {completed}/{expected} ({completed/expected*100:.1f}%)"
        
        print(f"{icon} {window_name}:")
        print(f"   {status_text}, 成功率: {success/completed*100:.1f}%")
        if parse_errors > 0:
            print(f"   ❌ ParseError: {parse_errors} 個")
        
        times = [r[2] for r in completed_rows if r[2] is not None]
        if times and completed < expected:
            avg_time = np.mean(times)
            remaining = expected - completed
            est_hours = remaining * avg_time / 3600
            print(f"   平均: {avg_time:.2f}s, 預估剩餘: {est_hours:.1f}h")
        print()

print(f"{'─'*80}")
print(f"總計: {total_completed}/{total_expected} ({total_completed/total_expected*100:.1f}%)")
if total_completed > 0:
    print(f"成功率: {total_success/total_completed*100:.1f}%")
print(f"{'─'*80}\n")
PYTHON
