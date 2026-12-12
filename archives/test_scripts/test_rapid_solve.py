#!/usr/bin/env python3
"""測試快速連續執行是否導致問題"""
import subprocess
import json
import time

results = []
for period in [3, 6, 8, 10]:  # 測試失敗的 periods
    print(f"測試 period {period}...")
    
    start = time.time()
    result = subprocess.run(
        ['python3', 'solve_single_period_flexible.py', str(period), '2520'],
        capture_output=True,
        text=True,
        timeout=30
    )
    elapsed = time.time() - start
    
    # 解析 JSON
    lines = result.stdout.strip().split('\n')
    json_found = False
    for line in reversed(lines):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                parsed = json.loads(line)
                if 'period' in parsed and 'status' in parsed:
                    json_found = True
                    results.append({
                        'period': period,
                        'success': True,
                        'status': parsed['status'],
                        'time': elapsed
                    })
                    break
            except:
                pass
    
    if not json_found:
        results.append({
            'period': period,
            'success': False,
            'time': elapsed,
            'output_lines': len(lines)
        })
    
    # ⚠️ 沒有等待，立即下一個
    print(f"  完成，{elapsed:.2f}s")

print("\n結果：")
for r in results:
    status = "✅" if r['success'] else "❌"
    print(f"{status} Period {r['period']}: {r}")
