#!/usr/bin/env python3
"""
生成 cuOpt Long-Only 詳細分析報告（含可視化）
"""

import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

# Load results
with open('test_60d_full_results.json', 'r') as f:
    data = json.load(f)

results = data['results']
successful = [r for r in results if r.get('success', False)]
failed = [r for r in results if not r.get('success', False)]

# Extract data
periods = [r['period'] for r in results]
success_flags = [r.get('success', False) for r in results]
statuses = [r.get('status', 'Unknown') for r in results]

# For successful periods
succ_periods = [r['period'] for r in successful]
succ_times = [r['time'] for r in successful if 'time' in r]
succ_mvs = [r['market_value'] for r in successful if 'market_value' in r]
succ_longs = [r['num_long'] for r in successful if 'num_long' in r]

# Create comprehensive visualization
fig = plt.figure(figsize=(18, 12))
gs = GridSpec(3, 3, figure=fig, hspace=0.3, wspace=0.3)

# Title
fig.suptitle('cuOpt Long-Only 60d 窗口完整測試分析報告\n'
             f'成功率: {len(successful)}/{len(results)} ({100*len(successful)/len(results):.1f}%)',
             fontsize=16, fontweight='bold')

# 1. Success/Failure timeline
ax1 = fig.add_subplot(gs[0, :])
colors = ['green' if s else 'red' for s in success_flags]
ax1.scatter(periods, [1]*len(periods), c=colors, alpha=0.6, s=50, edgecolors='black', linewidth=0.5)
failed_periods = [r['period'] for r in failed]
for fp in failed_periods:
    ax1.axvline(x=fp, color='red', alpha=0.3, linestyle='--', linewidth=0.8)
ax1.set_xlabel('Period', fontsize=12)
ax1.set_ylabel('Status', fontsize=12)
ax1.set_title('Success/Failure Timeline (Green=Success, Red=Failure)', fontsize=13, fontweight='bold')
ax1.set_yticks([1])
ax1.set_yticklabels([''])
ax1.grid(True, alpha=0.3, axis='x')
ax1.set_xlim([0, max(periods)+10])

# Add failure annotations
for fp in failed_periods[:5]:  # Annotate first 5 failures
    ax1.text(fp, 1.05, f'P{fp}', fontsize=8, ha='center', color='red')

# 2. Solve time distribution
ax2 = fig.add_subplot(gs[1, 0])
ax2.hist(succ_times, bins=30, color='skyblue', edgecolor='black', alpha=0.7)
ax2.axvline(x=np.mean(succ_times), color='red', linestyle='--',
            label=f'Mean: {np.mean(succ_times):.2f}s', linewidth=2)
ax2.axvline(x=np.median(succ_times), color='orange', linestyle='--',
            label=f'Median: {np.median(succ_times):.2f}s', linewidth=2)
ax2.set_xlabel('Solve Time (s)', fontsize=11)
ax2.set_ylabel('Frequency', fontsize=11)
ax2.set_title('Solve Time Distribution', fontsize=12, fontweight='bold')
ax2.legend()
ax2.grid(True, alpha=0.3, axis='y')

# 3. Market Value over time
ax3 = fig.add_subplot(gs[1, 1])
succ_periods_mv = [r['period'] for r in successful if 'market_value' in r]
ax3.plot(succ_periods_mv, succ_mvs, 'o-', markersize=3, linewidth=0.5, alpha=0.7, color='blue')
ax3.axhline(y=1.0, color='red', linestyle='--', linewidth=1.5, alpha=0.7, label='Target (1.0)')
ax3.fill_between([0, max(periods)], 0.995, 1.005, alpha=0.2, color='green', label='±0.5% Range')
ax3.set_xlabel('Period', fontsize=11)
ax3.set_ylabel('Market Value', fontsize=11)
ax3.set_title('Market Value Stability', fontsize=12, fontweight='bold')
ax3.legend()
ax3.grid(True, alpha=0.3)
ax3.set_ylim([0.990, 1.005])

# 4. Market Value deviation
ax4 = fig.add_subplot(gs[1, 2])
mv_deviations = [(mv - 1.0) * 100 for mv in succ_mvs]
colors_dev = ['green' if abs(d) < 0.1 else 'orange' if abs(d) < 0.5 else 'red' for d in mv_deviations]
ax4.bar(range(len(mv_deviations)), mv_deviations, color=colors_dev, alpha=0.7, edgecolor='black', linewidth=0.3)
ax4.axhline(y=0, color='black', linestyle='-', linewidth=1)
ax4.axhline(y=0.5, color='orange', linestyle='--', linewidth=1, alpha=0.5)
ax4.axhline(y=-0.5, color='orange', linestyle='--', linewidth=1, alpha=0.5)
ax4.set_xlabel('Period Index', fontsize=11)
ax4.set_ylabel('MV Deviation (%)', fontsize=11)
ax4.set_title('Market Value Deviation from 1.0', fontsize=12, fontweight='bold')
ax4.grid(True, alpha=0.3, axis='y')

