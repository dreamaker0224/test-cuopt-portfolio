#!/usr/bin/env python3
"""
生成 cuOpt Long-Only vs Gurobi vs 之前 Omega 版本的詳細對比報告
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime
import os

print("=" * 80)
print("cuOpt Long-Only vs Gurobi vs Omega 對比報告")
print(f"生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
print()

# Load cuOpt Long-Only results (60d window)
print("載入數據...")
longonly_file = "test_60d_full_results.json"
if not os.path.exists(longonly_file):
    print(f"❌ 找不到 cuOpt Long-Only 測試結果: {longonly_file}")
    print("   請先運行 test_60d_full.py")
    exit(1)

with open(longonly_file, 'r') as f:
    longonly_data = json.load(f)

longonly_results = longonly_data['results']
print(f"✓ cuOpt Long-Only: {len(longonly_results)} periods")
print(f"  注意: TimeLimit 和 FeasibleFound 有 feasible solution，算成功")

# Load Gurobi results (if available)
gurobi_results = None
gurobi_file = "results/gurobi/daily/omega_gurobi_60d.xlsx"
if os.path.exists(gurobi_file):
    try:
        gurobi_df = pd.read_excel(gurobi_file, sheet_name='Summary')
        gurobi_results = gurobi_df.to_dict('records')
        print(f"✓ Gurobi: {len(gurobi_results)} periods")
    except Exception as e:
        print(f"⚠️ 無法載入 Gurobi 結果: {e}")
else:
    print(f"⚠️ 找不到 Gurobi 結果: {gurobi_file}")

# Load previous Omega (soft constraint) results
omega_results = None
omega_file = "results/cuopt/daily_soft_constraint/omega_cuopt_60d.xlsx"
if os.path.exists(omega_file):
    try:
        omega_df = pd.read_excel(omega_file, sheet_name='Summary')
        omega_results = omega_df.to_dict('records')
        print(f"✓ Omega (Soft): {len(omega_results)} periods")
    except Exception as e:
        print(f"⚠️ 無法載入 Omega 結果: {e}")
else:
    print(f"⚠️ 找不到 Omega 結果: {omega_file}")

print()
print("=" * 80)
print("1. 成功率對比")
print("=" * 80)
print()

# Success rate comparison
longonly_success = [r for r in longonly_results if r.get('success', False)]
longonly_rate = len(longonly_success) / len(longonly_results) * 100

print(f"{'方法':<20} {'總 Periods':<12} {'成功':<10} {'成功率':<12} {'狀態'}")
print("-" * 80)
print(f"{'cuOpt Long-Only':<20} {len(longonly_results):<12} {len(longonly_success):<10} "
      f"{longonly_rate:<12.2f}% {'✓' if longonly_rate == 100 else '⚠️'}")

if gurobi_results:
    gurobi_success = [r for r in gurobi_results if r.get('Status') in ['Optimal', 'Feasible']]
    gurobi_rate = len(gurobi_success) / len(gurobi_results) * 100
    print(f"{'Gurobi':<20} {len(gurobi_results):<12} {len(gurobi_success):<10} "
          f"{gurobi_rate:<12.2f}% {'✓' if gurobi_rate == 100 else '⚠️'}")

if omega_results:
    omega_success = [r for r in omega_results if r.get('Status') in ['Optimal', 'FeasibleFound', 'TimeLimit']]
    omega_rate = len(omega_success) / len(omega_results) * 100
    print(f"{'Omega (Soft)':<20} {len(omega_results):<12} {len(omega_success):<10} "
          f"{omega_rate:<12.2f}% {'✓' if omega_rate == 100 else '⚠️'}")

print()
print("=" * 80)
print("2. 求解時間對比")
print("=" * 80)
print()

longonly_times = [r['time'] for r in longonly_success if 'time' in r]

print(f"{'方法':<20} {'平均':<10} {'中位數':<10} {'最小':<10} {'最大':<10} {'總時間'}")
print("-" * 80)

if longonly_times:
    print(f"{'cuOpt Long-Only':<20} {np.mean(longonly_times):<10.3f} "
          f"{np.median(longonly_times):<10.3f} {np.min(longonly_times):<10.3f} "
          f"{np.max(longonly_times):<10.3f} {sum(longonly_times)/60:<10.1f}m")

if gurobi_results:
    gurobi_times = [r['SolveTime'] for r in gurobi_success if 'SolveTime' in r]
    if gurobi_times:
        print(f"{'Gurobi':<20} {np.mean(gurobi_times):<10.3f} "
              f"{np.median(gurobi_times):<10.3f} {np.min(gurobi_times):<10.3f} "
              f"{np.max(gurobi_times):<10.3f} {sum(gurobi_times)/60:<10.1f}m")

if omega_results:
    omega_times = [r['SolveTime'] for r in omega_success if 'SolveTime' in r and r['SolveTime'] is not None]
    if omega_times:
        print(f"{'Omega (Soft)':<20} {np.mean(omega_times):<10.3f} "
              f"{np.median(omega_times):<10.3f} {np.min(omega_times):<10.3f} "
              f"{np.max(omega_times):<10.3f} {sum(omega_times)/60:<10.1f}m")

print()
print("=" * 80)
print("3. Market Value 精度對比")
print("=" * 80)
print()

longonly_mvs = [r['market_value'] for r in longonly_success if 'market_value' in r]
longonly_mv_devs = [abs(1.0 - mv) for mv in longonly_mvs]

print(f"{'方法':<20} {'平均 MV':<12} {'最大偏差':<12} {'MV 範圍'}")
print("-" * 80)

if longonly_mvs:
    print(f"{'cuOpt Long-Only':<20} {np.mean(longonly_mvs):<12.6f} "
          f"{max(longonly_mv_devs):<12.6f} [{min(longonly_mvs):.6f}, {max(longonly_mvs):.6f}]")

if gurobi_results:
    gurobi_mvs = [r.get('MarketValue', 1.0) for r in gurobi_success]
    gurobi_mv_devs = [abs(1.0 - mv) for mv in gurobi_mvs]
    if gurobi_mvs:
        print(f"{'Gurobi':<20} {np.mean(gurobi_mvs):<12.6f} "
              f"{max(gurobi_mv_devs):<12.6f} [{min(gurobi_mvs):.6f}, {max(gurobi_mvs):.6f}]")

if omega_results:
    omega_mvs = [r.get('MarketValue', 1.0) for r in omega_success]
    omega_mv_devs = [abs(1.0 - mv) for mv in omega_mvs]
    if omega_mvs:
        print(f"{'Omega (Soft)':<20} {np.mean(omega_mvs):<12.6f} "
              f"{max(omega_mv_devs):<12.6f} [{min(omega_mvs):.6f}, {max(omega_mvs):.6f}]")

print()
print("=" * 80)
print("4. Portfolio 特徵對比")
print("=" * 80)
print()

longonly_longs = [r['num_long'] for r in longonly_success if 'num_long' in r]

print(f"{'方法':<20} {'平均 Long':<12} {'Long 範圍':<20} {'平均 Short':<12}")
print("-" * 80)

if longonly_longs:
    print(f"{'cuOpt Long-Only':<20} {np.mean(longonly_longs):<12.1f} "
          f"[{min(longonly_longs)}, {max(longonly_longs)}]"
          f"{'':<8} {'0 (Long-Only)':<12}")

if gurobi_results:
    gurobi_longs = [r.get('NumLong', 0) for r in gurobi_success]
    gurobi_shorts = [r.get('NumShort', 0) for r in gurobi_success]
    if gurobi_longs:
        print(f"{'Gurobi':<20} {np.mean(gurobi_longs):<12.1f} "
              f"[{min(gurobi_longs)}, {max(gurobi_longs)}]"
              f"{'':<8} {np.mean(gurobi_shorts):<12.1f}")

if omega_results:
    omega_longs = [r.get('NumLong', 0) for r in omega_success]
    omega_shorts = [r.get('NumShort', 0) for r in omega_success]
    if omega_longs:
        print(f"{'Omega (Soft)':<20} {np.mean(omega_longs):<12.1f} "
              f"[{min(omega_longs)}, {max(omega_longs)}]"
              f"{'':<8} {np.mean(omega_shorts):<12.1f}")

print()
print("=" * 80)
print("5. 失敗案例分析")
print("=" * 80)
print()

# Long-Only failures
longonly_failures = [r for r in longonly_results if not r.get('success', False)]
if longonly_failures:
    print(f"cuOpt Long-Only 失敗 ({len(longonly_failures)} 個):")
    print("  注意: Optimal, TimeLimit, FeasibleFound 都算成功")
    failure_types = {}
    for r in longonly_failures:
        status = r.get('status', 'Unknown')
        failure_types[status] = failure_types.get(status, 0) + 1
    for status, count in sorted(failure_types.items(), key=lambda x: -x[1]):
        print(f"  {status}: {count} 個")
else:
    print("cuOpt Long-Only: ✓ 無失敗案例")

print()

# Gurobi failures
if gurobi_results:
    gurobi_failures = [r for r in gurobi_results
                      if r.get('Status') not in ['Optimal', 'Feasible']]
    if gurobi_failures:
        print(f"Gurobi 失敗 ({len(gurobi_failures)} 個):")
        failure_types = {}
        for r in gurobi_failures:
            status = r.get('Status', 'Unknown')
            failure_types[status] = failure_types.get(status, 0) + 1
        for status, count in sorted(failure_types.items(), key=lambda x: -x[1]):
            print(f"  {status}: {count} 個")
    else:
        print("Gurobi: ✓ 無失敗案例")
    print()

# Omega failures
if omega_results:
    omega_failures = [r for r in omega_results
                     if r.get('Status') not in ['Optimal', 'FeasibleFound', 'TimeLimit']]
    if omega_failures:
        print(f"Omega (Soft) 失敗 ({len(omega_failures)} 個):")
        failure_types = {}
        for r in omega_failures:
            status = r.get('Status', 'Unknown')
            failure_types[status] = failure_types.get(status, 0) + 1
        for status, count in sorted(failure_types.items(), key=lambda x: -x[1]):
            print(f"  {status}: {count} 個")
    else:
        print("Omega (Soft): ✓ 無失敗案例")

print()
print("=" * 80)
print("6. 關鍵差異總結")
print("=" * 80)
print()

print("【Long-Only vs Long-Short】")
print("  Long-Only 版本:")
print("    - 移除 w_minus (short positions)")
print("    - 移除 short_pos, w_shortsell, w_repurchase 變數")
print("    - 簡化交易成本：只有 TS1 (buying) 和 TS2 (selling)")
print("    - Capital 約束: sum(w_plus) + transaction_costs == 1")
print()

print("【不等式約束 vs 等式約束】")
print("  不等式版本 (當前):")
print("    - w_plus[i] >= prev_w_plus[i] + w_buying[i] - w_selling[i]")
print("    - w_plus[i] <= prev_w_plus[i] + w_buying[i] - w_selling[i]")
print("    - 允許求解器在兩個約束間找到平衡")
print("    - Market Value 可能有微小偏差 (±0.5%)")
print()

print("【cuOpt vs Gurobi】")
if gurobi_results and longonly_times and gurobi_times:
    speedup = np.mean(gurobi_times) / np.mean(longonly_times)
    if speedup > 1:
        print(f"  cuOpt 求解速度: {speedup:.2f}× 快於 Gurobi")
    else:
        print(f"  Gurobi 求解速度: {1/speedup:.2f}× 快於 cuOpt")

    if longonly_rate >= gurobi_rate:
        print(f"  成功率: cuOpt {longonly_rate:.1f}% >= Gurobi {gurobi_rate:.1f}%")
    else:
        print(f"  成功率: Gurobi {gurobi_rate:.1f}% > cuOpt {longonly_rate:.1f}%")
print()

print("=" * 80)
print("7. 建議與結論")
print("=" * 80)
print()

if longonly_rate == 100:
    print("✅ cuOpt Long-Only 不等式約束版本表現優異")
    print("   - 100% 成功率")
    print(f"   - 平均求解時間: {np.mean(longonly_times):.2f}s")
    print(f"   - Market Value 精度: ±{max(longonly_mv_devs)*100:.3f}%")
    print()
    print("建議: 可用於生產環境")
elif longonly_rate >= 95:
    print("✓ cuOpt Long-Only 成功率良好但非完美")
    print(f"   - 成功率: {longonly_rate:.1f}%")
    print(f"   - 失敗案例: {len(longonly_failures)} 個")
    print()
    print("建議: 需要 fallback 機制處理失敗案例")
else:
    print("⚠️ cuOpt Long-Only 成功率需要改進")
    print(f"   - 成功率: {longonly_rate:.1f}%")
    print(f"   - 失敗案例: {len(longonly_failures)} 個")
    print()
    print("建議: 調查失敗原因並優化參數")

print()
print(f"報告生成完成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
