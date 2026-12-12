#!/usr/bin/env python3
"""測試 ParseError periods"""
import subprocess
import json

test_periods = [2, 5, 6, 7, 9]
window_size = 1680

print("測試 ParseError periods:")
print("=" * 70)

for period in test_periods:
    print(f"\n測試 Period {period}:")
    
    # 方法1：直接執行
    result = subprocess.run(
        ['python3', 'solve_single_period_flexible.py', str(period), str(window_size)],
        capture_output=True,
        text=True,
        timeout=30
    )
    
    # 分析輸出
    output = result.stdout
    stderr = result.stderr
    
    print(f"  stdout 行數: {len(output.split(chr(10)))}")
    print(f"  stderr 行數: {len(stderr.split(chr(10))) if stderr else 0}")
    print(f"  return code: {result.returncode}")
    
    # 嘗試解析 JSON
    lines = output.strip().split('\n')
    json_found = False
    
    for line in reversed(lines):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                parsed = json.loads(line)
                if 'period' in parsed and 'status' in parsed:
                    json_found = True
                    print(f"  ✅ JSON 解析成功: status={parsed['status']}")
                    break
            except json.JSONDecodeError as e:
                print(f"  ⚠️  JSON 解析失敗: {e}")
                print(f"  行內容（前100字符）: {line[:100]}")
    
    if not json_found:
        print(f"  ❌ 找不到有效 JSON")
        print(f"  最後 3 行:")
        for line in lines[-3:]:
            print(f"    {line[:100]}")

print("\n" + "=" * 70)
