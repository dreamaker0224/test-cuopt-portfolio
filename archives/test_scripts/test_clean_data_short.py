#!/usr/bin/env python3
"""
測試清理過的數據集 + 原始等式約束
只執行 60d 窗口的前 20 個 periods（包含原本的崩潰點 Period 8）
"""

import subprocess
import json
import time
import os
from datetime import datetime

WINDOW_SIZE = 60
NUM_TEST_PERIODS = 20  # 測試前 20 個 periods
prev_weights_json = None

print("="*80)
print("測試：清理過的數據集 + 原始等式約束")
print("="*80)
print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"窗口: 60d")
print(f"測試 periods: {NUM_TEST_PERIODS}")
print(f"重點: Period 8（原崩潰點）")
print("="*80)
print()

stats = {
    'Optimal': 0,
    'FeasibleFound': 0,
    'TimeLimit': 0,
    'NoTermination': 0,
    'ParseError': 0,
    'Timeout': 0,
    'Error': 0
}

start_time = time.time()

for period_idx in range(NUM_TEST_PERIODS):
    cmd = ['python3', 'solve_single_period_daily.py', str(period_idx), str(WINDOW_SIZE)]

    if prev_weights_json:
        cmd.append(prev_weights_json)

    try:
        # 設置環境變量：只使用 GPU 0
        env = os.environ.copy()
        env['CUDA_VISIBLE_DEVICES'] = '0'

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,
            env=env
        )

        # 解析結果
        output = result.stdout.strip()
        lines = output.split('\n')

        # 從後往前找 JSON
        parsed = None
        for line in reversed(lines):
            line = line.strip()
            if line.startswith('{') and line.endswith('}'):
                try:
                    parsed = json.loads(line)
                    if 'period' in parsed and 'status' in parsed:
                        break
                except json.JSONDecodeError:
                    continue

        if parsed is None:
            parsed = {
                'period': period_idx,
                'status': 'ParseError',
                'success': False,
                'error': 'Could not find valid JSON output'
            }

        # 統計
        status = parsed.get('status', 'Unknown')
        if status in stats:
            stats[status] += 1

        # 顯示結果
        if parsed.get('success'):
            icon = '✅'
            print(f"{icon} Period {period_idx + 1}: {status}, "
                  f"{parsed.get('time', 0):.3f}s, MV={parsed.get('market_value', 0):.2f}")

            # 更新 prev_weights
            if 'w_plus' in parsed and 'w_minus' in parsed:
                prev_weights_json = json.dumps({
                    'w_plus': parsed['w_plus'],
                    'w_minus': parsed['w_minus']
                })
        else:
            icon = '❌'
            print(f"{icon} Period {period_idx + 1}: {status}")
            if period_idx == 8:
                print(f"   ⚠️  原崩潰點 Period 8 失敗！")

    except subprocess.TimeoutExpired:
        stats['Timeout'] += 1
        print(f"❌ Period {period_idx + 1}: Timeout")
    except Exception as e:
        stats['Error'] += 1
        print(f"❌ Period {period_idx + 1}: Error - {str(e)[:50]}")

elapsed = time.time() - start_time

print()
print("="*80)
print("測試完成")
print("="*80)
print(f"結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"總時間: {elapsed:.1f}s ({elapsed/60:.1f} 分鐘)")
print()
print("結果統計:")
total = sum(stats.values())
for status, count in sorted(stats.items()):
    if count > 0:
        print(f"  {status}: {count} ({count/total*100:.1f}%)")

success_count = stats['Optimal'] + stats['FeasibleFound'] + stats['TimeLimit']
print(f"\n總成功率: {success_count}/{total} ({success_count/total*100:.1f}%)")

if stats['ParseError'] == 0:
    print("\n✅ 無 ParseError！清理過的數據集成功！")
else:
    print(f"\n❌ 仍有 {stats['ParseError']} 個 ParseError，需改用軟約束版本")
