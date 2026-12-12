#!/usr/bin/env python3
"""
測試完整 60d 窗口 (374 periods)
Long-Only 不等式約束版本
"""

import subprocess
import json
import time
from datetime import datetime
import sys

# Configuration
WINDOW_SIZE = 60
NUM_PERIODS = 374  # Full 60d window

# Storage for results
results = []
prev_weights = None

# Progress tracking
start_time = time.time()
last_checkpoint = 0
checkpoint_interval = 50  # Save every 50 periods

print("=" * 80)
print(f"60d 窗口完整測試 (Period 0-{NUM_PERIODS-1})")
print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
print()

# Run periods sequentially
for period in range(NUM_PERIODS):
    period_start = time.time()

    # Progress indicator
    if period % 10 == 0:
        elapsed = time.time() - start_time
        if period > 0:
            avg_time = elapsed / period
            eta = avg_time * (NUM_PERIODS - period)
            print(f"\n[Progress] {period}/{NUM_PERIODS} ({100*period/NUM_PERIODS:.1f}%) | "
                  f"Elapsed: {elapsed/60:.1f}m | ETA: {eta/60:.1f}m")
        else:
            print(f"\n[Progress] {period}/{NUM_PERIODS} (0.0%)")

    print(f"  P{period:03d}: ", end="", flush=True)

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
            json_line = output_lines[-1]
            period_result = json.loads(json_line)

            # Store result
            results.append(period_result)

            # Update prev_weights for next period
            if period_result['success']:
                prev_weights = {
                    'w_plus': period_result['w_plus']
                }

                # Print status
                print(f"{period_result['status'][:3]} {period_result['time']:.2f}s "
                      f"MV={period_result['market_value']:.4f} "
                      f"L={period_result['num_long']}")
            else:
                print(f"FAIL {period_result['status']}: {period_result.get('error', 'Unknown')[:50]}")
                # Continue but don't break - try next period without prev_weights
                prev_weights = None
        else:
            print(f"ERROR returncode={result.returncode}")
            error_result = {
                'period': period,
                'window_size': WINDOW_SIZE,
                'status': 'SubprocessError',
                'success': False,
                'error': result.stderr[:200] if result.stderr else 'Unknown error'
            }
            results.append(error_result)
            prev_weights = None

    except subprocess.TimeoutExpired:
        print(f"TIMEOUT (>300s)")
        timeout_result = {
            'period': period,
            'window_size': WINDOW_SIZE,
            'status': 'Timeout',
            'success': False,
            'error': 'Exceeded 300s time limit'
        }
        results.append(timeout_result)
        prev_weights = None
    except Exception as e:
        print(f"EXCEPTION: {str(e)[:50]}")
        exception_result = {
            'period': period,
            'window_size': WINDOW_SIZE,
            'status': 'Exception',
            'success': False,
            'error': str(e)[:200]
        }
        results.append(exception_result)
        prev_weights = None

    # Checkpoint save
    if (period + 1) % checkpoint_interval == 0:
        checkpoint_file = f"test_60d_checkpoint_{period+1}.json"
        with open(checkpoint_file, 'w') as f:
            json.dump({
                'checkpoint_period': period + 1,
                'results': results
            }, f, indent=2)
        print(f"    [Checkpoint saved: {checkpoint_file}]")

print()
print("=" * 80)
print("測試完成")
print("=" * 80)

# Final summary
total_time = time.time() - start_time
successful = [r for r in results if r['success']]
failed = [r for r in results if not r['success']]

print(f"\n總執行時間: {total_time/60:.1f} 分鐘")
print(f"總 Periods: {len(results)}")
print(f"成功: {len(successful)} ({100*len(successful)/len(results):.1f}%)")
print(f"失敗: {len(failed)} ({100*len(failed)/len(results):.1f}%)")
print()

if successful:
    solve_times = [r['time'] for r in successful]
    market_values = [r['market_value'] for r in successful]

    print("性能指標:")
    print(f"  平均求解時間: {sum(solve_times)/len(solve_times):.3f}s")
    print(f"  Market Value 範圍: [{min(market_values):.6f}, {max(market_values):.6f}]")
    print(f"  最大 MV 偏差: {max(abs(1.0 - mv) for mv in market_values):.6f}")

# Save final results
output_file = "test_60d_full_results.json"
with open(output_file, 'w') as f:
    json.dump({
        'test_date': datetime.now().isoformat(),
        'window_size': WINDOW_SIZE,
        'num_periods': NUM_PERIODS,
        'total_time_seconds': total_time,
        'results': results,
        'summary': {
            'total': len(results),
            'successful': len(successful),
            'failed': len(failed),
            'success_rate': len(successful) / len(results) if len(results) > 0 else 0
        }
    }, f, indent=2)

print(f"\n完整結果已保存至: {output_file}")
print(f"完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