# 5. Portfolio diversity
ax5 = fig.add_subplot(gs[2, 0])
ax5.hist(succ_longs, bins=range(0, max(succ_longs)+2), color='purple',
         edgecolor='black', alpha=0.7, align='left')
ax5.axvline(x=np.mean(succ_longs), color='red', linestyle='--',
            label=f'Mean: {np.mean(succ_longs):.1f}', linewidth=2)
ax5.set_xlabel('Number of Long Positions', fontsize=11)
ax5.set_ylabel('Frequency', fontsize=11)
ax5.set_title('Portfolio Diversity', fontsize=12, fontweight='bold')
ax5.legend()
ax5.grid(True, alpha=0.3, axis='y')

# 6. Status breakdown pie chart
ax6 = fig.add_subplot(gs[2, 1])
from collections import Counter
status_counts = Counter(statuses)
labels = []
sizes = []
colors_pie = []
for status, count in status_counts.most_common():
    labels.append(f'{status}\n({count})')
    sizes.append(count)
    if status == 'Optimal':
        colors_pie.append('green')
    elif status in ['FeasibleFound', 'TimeLimit']:
        colors_pie.append('lightgreen')
    else:
        colors_pie.append('red')

ax6.pie(sizes, labels=labels, colors=colors_pie, autopct='%1.1f%%',
        startangle=90, textprops={'fontsize': 9})
ax6.set_title('Status Distribution', fontsize=12, fontweight='bold')

# 7. Failure analysis
ax7 = fig.add_subplot(gs[2, 2])
ax7.axis('off')
ax7.text(0.5, 0.95, 'Failure Analysis', fontsize=13, fontweight='bold',
         ha='center', va='top', transform=ax7.transAxes)

failure_text = f"""Total Failures: {len(failed)} ({100*len(failed)/len(results):.1f}%)

By Type:
"""

from collections import Counter
failure_types = Counter(r.get('status', 'Unknown') for r in failed)
for status, count in failure_types.most_common():
    failure_text += f"  • {status}: {count}\n"

failure_text += f"""
Failed Periods:
  {', '.join(map(str, [r['period'] for r in failed]))}

Key Findings:
  • Period 249: Extreme outlier
    (max return: 849,059%)
  • Early failures (P6-35):
    High volatility (std > 0.13)
  • Late failures (P295-372):
    Normal volatility
"""

ax7.text(0.05, 0.85, failure_text, fontsize=9, va='top',
         transform=ax7.transAxes, family='monospace',
         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.savefig('cuopt_longonly_60d_analysis.png', dpi=150, bbox_inches='tight')
print("✓ 詳細分析圖表已保存: cuopt_longonly_60d_analysis.png")

# Generate text summary
print()
print("=" * 80)
print("主要發現總結")
print("=" * 80)
print()

print("1. 成功率: 97.1% (363/374)")
print(f"   - Optimal: {status_counts['Optimal']} ({100*status_counts['Optimal']/len(results):.1f}%)")
print(f"   - FeasibleFound: {status_counts.get('FeasibleFound', 0)} ({100*status_counts.get('FeasibleFound', 0)/len(results):.1f}%)")
print()

print("2. 性能:")
print(f"   - 平均求解時間: {np.mean(succ_times):.3f}s")
print(f"   - 時間範圍: [{min(succ_times):.3f}s, {max(succ_times):.3f}s]")
print(f"   - 標準差: {np.std(succ_times):.3f}s")
print()

print("3. Market Value 精度:")
print(f"   - 平均偏差: {np.mean([abs(1.0-mv) for mv in succ_mvs])*100:.4f}%")
print(f"   - 最大偏差: {max([abs(1.0-mv) for mv in succ_mvs])*100:.4f}%")
print(f"   - <0.1% 偏差: {sum(1 for mv in succ_mvs if abs(1.0-mv) < 0.001)} ({100*sum(1 for mv in succ_mvs if abs(1.0-mv) < 0.001)/len(succ_mvs):.1f}%)")
print()

print("4. Portfolio 特徵:")
print(f"   - 平均持倉數: {np.mean(succ_longs):.1f}")
print(f"   - 持倉範圍: [{min(succ_longs)}, {max(succ_longs)}]")
print(f"   - 單一持倉: {sum(1 for l in succ_longs if l == 1)} ({100*sum(1 for l in succ_longs if l == 1)/len(succ_longs):.1f}%)")
print()

print("5. 失敗模式:")
print("   - 數據異常 (Period 249): 極端 outlier (849,059% 回報)")
print("   - 高波動性 (Period 6-35): 標準差 > 0.13")
print("   - 偶發崩潰 (Period 295-372): 正常數據仍崩潰")
print()

print("6. 建議:")
print("   - 數據清理: 過濾極端值 (如 >1000% 回報)")
print("   - Fallback: 對失敗 periods 使用簡化模型")
print("   - 監控: 設置數據質量檢查點")
