#!/usr/bin/env python3
"""
生成 cuOpt Long-Only vs Gurobi 詳細對比報告
"""

import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

print("=" * 80)
print("cuOpt Long-Only vs Gurobi 詳細對比報告")
print(f"生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print("=" * 80)
print()

# Load cuOpt Long-Only results
print("載入數據...")
with open('test_60d_full_results.json', 'r') as f:
    longonly_data = json.load(f)

longonly_results = longonly_data['results']
longonly_success = [r for r in longonly_results if r.get('success', False)]
print(f"✓ cuOpt Long-Only: {len(longonly_results)} periods ({len(longonly_success)} 成功)")

# Load Gurobi results
gurobi_file = "results/gurobi/daily/omega_gurobi_60d.xlsx"
try:
    # Load Summary sheet
    gurobi_summary = pd.read_excel(gurobi_file, sheet_name='Summary')
    # Load Performance sheet for solve times
    gurobi_perf = pd.read_excel(gurobi_file, sheet_name='Performance')
    # Merge on period
    gurobi_df = pd.merge(gurobi_summary, gurobi_perf, on='period')
    gurobi_results = gurobi_df.to_dict('records')
    # Gurobi success: optimal or feasible status (lowercase)
    gurobi_success = [r for r in gurobi_results if r.get('status') in ['optimal', 'feasible']]
    print(f"✓ Gurobi: {len(gurobi_results)} periods ({len(gurobi_success)} 成功)")
except Exception as e:
    print(f"❌ 無法載入 Gurobi 結果: {e}")
    exit(1)

print()
print("=" * 80)
print("1. 成功率對比")
print("=" * 80)
print()

longonly_rate = 100 * len(longonly_success) / len(longonly_results)
gurobi_rate = 100 * len(gurobi_success) / len(gurobi_results)

print(f"{'方法':<20} {'成功/總數':<15} {'成功率':<12} {'狀態'}")
print("-" * 65)
print(f"{'cuOpt Long-Only':<20} {len(longonly_success)}/{len(longonly_results):<10} {longonly_rate:>6.1f}% {' ✓' if longonly_rate == 100 else ' ⚠️'}")
print(f"{'Gurobi':<20} {len(gurobi_success)}/{len(gurobi_results):<10} {gurobi_rate:>6.1f}% {' ✓' if gurobi_rate == 100 else ' ⚠️'}")
print(f"{'差異':<20} {'':<15} {longonly_rate - gurobi_rate:>+6.1f}%")
print()

print("=" * 80)
print("2. 求解時間對比")
print("=" * 80)
print()

longonly_times = [r['time'] for r in longonly_success if 'time' in r]
gurobi_times = [r['solve_time'] for r in gurobi_success if 'solve_time' in r and pd.notna(r['solve_time'])]

print(f"{'指標':<20} {'cuOpt Long-Only':<15} {'Gurobi':<15} {'比值'}")
print("-" * 70)
print(f"{'平均時間 (s)':<20} {np.mean(longonly_times):<15.3f} {np.mean(gurobi_times):<15.3f} {np.mean(gurobi_times)/np.mean(longonly_times):.2f}×")
print(f"{'中位數 (s)':<20} {np.median(longonly_times):<15.3f} {np.median(gurobi_times):<15.3f} {np.median(gurobi_times)/np.median(longonly_times):.2f}×")
print(f"{'最小值 (s)':<20} {np.min(longonly_times):<15.3f} {np.min(gurobi_times):<15.3f} {np.min(gurobi_times)/np.min(longonly_times):.2f}×")
print(f"{'最大值 (s)':<20} {np.max(longonly_times):<15.3f} {np.max(gurobi_times):<15.3f} {np.max(gurobi_times)/np.max(longonly_times):.2f}×")
print(f"{'標準差 (s)':<20} {np.std(longonly_times):<15.3f} {np.std(gurobi_times):<15.3f} -")
print(f"{'總時間 (分鐘)':<20} {sum(longonly_times)/60:<15.1f} {sum(gurobi_times)/60:<15.1f} {sum(gurobi_times)/sum(longonly_times):.2f}×")
print()

speedup = np.mean(gurobi_times) / np.mean(longonly_times)
if speedup > 1:
    print(f"⚡ cuOpt Long-Only 比 Gurobi 快 {speedup:.2f} 倍")
else:
    print(f"⚠️ Gurobi 比 cuOpt Long-Only 快 {1/speedup:.2f} 倍")
print()

print("=" * 80)
print("3. Market Value 精度對比")
print("=" * 80)
print()

longonly_mvs = [r['market_value'] for r in longonly_success if 'market_value' in r]
gurobi_mvs = [r.get('market_value', 1.0) for r in gurobi_success if pd.notna(r.get('market_value', 1.0))]

longonly_mv_devs = [abs(1.0 - mv) for mv in longonly_mvs]
gurobi_mv_devs = [abs(1.0 - mv) for mv in gurobi_mvs]

print(f"{'指標':<25} {'cuOpt Long-Only':<18} {'Gurobi':<18}")
print("-" * 65)
print(f"{'平均 Market Value':<25} {np.mean(longonly_mvs):<18.8f} {np.mean(gurobi_mvs):<18.8f}")
print(f"{'最大偏差 (%)':<25} {max(longonly_mv_devs)*100:<18.4f} {max(gurobi_mv_devs)*100:<18.4f}")
print(f"{'平均偏差 (%)':<25} {np.mean(longonly_mv_devs)*100:<18.4f} {np.mean(gurobi_mv_devs)*100:<18.4f}")
print(f"{'<0.1% 偏差比例 (%)':<25} {100*sum(1 for d in longonly_mv_devs if d < 0.001)/len(longonly_mv_devs):<18.1f} {100*sum(1 for d in gurobi_mv_devs if d < 0.001)/len(gurobi_mv_devs):<18.1f}")
print()

print("=" * 80)
print("4. Portfolio 特徵對比")
print("=" * 80)
print()

longonly_longs = [r['num_long'] for r in longonly_success if 'num_long' in r]
gurobi_longs = [r.get('num_long', 0) for r in gurobi_success if pd.notna(r.get('num_long', 0))]
gurobi_shorts = [r.get('num_short', 0) for r in gurobi_success if pd.notna(r.get('num_short', 0))]

print(f"{'指標':<25} {'cuOpt Long-Only':<18} {'Gurobi':<18}")
print("-" * 65)
print(f"{'平均 Long 持倉數':<25} {np.mean(longonly_longs):<18.1f} {np.mean(gurobi_longs):<18.1f}")
print(f"{'Long 範圍':<25} {f'[{min(longonly_longs)}, {max(longonly_longs)}]':<18} {f'[{min(gurobi_longs)}, {max(gurobi_longs)}]':<18}")
print(f"{'平均 Short 持倉數':<25} {'0 (Long-Only)':<18} {np.mean(gurobi_shorts):<18.1f}")
print(f"{'Short 範圍':<25} {'[0, 0]':<18} {f'[{min(gurobi_shorts)}, {max(gurobi_shorts)}]':<18}")
print(f"{'單一持倉比例 (%)':<25} {100*sum(1 for l in longonly_longs if l==1)/len(longonly_longs):<18.1f} {100*sum(1 for l in gurobi_longs if l==1)/len(gurobi_longs):<18.1f}")
print()

print("=" * 80)
print("5. 失敗案例對比")
print("=" * 80)
print()

longonly_failed = [r for r in longonly_results if not r.get('success', False)]
gurobi_failed = [r for r in gurobi_results if r.get('status') not in ['optimal', 'feasible']]

print(f"cuOpt Long-Only 失敗: {len(longonly_failed)} 個")
if longonly_failed:
    from collections import Counter
    failure_types = Counter(r.get('status', 'Unknown') for r in longonly_failed)
    for status, count in failure_types.most_common():
        print(f"  • {status}: {count}")
    failed_periods = [r['period'] for r in longonly_failed]
    print(f"  失敗 Periods: {', '.join(map(str, failed_periods[:10]))}")
    if len(failed_periods) > 10:
        print(f"                {'...' + ', '.join(map(str, failed_periods[-5:]))}")

print()
print(f"Gurobi 失敗: {len(gurobi_failed)} 個")
if gurobi_failed:
    failure_types = Counter(r.get('status', 'Unknown') for r in gurobi_failed)
    for status, count in failure_types.most_common():
        print(f"  • {status}: {count}")

print()

# Create comparison visualization
fig, axes = plt.subplots(2, 2, figsize=(15, 11))
fig.suptitle('cuOpt Long-Only vs Gurobi 性能對比 (60d 窗口)\n' +
             f'生成時間: {datetime.now().strftime("%Y-%m-%d %H:%M")}',
             fontsize=16, fontweight='bold')

# Plot 1: Solve time comparison
ax1 = axes[0, 0]
bp = ax1.boxplot([longonly_times, gurobi_times], positions=[1, 2], widths=0.6,
                  labels=['cuOpt Long-Only', 'Gurobi'],
                  patch_artist=True)
bp['boxes'][0].set_facecolor('lightblue')
bp['boxes'][1].set_facecolor('lightcoral')
ax1.set_ylabel('Solve Time (s)', fontsize=12)
ax1.set_title('求解時間分布對比', fontsize=13, fontweight='bold')
ax1.grid(True, alpha=0.3, axis='y')

# Add mean lines
means = [np.mean(longonly_times), np.mean(gurobi_times)]
ax1.plot([1, 2], means, 'D-', color='red', markersize=8, linewidth=2, label='Mean')
for i, (pos, mean) in enumerate(zip([1, 2], means)):
    ax1.text(pos, mean, f'{mean:.2f}s', ha='center', va='bottom', fontsize=9, fontweight='bold')
ax1.legend()

# Plot 2: Market Value deviation comparison
ax2 = axes[0, 1]
ax2.hist([d*100 for d in longonly_mv_devs], bins=30, alpha=0.6, label='cuOpt Long-Only',
         color='blue', edgecolor='black')
ax2.hist([d*100 for d in gurobi_mv_devs], bins=30, alpha=0.6, label='Gurobi',
         color='red', edgecolor='black')
ax2.axvline(x=np.mean(longonly_mv_devs)*100, color='blue', linestyle='--', linewidth=2)
ax2.axvline(x=np.mean(gurobi_mv_devs)*100, color='red', linestyle='--', linewidth=2)
ax2.set_xlabel('Market Value Deviation (%)', fontsize=12)
ax2.set_ylabel('Frequency', fontsize=12)
ax2.set_title('Market Value 偏差分布', fontsize=13, fontweight='bold')
ax2.legend()
ax2.grid(True, alpha=0.3, axis='y')

# Plot 3: Portfolio diversity comparison
ax3 = axes[1, 0]
max_long = max(max(longonly_longs), max(gurobi_longs))
bins = range(0, min(max_long + 2, 20))
ax3.hist(longonly_longs, bins=bins, alpha=0.6, label='cuOpt Long-Only',
         color='blue', edgecolor='black', align='left')
ax3.hist(gurobi_longs, bins=bins, alpha=0.6, label='Gurobi',
         color='red', edgecolor='black', align='left')
ax3.axvline(x=np.mean(longonly_longs), color='blue', linestyle='--', linewidth=2)
ax3.axvline(x=np.mean(gurobi_longs), color='red', linestyle='--', linewidth=2)
ax3.set_xlabel('Number of Long Positions', fontsize=12)
ax3.set_ylabel('Frequency', fontsize=12)
ax3.set_title('Long 持倉數分布', fontsize=13, fontweight='bold')
ax3.legend(fontsize=10)
ax3.grid(True, alpha=0.3, axis='y')

# Plot 4: Summary metrics
ax4 = axes[1, 1]
ax4.axis('off')
summary_text = f"""
關鍵性能指標對比

成功率:
  cuOpt Long-Only: {longonly_rate:.1f}%
  Gurobi:          {gurobi_rate:.1f}%
  差異:            {longonly_rate - gurobi_rate:+.1f}%

求解時間:
  cuOpt Long-Only: {np.mean(longonly_times):.2f}s avg
  Gurobi:          {np.mean(gurobi_times):.2f}s avg
  速度比:          {speedup:.2f}× {'(cuOpt 更快)' if speedup > 1 else '(Gurobi 更快)'}

總執行時間:
  cuOpt Long-Only: {sum(longonly_times)/60:.1f} min
  Gurobi:          {sum(gurobi_times)/60:.1f} min
  節省時間:        {abs(sum(gurobi_times) - sum(longonly_times))/60:.1f} min

Market Value 精度:
  cuOpt Long-Only: ±{max(longonly_mv_devs)*100:.3f}% max
  Gurobi:          ±{max(gurobi_mv_devs)*100:.3f}% max
  精度評估:        {'相當' if abs(max(longonly_mv_devs) - max(gurobi_mv_devs)) < 0.001 else '不同'}

Portfolio 特徵:
  cuOpt Long-Only: {np.mean(longonly_longs):.1f} avg long, 0 short
  Gurobi:          {np.mean(gurobi_longs):.1f} avg long, {np.mean(gurobi_shorts):.1f} avg short
  模型:            Long-Only vs Long-Short

失敗案例:
  cuOpt Long-Only: {len(longonly_failed)} 個失敗
  Gurobi:          {len(gurobi_failed)} 個失敗
"""

ax4.text(0.05, 0.95, summary_text, fontsize=9.5, va='top',
         transform=ax4.transAxes, family='monospace',
         bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.7))

