#!/usr/bin/env python3
"""
測試 Period 0-10 的穩定性
使用不等式約束版本的 Long-Only solver
"""

import subprocess
import json
import time
from datetime import datetime

# Configuration
WINDOW_SIZE = 60
NUM_PERIODS = 11  # Period 0-10

# Storage for results
results = []
prev_weights = None

print("=" * 80)
print(f"Period 0-10 穩定性測試")
print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
print()

# Run periods sequentially
for period in range(NUM_PERIODS):
    print(f"[Period {period}/{NUM_PERIODS-1}] ", end="", flush=True)

    start_time = time.time()

    # Build command
    cmd = [
        "python3",
        "solve_single_period_daily_long_only.py",
        str(period),
        str(WINDOW_SIZE)
    ]

    # Add prev_weights if available
    if prev_weights is not None:
        prev_weights_json = json.dumps(prev_weights)
        cmd.append(prev_weights_json)

    # Run solver
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes
        )

        # Parse JSON output
        if result.returncode == 0:
            output_lines = result.stdout.strip().split('\n')
            json_line = output_lines[-1]  # Last line should be JSON
            period_result = json.loads(json_line)

            # Store result
            results.append(period_result)

            # Update prev_weights for next period
            if period_result['success']:
                prev_weights = {
                    'w_plus': period_result['w_plus']
                }

                # Print status
                elapsed = time.time() - start_time
                print(f"✓ {period_result['status']} | "
                      f"Time: {elapsed:.2f}s | "
                      f"MV: {period_result['market_value']:.4f} | "
                      f"Long: {period_result['num_long']}")
            else:
                print(f"✗ {period_result['status']} | Error: {period_result.get('error', 'Unknown')}")
                break  # Stop on failure
        else:
            print(f"✗ Subprocess failed with code {result.returncode}")
            print(f"   stderr: {result.stderr[:200]}")
            break

    except subprocess.TimeoutExpired:
        print(f"✗ Timeout (>300s)")
        break
    except Exception as e:
        print(f"✗ Exception: {e}")
        break

print()
print("=" * 80)
print("測試結果總結")
print("=" * 80)

# Summary statistics
successful = [r for r in results if r['success']]
failed = [r for r in results if not r['success']]

print(f"總 Periods: {len(results)}")
print(f"成功: {len(successful)} ({100*len(successful)/len(results):.1f}%)")
print(f"失敗: {len(failed)} ({100*len(failed)/len(results) if len(results) > 0 else 0:.1f}%)")
print()

if successful:
    solve_times = [r['time'] for r in successful]
    market_values = [r['market_value'] for r in successful]
    num_longs = [r['num_long'] for r in successful]

    print("性能指標:")
    print(f"  平均求解時間: {sum(solve_times)/len(solve_times):.3f}s")
    print(f"  最長求解時間: {max(solve_times):.3f}s (Period {successful[solve_times.index(max(solve_times))]['period']})")
    print(f"  最短求解時間: {min(solve_times):.3f}s (Period {successful[solve_times.index(min(solve_times))]['period']})")
    print()

    print("Market Value 精度:")
    print(f"  範圍: [{min(market_values):.6f}, {max(market_values):.6f}]")
    print(f"  平均: {sum(market_values)/len(market_values):.6f}")
    print(f"  最大偏差: {max(abs(1.0 - mv) for mv in market_values):.6f}")
    print()

    print("Portfolio 多樣性:")
    print(f"  平均持倉數: {sum(num_longs)/len(num_longs):.1f}")
    print(f"  持倉範圍: [{min(num_longs)}, {max(num_longs)}]")
    print()

# Detailed results
print("=" * 80)
print("詳細結果")
print("=" * 80)
print(f"{'Period':<8} {'Status':<15} {'Time':<8} {'MV':<12} {'Long':<6} {'Obj':<12}")
print("-" * 80)

for r in results:
    if r['success']:
        print(f"{r['period']:<8} {r['status']:<15} {r['time']:<8.3f} "
              f"{r['market_value']:<12.6f} {r['num_long']:<6} {r['objective']:<12.6f}")
    else:
        print(f"{r['period']:<8} {r['status']:<15} {'N/A':<8} {'N/A':<12} {'N/A':<6} {'N/A':<12}")

print()
print(f"測試完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Save results to JSON
output_file = "test_periods_0_10_results.json"
with open(output_file, 'w') as f:
    json.dump({
        'test_date': datetime.now().isoformat(),
        'window_size': WINDOW_SIZE,
        'num_periods': NUM_PERIODS,
        'results': results,
        'summary': {
            'total': len(results),
            'successful': len(successful),
            'failed': len(failed),
            'success_rate': len(successful) / len(results) if len(results) > 0 else 0
        }
    }, f, indent=2)

print(f"\n結果已保存至: {output_file}")
