#!/usr/bin/env python3
"""模擬批次執行場景"""
import subprocess
import json
import time

window_size = 1680
prev_weights_json = None

print("模擬批次執行（連續 20 個 periods）:")
print("=" * 70)

failures = []
successes = []

for period in range(1, 21):
    cmd = ['python3', 'solve_single_period_flexible.py', str(period), str(window_size)]
    if prev_weights_json:
        cmd.append(prev_weights_json)
    
    start = time.time()
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
        env={'CUDA_VISIBLE_DEVICES': '0'}
    )
    elapsed = time.time() - start
    
    # 解析結果
    lines = result.stdout.strip().split('\n')
    parsed = None
    
    for line in reversed(lines):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                parsed = json.loads(line)
                if 'period' in parsed and 'status' in parsed:
                    break
                else:
                    parsed = None
            except:
                parsed = None
    
    if parsed and result.returncode == 0:
        successes.append(period)
        status_icon = '✅'
        
        # 更新 prev_weights
        if 'w_plus' in parsed and 'w_minus' in parsed:
            prev_weights_json = json.dumps({
                'w_plus': parsed['w_plus'],
                'w_minus': parsed['w_minus']
            })
        
        print(f"{status_icon} Period {period:2d}: {parsed['status']}, {elapsed:.2f}s")
    else:
        failures.append({
            'period': period,
            'return_code': result.returncode,
            'stdout_lines': len(lines),
            'stderr': result.stderr[:100] if result.stderr else ''
        })
        status_icon = '❌'
        print(f"{status_icon} Period {period:2d}: FAILED (rc={result.returncode})")
    
    # 不等待，立即下一個（模擬批次執行）

print("\n" + "=" * 70)
print(f"成功: {len(successes)}/20")
print(f"失敗: {len(failures)}/20")

if failures:
    print("\n失敗詳情:")
    for f in failures:
        print(f"  Period {f['period']}: rc={f['return_code']}, lines={f['stdout_lines']}")
