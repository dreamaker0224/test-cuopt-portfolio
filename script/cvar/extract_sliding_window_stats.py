#!/usr/bin/env python3
"""
提取 CVaR Sliding Window 結果的詳細統計信息
用於更新比較報告
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
from datetime import datetime

# 配置
RESULTS_DIR = Path("results/cvar/sliding_window")
WINDOWS = ['60d', '120d', '240d', '600d', '1200d']
INITIAL_CAPITAL = 1_000_000

def analyze_results(excel_path, solver_type):
    """分析單個結果文件，提取所有統計信息"""
    try:
        # 讀取 Summary 表
        summary_df = pd.read_excel(excel_path, sheet_name='Summary')

        total_periods = len(summary_df)

        # Status 統計
        status_counts = summary_df['status'].value_counts().to_dict()
        optimal_count = status_counts.get('Optimal', 0)
        feasible_count = status_counts.get('FeasibleFound', 0)
        success_count = optimal_count + feasible_count

        # 計算比率
        optimal_rate = optimal_count / total_periods * 100 if total_periods > 0 else 0
        feasible_rate = feasible_count / total_periods * 100 if total_periods > 0 else 0
        success_rate = success_count / total_periods * 100 if total_periods > 0 else 0

        # Objective values (可能是 'objective' 或 'objective_value')
        objectives = None
        if 'objective' in summary_df.columns:
            objectives = summary_df['objective'].dropna()
        elif 'objective_value' in summary_df.columns:
            objectives = summary_df['objective_value'].dropna()

        # CVaR values
        cvar_values = None
        if 'cvar' in summary_df.columns:
            cvar_values = summary_df['cvar'].dropna()

        # 求解時間
        solve_times = summary_df['solve_time'].dropna()

        # MIP Gap (僅 Gurobi)
        mip_gap_stats = None
        if 'mip_gap' in summary_df.columns:
            mip_gaps = summary_df['mip_gap'].dropna()
            if len(mip_gaps) > 0:
                mip_gap_stats = {
                    'mean': mip_gaps.mean(),
                    'std': mip_gaps.std(),
                    'min': mip_gaps.min(),
                    'max': mip_gaps.max(),
                    'median': mip_gaps.median()
                }

        # Portfolio returns (如果有 expected_return)
        returns = None
        if 'expected_return' in summary_df.columns:
            returns = summary_df['expected_return'].dropna()
        elif 'portfolio_return' in summary_df.columns:
            returns = summary_df['portfolio_return'].dropna()

        # Market value 計算（CVaR 沒有逐期的市場價值數據，只能用預期回報估算）
        market_value_final = None
        cumulative_return_total = None
        if returns is not None and len(returns) > 0:
            # 簡化假設：累積所有預期回報
            cumulative_return = (1 + returns).prod() - 1
            market_value_final = INITIAL_CAPITAL * (1 + cumulative_return)
            cumulative_return_total = cumulative_return * 100

        results = {
            'file': str(excel_path.name),
            'solver': solver_type,
            'total_periods': total_periods,
            'status': {
                'optimal_count': optimal_count,
                'optimal_rate': optimal_rate,
                'feasible_count': feasible_count,
                'feasible_rate': feasible_rate,
                'success_count': success_count,
                'success_rate': success_rate,
                'all_status': status_counts
            },
            'objective': {
                'mean': float(objectives.mean()) if objectives is not None and len(objectives) > 0 else None,
                'std': float(objectives.std()) if objectives is not None and len(objectives) > 0 else None,
                'min': float(objectives.min()) if objectives is not None and len(objectives) > 0 else None,
                'max': float(objectives.max()) if objectives is not None and len(objectives) > 0 else None,
            },
            'cvar': {
                'mean': float(cvar_values.mean()) if cvar_values is not None and len(cvar_values) > 0 else None,
                'std': float(cvar_values.std()) if cvar_values is not None and len(cvar_values) > 0 else None,
                'min': float(cvar_values.min()) if cvar_values is not None and len(cvar_values) > 0 else None,
                'max': float(cvar_values.max()) if cvar_values is not None and len(cvar_values) > 0 else None,
            } if cvar_values is not None else None,
            'solve_time': {
                'mean': float(solve_times.mean()) if len(solve_times) > 0 else None,
                'std': float(solve_times.std()) if len(solve_times) > 0 else None,
                'min': float(solve_times.min()) if len(solve_times) > 0 else None,
                'max': float(solve_times.max()) if len(solve_times) > 0 else None,
                'total': float(solve_times.sum()) if len(solve_times) > 0 else None,
            },
            'mip_gap': mip_gap_stats,
            'market_value': {
                'initial': INITIAL_CAPITAL,
                'final': float(market_value_final) if market_value_final else None,
                'cumulative_return_pct': float(cumulative_return_total) if cumulative_return_total else None
            }
        }

        # Portfolio returns 統計
        if returns is not None and len(returns) > 0:
            results['returns'] = {
                'mean': float(returns.mean()),
                'std': float(returns.std()),
                'min': float(returns.min()),
                'max': float(returns.max()),
                'sharpe': float(returns.mean() / returns.std()) if returns.std() > 0 else None
            }

        return results

    except Exception as e:
        print(f"❌ Error analyzing {excel_path}: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """主函數"""
    print("=" * 80)
    print("CVaR Sliding Window 結果統計提取")
    print("=" * 80)
    print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    all_stats = {
        'cuopt': {},
        'gurobi': {},
        'warmstart': {}
    }

    # 遍歷所有窗口
    for window in WINDOWS:
        print(f"\n{'=' * 80}")
        print(f"窗口: {window}")
        print(f"{'=' * 80}")

        # cuOpt
        cuopt_file = RESULTS_DIR / f'cvar_cuopt_{window}.xlsx'
        if cuopt_file.exists():
            print(f"\n[cuOpt - {window}]")
            stats = analyze_results(cuopt_file, 'cuopt')
            if stats:
                all_stats['cuopt'][window] = stats
                print(f"  ✅ 總期數: {stats['total_periods']}")
                print(f"  ✅ Optimal: {stats['status']['optimal_count']} ({stats['status']['optimal_rate']:.1f}%)")
                print(f"  ✅ FeasibleFound: {stats['status']['feasible_count']} ({stats['status']['feasible_rate']:.1f}%)")
                print(f"  ✅ 成功率: {stats['status']['success_rate']:.1f}%")
                if stats['cvar'] and stats['cvar']['mean']:
                    print(f"  ✅ 平均 CVaR: {stats['cvar']['mean']:.6f}")
                if stats['objective']['mean']:
                    print(f"  ✅ 平均 Objective: {stats['objective']['mean']:.6f}")
                print(f"  ✅ 平均求解時間: {stats['solve_time']['mean']:.3f}s")
                print(f"  ✅ 總求解時間: {stats['solve_time']['total']:.1f}s")
                if stats['market_value']['final']:
                    print(f"  ✅ 最終市值: ${stats['market_value']['final']:,.2f}")
                    print(f"  ✅ 累積回報: {stats['market_value']['cumulative_return_pct']:+.2f}%")
        else:
            print(f"  ⚠️  cuOpt 文件不存在: {cuopt_file}")

        # Gurobi
        gurobi_file = RESULTS_DIR / f'cvar_gurobi_{window}.xlsx'
        if gurobi_file.exists():
            print(f"\n[Gurobi - {window}]")
            stats = analyze_results(gurobi_file, 'gurobi')
            if stats:
                all_stats['gurobi'][window] = stats
                print(f"  ✅ 總期數: {stats['total_periods']}")
                print(f"  ✅ Optimal: {stats['status']['optimal_count']} ({stats['status']['optimal_rate']:.1f}%)")
                print(f"  ✅ 成功率: {stats['status']['success_rate']:.1f}%")
                print(f"  ✅ 平均 CVaR: {stats['objective']['mean']:.6f}")
                print(f"  ✅ 平均求解時間: {stats['solve_time']['mean']:.3f}s")
                print(f"  ✅ 總求解時間: {stats['solve_time']['total']:.1f}s")
                if stats['mip_gap']:
                    print(f"  ✅ 平均 MIP Gap: {stats['mip_gap']['mean']:.2e}")
                    print(f"  ✅ 最大 MIP Gap: {stats['mip_gap']['max']:.2e}")
                if stats['market_value']['final']:
                    print(f"  ✅ 最終市值: ${stats['market_value']['final']:,.2f}")
                    print(f"  ✅ 累積回報: {stats['market_value']['cumulative_return_pct']:+.2f}%")
        else:
            print(f"  ⚠️  Gurobi 文件不存在: {gurobi_file}")

        # Warm Start
        warmstart_file = RESULTS_DIR / f'cvar_cuopt_warmstart_{window}.xlsx'
        if warmstart_file.exists():
            print(f"\n[Warm Start - {window}]")
            stats = analyze_results(warmstart_file, 'warmstart')
            if stats:
                all_stats['warmstart'][window] = stats
                print(f"  ✅ 總期數: {stats['total_periods']}")
                print(f"  ✅ Optimal: {stats['status']['optimal_count']} ({stats['status']['optimal_rate']:.1f}%)")
                print(f"  ✅ FeasibleFound: {stats['status']['feasible_count']} ({stats['status']['feasible_rate']:.1f}%)")
                print(f"  ✅ 成功率: {stats['status']['success_rate']:.1f}%")
                if stats['cvar'] and stats['cvar']['mean']:
                    print(f"  ✅ 平均 CVaR: {stats['cvar']['mean']:.6f}")
                if stats['objective']['mean']:
                    print(f"  ✅ 平均 Objective: {stats['objective']['mean']:.6f}")
                print(f"  ✅ 平均求解時間: {stats['solve_time']['mean']:.3f}s")
                print(f"  ✅ 總求解時間: {stats['solve_time']['total']:.1f}s")
                if stats['market_value']['final']:
                    print(f"  ✅ 最終市值: ${stats['market_value']['final']:,.2f}")
                    print(f"  ✅ 累積回報: {stats['market_value']['cumulative_return_pct']:+.2f}%")
        else:
            print(f"  ⚠️  Warm Start 文件不存在: {warmstart_file}")

    # 保存到 JSON
    output_json = RESULTS_DIR / 'detailed_stats.json'
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(all_stats, f, indent=2, ensure_ascii=False)

    print(f"\n{'=' * 80}")
    print(f"✅ 統計數據已保存: {output_json}")
    print(f"完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'=' * 80}")

    # 生成比較摘要
    print(f"\n\n{'=' * 80}")
    print("比較摘要")
    print(f"{'=' * 80}\n")

    # 比較表格
    print("## Optimal/Feasible 比率比較")
    print(f"{'窗口':<10} {'cuOpt Optimal':<15} {'cuOpt Feasible':<15} {'Gurobi Optimal':<15} {'Gurobi Success':<15}")
    print("-" * 80)
    for window in WINDOWS:
        cuopt_opt = all_stats['cuopt'].get(window, {}).get('status', {}).get('optimal_rate', 0)
        cuopt_feas = all_stats['cuopt'].get(window, {}).get('status', {}).get('feasible_rate', 0)
        gurobi_opt = all_stats['gurobi'].get(window, {}).get('status', {}).get('optimal_rate', 0)
        gurobi_succ = all_stats['gurobi'].get(window, {}).get('status', {}).get('success_rate', 0)
        print(f"{window:<10} {cuopt_opt:>12.1f}%  {cuopt_feas:>12.1f}%  {gurobi_opt:>12.1f}%  {gurobi_succ:>12.1f}%")

    print(f"\n\n## 目標函數值 (CVaR) 比較")
    print(f"{'窗口':<10} {'cuOpt CVaR':<18} {'Gurobi CVaR':<18} {'差異':<15}")
    print("-" * 80)
    for window in WINDOWS:
        cuopt_obj = all_stats['cuopt'].get(window, {}).get('objective', {}).get('mean', 0)
        gurobi_obj = all_stats['gurobi'].get(window, {}).get('objective', {}).get('mean', 0)
        diff = cuopt_obj - gurobi_obj if (cuopt_obj and gurobi_obj) else 0
        if cuopt_obj and gurobi_obj:
            print(f"{window:<10} {cuopt_obj:>15.6f}  {gurobi_obj:>15.6f}  {diff:>+12.6f}")

    print(f"\n\n## Market Value 比較 (初始: ${INITIAL_CAPITAL:,})")
    print(f"{'窗口':<10} {'cuOpt 最終':<20} {'Gurobi 最終':<20} {'cuOpt 回報':<15} {'Gurobi 回報':<15}")
    print("-" * 80)
    for window in WINDOWS:
        cuopt_mv = all_stats['cuopt'].get(window, {}).get('market_value', {}).get('final')
        gurobi_mv = all_stats['gurobi'].get(window, {}).get('market_value', {}).get('final')
        cuopt_ret = all_stats['cuopt'].get(window, {}).get('market_value', {}).get('cumulative_return_pct')
        gurobi_ret = all_stats['gurobi'].get(window, {}).get('market_value', {}).get('cumulative_return_pct')

        if cuopt_mv and gurobi_mv:
            print(f"{window:<10} ${cuopt_mv:>17,.0f}  ${gurobi_mv:>17,.0f}  {cuopt_ret:>12.2f}%  {gurobi_ret:>12.2f}%")

    return all_stats

if __name__ == '__main__':
    main()
