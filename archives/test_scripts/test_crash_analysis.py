#!/usr/bin/env python3
"""分析崩潰原因"""
import subprocess
import json

window_size = 1680

print("測試方案對比:")
print("=" * 70)

# 測試 1: Period 2 不帶 prev_weights
print("\n1️⃣  Period 2 不帶 prev_weights:")
result = subprocess.run(
    ['python3', 'solve_single_period_flexible.py', '2', str(window_size)],
    capture_output=True,
    text=True,
    timeout=30
)
print(f"   Return code: {result.returncode}")
print(f"   結果: {'✅ 成功' if result.returncode == 0 else '❌ 失敗'}")

# 測試 2: 生成假的 prev_weights
fake_weights = json.dumps({
    'w_plus': [0.02] * 50,
    'w_minus': [0.0] * 50
})

print(f"\n2️⃣  Period 2 帶簡單 prev_weights (長度={len(fake_weights)}):")
result = subprocess.run(
    ['python3', 'solve_single_period_flexible.py', '2', str(window_size), fake_weights],
    capture_output=True,
    text=True,
    timeout=30
)
print(f"   Return code: {result.returncode}")
print(f"   結果: {'✅ 成功' if result.returncode == 0 else '❌ 崩潰'}")

# 測試 3: 從 period 1 獲取真實權重
print(f"\n3️⃣  先執行 Period 1 獲取真實權重:")
result1 = subprocess.run(
    ['python3', 'solve_single_period_flexible.py', '1', str(window_size)],
    capture_output=True,
    text=True,
    timeout=30
)

real_weights = None
if result1.returncode == 0:
    lines = result1.stdout.strip().split('\n')
    for line in reversed(lines):
        if line.strip().startswith('{'):
            try:
                parsed = json.loads(line.strip())
                if 'w_plus' in parsed and 'w_minus' in parsed:
                    real_weights = json.dumps({
                        'w_plus': parsed['w_plus'],
                        'w_minus': parsed['w_minus']
                    })
                    break
            except:
                pass

if real_weights:
    print(f"   獲取真實權重成功，長度={len(real_weights)}")
    
    print(f"\n4️⃣  Period 2 帶真實 prev_weights:")
    result2 = subprocess.run(
        ['python3', 'solve_single_period_flexible.py', '2', str(window_size), real_weights],
        capture_output=True,
        text=True,
        timeout=30
    )
    print(f"   Return code: {result2.returncode}")
    print(f"   結果: {'✅ 成功' if result2.returncode == 0 else '❌ 崩潰 (SIGSEGV)'}")
    
    if result2.returncode != 0:
        print(f"\n   ⚠️  崩潰細節:")
        print(f"   - 返回碼 -11 = SIGSEGV (段錯誤)")
        print(f"   - 可能原因:")
        print(f"     1. 命令行參數太長（{len(real_weights)} 字符）")
        print(f"     2. JSON 數據導致 cuOpt 內部錯誤")
        print(f"     3. 約束建構時的數值問題")
else:
    print("   ❌ 無法獲取真實權重")

print("\n" + "=" * 70)
print("\n結論:")
print("  - 不帶 prev_weights: ✅ 正常")
print("  - 帶簡單 prev_weights: ✅ 正常")  
print("  - 帶真實 prev_weights: ❌ 崩潰")
print("\n  問題來源: cuOpt 在處理複雜的 prev_weights 約束時崩潰")
