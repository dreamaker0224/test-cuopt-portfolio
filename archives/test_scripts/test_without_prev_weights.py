#!/usr/bin/env python3
"""測試不傳遞 prev_weights 的批次執行"""
import subprocess
import json
import time

window_size = 1680

print("批次執行（不傳遞 prev_weights）:")
print("=" * 70)

failures = []
successes = []

for period in range(1, 21):
    cmd = ['python3', 'solve_single_period_flexible.py', str(period), str(window_size)]
    # ⚠️ 不傳遞 prev_weights
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
        env={'CUDA_VISIBLE_DEVICES': '0'}
    )
    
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
        print(f"✅ Period {period:2d}: {parsed['status']}")
    else:
        failures.append(period)
        print(f"❌ Period {period:2d}: FAILED (rc={result.returncode})")

print("\n" + "=" * 70)
print(f"成功率: {len(successes)}/20 = {len(successes)/20*100:.0f}%")
print(f"失敗: {len(failures)}")