plt.tight_layout()
plt.savefig('cuopt_longonly_vs_gurobi_comparison.png', dpi=150, bbox_inches='tight')
print("=" * 80)
print("圖表已保存")
print("=" * 80)
print()
print(f"✓ cuopt_longonly_vs_gurobi_comparison.png")
print()

print("=" * 80)
print("6. 關鍵差異分析")
print("=" * 80)
print()

print("【模型差異】")
print("  cuOpt Long-Only:")
print("    • 只允許做多 (w_plus >= 0)")
print("    • 無 short selling 相關變數")
print("    • 簡化的交易成本結構")
print()
print("  Gurobi:")
print("    • Long-Short 策略")
print(f"    • 平均 {np.mean(gurobi_longs):.1f} long + {np.mean(gurobi_shorts):.1f} short")
print("    • 更複雜的變數和約束")
print()

print("【性能評估】")
if speedup > 1:
    print(f"  ✅ cuOpt 速度優勢: {speedup:.2f}× 快於 Gurobi")
    print(f"  ✅ 節省時間: {abs(sum(gurobi_times) - sum(longonly_times))/60:.1f} 分鐘")
else:
    print(f"  ⚠️ Gurobi 速度優勢: {1/speedup:.2f}× 快於 cuOpt")

if longonly_rate == gurobi_rate:
    print(f"  ✅ 成功率相同: {longonly_rate:.1f}%")
