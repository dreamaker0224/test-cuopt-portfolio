#!/usr/bin/env python3
"""
進程隔離測試 - 使用獨立進程求解每個 period
測試是否能解決 GPU 記憶體累積問題
"""

import subprocess
import json
import time
import os
import pandas as pd

print("=" * 80)
print("進程隔離測試 - 每個 Period 使用獨立進程")
print("=" * 80)
print()

# 測試參數
START_PERIOD = 3250
NUM_PERIODS = 20  # 測試 20 個 periods

print(f"測試範圍: Period {START_PERIOD} ~ {START_PERIOD + NUM_PERIODS - 1}")
print(f"策略: 每個 period 在獨立進程中執行")
print(f"目標: 驗證 GPU 記憶體不會累積")
print()

# 記錄 GPU 記憶體使用
def get_gpu_memory():
    """獲取 GPU 0 的記憶體使用（MB）"""
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits', '-i', '0'],
            capture_output=True,
            text=True,
            check=True
        )
        return int(result.stdout.strip())
    except:
        return None

# 結果記錄
results = []
gpu_memory_trace = []

prev_weights_json = None

print("開始執行...")
print("-" * 80)

start_time = time.time()

for i in range(NUM_PERIODS):
    period = START_PERIOD + i

    # 記錄執行前的 GPU 記憶體
    gpu_mem_before = get_gpu_memory()

    # 調用獨立進程求解
    cmd = ['python3', 'solve_single_period.py', str(period)]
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
            timeout=600,  # 10 分鐘超時
            env=env
        )

        # 解析結果
        output = result.stdout.strip()

        # 找到 JSON 輸出（最後一行應該是 JSON）
        lines = output.split('\n')
        json_line = None
        for line in reversed(lines):
            if line.startswith('{'):
                json_line = line
                break

        if json_line:
            data = json.loads(json_line)
            results.append(data)

            # 記錄執行後的 GPU 記憶體
            gpu_mem_after = get_gpu_memory()

            gpu_memory_trace.append({
                'period': period,
                'before': gpu_mem_before,
                'after': gpu_mem_after,
                'delta': gpu_mem_after - gpu_mem_before if gpu_mem_before and gpu_mem_after else None
            })

            # 如果成功，保存權重供下一個 period 使用
            if data.get('success') and data.get('status') in ['Optimal', 'FeasibleFound']:
                prev_weights_json = json.dumps({
                    'w_plus': data['w_plus'],
                    'w_minus': data['w_minus']
                })

                status_icon = '✅' if data['status'] == 'Optimal' else '⚠️'
                print(f"{status_icon} Period {period}: {data['status']}, {data['time']:.3f}s, "
                      f"GPU: {gpu_mem_before}→{gpu_mem_after} MB ({gpu_mem_after - gpu_mem_before:+d} MB)")
            else:
                print(f"❌ Period {period}: {data.get('status', 'Unknown')}")
        else:
            print(f"❌ Period {period}: Failed to parse output")
            print(f"   stdout: {output[:200]}")
            results.append({'period': period, 'status': 'ParseError', 'success': False})

    except subprocess.TimeoutExpired:
        print(f"❌ Period {period}: Timeout")
        results.append({'period': period, 'status': 'Timeout', 'success': False})
    except Exception as e:
        print(f"❌ Period {period}: {type(e).__name__}: {e}")
        results.append({'period': period, 'status': 'Error', 'success': False, 'error': str(e)})

total_time = time.time() - start_time

print("-" * 80)
print(f"\n執行完成！總時間: {total_time:.1f}s ({total_time/NUM_PERIODS:.2f}s/period)")
print()

# 統計結果
print("=" * 80)
print("結果統計")
print("=" * 80)

statuses = {}
for r in results:
    status = r.get('status', 'Unknown')
    statuses[status] = statuses.get(status, 0) + 1

for status, count in sorted(statuses.items()):
    print(f"  {status}: {count} ({count/NUM_PERIODS*100:.1f}%)")

print()

# GPU 記憶體分析
print("=" * 80)
print("GPU 記憶體分析")
print("=" * 80)

if gpu_memory_trace:
    df_gpu = pd.DataFrame(gpu_memory_trace)

    print(f"\nGPU 記憶體使用 (MB):")
    print(f"  起始: {df_gpu['before'].iloc[0]} MB")
    print(f"  結束: {df_gpu['after'].iloc[-1]} MB")
    print(f"  變化: {df_gpu['after'].iloc[-1] - df_gpu['before'].iloc[0]:+d} MB")
    print(f"  平均每次: {df_gpu['delta'].mean():.2f} MB")
    print(f"  最大增加: {df_gpu['delta'].max():.0f} MB")

    print(f"\nGPU 記憶體軌跡（每 5 個 period）:")
    for i in range(0, len(df_gpu), 5):
        row = df_gpu.iloc[i]
        print(f"  Period {row['period']}: {row['before']} → {row['after']} MB ({row['delta']:+.0f} MB)")

    # 檢查是否有累積
    start_mem = df_gpu['before'].iloc[0]
    end_mem = df_gpu['after'].iloc[-1]

    print()
    if end_mem - start_mem > 1000:  # 超過 1GB
        print("⚠️  警告: GPU 記憶體累積明顯（超過 1GB）")
    elif end_mem - start_mem > 100:  # 超過 100MB
        print("⚠️  注意: GPU 記憶體有輕微累積（超過 100MB）")
    else:
        print("✅ GPU 記憶體穩定，無明顯累積！")

print()
print("=" * 80)
print("結論")
print("=" * 80)

success_rate = sum(1 for r in results if r.get('success')) / len(results) * 100

print(f"""
成功率: {success_rate:.1f}%
平均時間: {total_time/NUM_PERIODS:.2f}s/period
GPU 記憶體: {'穩定 ✅' if end_mem - start_mem < 100 else '累積 ⚠️'}

進程隔離策略評估:
{'✅ 成功！進程隔離有效防止 GPU 記憶體累積' if success_rate > 95 and end_mem - start_mem < 100 else '⚠️  需要進一步調整'}
""")

# 保存結果
df_results = pd.DataFrame(results)
df_results.to_csv('process_isolation_test_results.csv', index=False)
print(f"\n📊 結果已保存: process_isolation_test_results.csv")
