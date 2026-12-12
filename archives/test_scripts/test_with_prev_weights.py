#!/usr/bin/env python3
"""測試帶 prev_weights 的情況"""
import subprocess
import json

window_size = 1680

# 先執行 period 1 獲取權重
print("執行 Period 1...")
result1 = subprocess.run(
    ['python3', 'solve_single_period_flexible.py', '1', str(window_size)],
    capture_output=True,
    text=True,
    timeout=30
)

# 解析 period 1 的結果
lines = result1.stdout.strip().split('\n')
prev_weights = None

for line in reversed(lines):
    line = line.strip()
    if line.startswith('{') and line.endswith('}'):
        try:
            parsed = json.loads(line)
            if 'w_plus' in parsed and 'w_minus' in parsed:
                prev_weights = json.dumps({
                    'w_plus': parsed['w_plus'],
                    'w_minus': parsed['w_minus']
                })
                print(f"✅ Period 1 成功，權重長度: {len(prev_weights)}")
                break
        except:
            pass

if not prev_weights:
    print("❌ Period 1 失敗，無法繼續")
    exit(1)

# 測試帶 prev_weights 的 period 2
print(f"\n執行 Period 2 (帶 prev_weights, 長度={len(prev_weights)})...")

result2 = subprocess.run(
    ['python3', 'solve_single_period_flexible.py', '2', str(window_size), prev_weights],
    capture_output=True,
    text=True,
    timeout=30
)

print(f"Return code: {result2.returncode}")
print(f"Stdout 長度: {len(result2.stdout)}")
print(f"Stderr 長度: {len(result2.stderr)}")

# 檢查是否能解析
lines2 = result2.stdout.strip().split('\n')
found = False

for line in reversed(lines2):
    line = line.strip()
    if line.startswith('{') and line.endswith('}'):
        try:
            parsed = json.loads(line)
            if 'period' in parsed and 'status' in parsed:
                print(f"✅ Period 2 解析成功: {parsed['status']}")
                found = True
                break
        except json.JSONDecodeError as e:
            print(f"⚠️  JSON 錯誤: {e}")

if not found:
    print("❌ Period 2 解析失敗")
    print("最後 5 行:")
    for line in lines2[-5:]:
        print(f"  {line[:100]}")