elif longonly_rate < gurobi_rate:
    print(f"  ⚠️ cuOpt 成功率較低: {longonly_rate:.1f}% vs {gurobi_rate:.1f}%")
    print(f"  ⚠️ 失敗差距: {len(longonly_failed) - len(gurobi_failed)} 個 periods")
else:
    print(f"  ✅ cuOpt 成功率較高: {longonly_rate:.1f}% vs {gurobi_rate:.1f}%")
print()

print("【精度評估】")
if abs(max(longonly_mv_devs) - max(gurobi_mv_devs)) < 0.001:
    print(f"  ✅ Market Value 精度相當")
    print(f"     cuOpt: ±{max(longonly_mv_devs)*100:.3f}%")
    print(f"     Gurobi: ±{max(gurobi_mv_devs)*100:.3f}%")
else:
    print(f"  ⚠️ Market Value 精度不同")
    print(f"     cuOpt: ±{max(longonly_mv_devs)*100:.3f}%")
    print(f"     Gurobi: ±{max(gurobi_mv_devs)*100:.3f}%")
print()

print("=" * 80)
print("7. 結論與建議")
print("=" * 80)
print()

if speedup > 1 and longonly_rate >= 95:
    print("✅ cuOpt Long-Only 整體表現優異")
    print(f"   • 速度快 {speedup:.2f} 倍")
    print(f"   • 成功率 {longonly_rate:.1f}%")
    print("   • Market Value 精度良好")
    print()
    if len(longonly_failed) > 0:
        print("建議:")
        print("  • 實作 fallback 機制處理失敗案例")
        print("  • 可用於生產環境（配合錯誤處理）")
    else:
        print("建議:")
        print("  • 可直接用於生產環境")
elif speedup > 1:
    print("⚠️ cuOpt Long-Only 速度快但成功率需改善")
    print(f"   • 速度快 {speedup:.2f} 倍")
    print(f"   • 但成功率只有 {longonly_rate:.1f}%")
    print()
    print("建議:")
    print("  • 優先處理失敗案例")
    print("  • 考慮數據質量檢查")
    print("  • 實作 fallback 到 Gurobi")
else:
    print("⚠️ Gurobi 速度更快")
    print(f"   • Gurobi 快 {1/speedup:.2f} 倍")
    print(f"   • Gurobi 成功率: {gurobi_rate:.1f}%")
    print()
    print("建議:")
    print("  • 優先使用 Gurobi")
    print("  • cuOpt 適用於更大規模問題")

print()
print("【模型選擇指南】")
print("  Long-Only 策略 → 使用 cuOpt Long-Only")
print("  Long-Short 策略 → 使用 Gurobi")
print("  速度敏感場景 → 選擇更快的求解器")
print("  穩定性優先場景 → 選擇成功率更高的求解器")
print()
print(f"報告生成完成: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print("=" * 80)
