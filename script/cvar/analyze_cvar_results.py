#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CVaR Portfolio Model: cuOpt vs Gurobi 完整比較分析

功能：
1. 讀取 Gurobi 和 cuOpt 的 CVaR 結果（5個窗口）
2. 生成 Market Value 演變圖（初始 $1M）
3. 生成 Efficient Frontier 圖
4. 生成求解時間比較圖
5. 生成完整 Markdown 比較報告

執行方式：
    python analyze_cvar_results.py

輸出：
    results/cvar_comparison/
    ├── cvar_market_value.png
    ├── cvar_efficient_frontier.png
    ├── cvar_solve_time.png
    ├── cvar_success_rate.png
    ├── cvar_comparison_report.md
    └── cvar_comparison_data.xlsx

日期: 2026-03-18
"""

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime
from pathlib import Path

# 設置繪圖樣式
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'
plt.rcParams['grid.alpha'] = 0.3

# 配置
GUROBI_DIR = Path.home() / "lab/lingo-to-cuopt-parser/results/gurobi/daily"
CUOPT_DIR = Path.home() / "lab/lingo-to-cuopt-parser/results/cuopt/daily"
OUTPUT_DIR = Path.home() / "lab/cuopt-portfolio-test/results/cvar_comparison"

WINDOWS = ['60d', '120d', '240d', '600d', '1200d']
INITIAL_CAPITAL = 1_000_000  # $1M

# 創建輸出目錄
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def print_section(title, char='=', width=80):
    """列印分隔線"""
    print(f"\n{char * width}")
    print(title)
    print(f"{char * width}")


def load_solver_results(solver, window):
    """
    讀取求解器結果

    Args:
        solver: 'gurobi' or 'cuopt'
        window: '60d', '120d', etc.

    Returns:
        dict with 'summary', 'weights', 'performance' DataFrames
    """
    if solver == 'gurobi':
        file_path = GUROBI_DIR / f"cvar_gurobi_{window}.xlsx"
    else:
        file_path = CUOPT_DIR / f"cvar_cuopt_{window}.xlsx"

    if not file_path.exists():
        print(f"⚠️  Warning: {file_path} not found")
        return None

    try:
        # 讀取所有 sheets
        excel_file = pd.ExcelFile(file_path)

        result = {}

        # Summary sheet
        if 'Summary' in excel_file.sheet_names:
            summary = pd.read_excel(excel_file, sheet_name='Summary')
            # 統一欄位名稱
            if solver == 'gurobi':
                summary = summary.rename(columns={
                    'period': 'Period',
                    'status': 'Status',
                    'objective': 'Objective',
                    'market_value': 'MarketValue',
                    'portfolio_return': 'Return',
                    'num_long': 'NumLong',
                    'num_short': 'NumShort'
                })
                # Gurobi 沒有 SolveTime，使用其他時間欄位或設為 NaN
                if 'SolveTime' not in summary.columns:
                    summary['SolveTime'] = np.nan
            result['summary'] = summary

        # Weights sheet
        if 'Weights' in excel_file.sheet_names:
            result['weights'] = pd.read_excel(excel_file, sheet_name='Weights')

        # Performance sheet
        if 'Performance' in excel_file.sheet_names:
            result['performance'] = pd.read_excel(excel_file, sheet_name='Performance')

        return result

    except Exception as e:
        print(f"❌ Error loading {file_path}: {e}")
        return None


def calculate_cumulative_market_value(summary_df, initial_capital=INITIAL_CAPITAL):
    """
    計算累積市值

    Args:
        summary_df: Summary DataFrame with 'Period', 'ActualReturn', 'CumulativeReturn'
        initial_capital: 初始資金

    Returns:
        Series with cumulative market value
    """
    # 優先使用 CumulativeReturn（已經計算好的累積報酬率）
    if 'CumulativeReturn' in summary_df.columns:
        cumulative_value = summary_df['CumulativeReturn'] * initial_capital
    elif 'ActualReturn' in summary_df.columns:
        # 手動計算累積報酬率
        returns = summary_df['ActualReturn'].fillna(0)
        cumulative_value = initial_capital * (1 + returns).cumprod()
    elif 'Return' in summary_df.columns:
        # 使用 Return 計算累積值
        returns = summary_df['Return'].fillna(0)
        cumulative_value = initial_capital * (1 + returns).cumprod()
    else:
        # 無法計算，返回常數
        cumulative_value = pd.Series([initial_capital] * len(summary_df))

    return cumulative_value


def plot_market_value_comparison(gurobi_data, cuopt_data, output_path):
    """
    繪製 Market Value 比較圖（所有窗口，使用對數尺度）
    """
    print("\n📊 生成 Market Value 比較圖...")

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    axes = axes.flatten()

    for idx, window in enumerate(WINDOWS):
        ax = axes[idx]

        # Gurobi
        has_extreme_values = False
        if window in gurobi_data and gurobi_data[window] is not None:
            gurobi_summary = gurobi_data[window]['summary']
            gurobi_mv = calculate_cumulative_market_value(gurobi_summary)

            # 檢測極端值和過濾無窮大
            if 'ActualReturn' in gurobi_summary.columns:
                max_return = gurobi_summary['ActualReturn'].max()
                if max_return > 5.0:  # 500% 以上視為極端值
                    has_extreme_values = True

            # 過濾無窮大和 NaN
            gurobi_mv_clean = gurobi_mv.replace([np.inf, -np.inf], np.nan).ffill()

            ax.plot(gurobi_summary['Period'], gurobi_mv_clean / 1e6,
                   label='Gurobi', color='#1f77b4', linewidth=2, alpha=0.8)
            gurobi_final = gurobi_mv.iloc[-1] / 1e6 if not np.isinf(gurobi_mv.iloc[-1]) else float('inf')
        else:
            gurobi_final = 0

        # cuOpt
        if window in cuopt_data and cuopt_data[window] is not None:
            cuopt_summary = cuopt_data[window]['summary']
            cuopt_mv = calculate_cumulative_market_value(cuopt_summary)

            # 檢測極端值和過濾無窮大
            if 'ActualReturn' in cuopt_summary.columns:
                max_return = cuopt_summary['ActualReturn'].max()
                if max_return > 5.0:
                    has_extreme_values = True

            # 過濾無窮大和 NaN
            cuopt_mv_clean = cuopt_mv.replace([np.inf, -np.inf], np.nan).ffill()

            ax.plot(cuopt_summary['Period'], cuopt_mv_clean / 1e6,
                   label='cuOpt', color='#76B900', linewidth=2, alpha=0.8)
            cuopt_final = cuopt_mv.iloc[-1] / 1e6 if not np.isinf(cuopt_mv.iloc[-1]) else float('inf')
        else:
            cuopt_final = 0

        # 使用對數尺度
        ax.set_yscale('log')

        # 限制 Y 軸範圍避免極端值造成溢位
        # 收集有限的數值來決定合理的範圍
        all_values = []
        if window in gurobi_data and gurobi_data[window] is not None:
            finite_vals = gurobi_mv_clean[np.isfinite(gurobi_mv_clean)] / 1e6
            if len(finite_vals) > 0:
                all_values.extend(finite_vals.tolist())
        if window in cuopt_data and cuopt_data[window] is not None:
            finite_vals = cuopt_mv_clean[np.isfinite(cuopt_mv_clean)] / 1e6
            if len(finite_vals) > 0:
                all_values.extend(finite_vals.tolist())

        # 設定 Y 軸範圍
        if len(all_values) > 0:
            y_min = max(min(all_values) * 0.5, INITIAL_CAPITAL / 1e6 * 0.1)
            y_max = max(all_values) * 2.0
            # 避免範圍過大導致 overflow
            if y_max / y_min > 1e100:
                y_max = y_min * 1e100
            ax.set_ylim(y_min, y_max)

        ax.set_xlabel('Rebalancing Period', fontsize=10)
        ax.set_ylabel('Market Value ($M, log scale)', fontsize=10)

        # 標題：標註是否有極端值
        title = f'{window.upper()} Window'
        if has_extreme_values:
            title += ' ⚠️ 含極端報酬'

        # 使用科學記號顯示最終值
        if np.isfinite(gurobi_final) and np.isfinite(cuopt_final):
            title += f'\nFinal: ${gurobi_final:.2e}M (G) / ${cuopt_final:.2e}M (C)'
        else:
            title += f'\nFinal: 極端值 (見表格)'

        ax.set_title(title, fontsize=11, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3, which='both')

        # 標註初始值
        ax.axhline(y=INITIAL_CAPITAL/1e6, color='gray', linestyle='--',
                  linewidth=1, alpha=0.5, label='Initial: $1M')

    # 隱藏多餘的子圖
    axes[-1].axis('off')

    plt.suptitle('Market Value Evolution: Gurobi vs cuOpt\n'
                 f'Initial Capital: ${INITIAL_CAPITAL:,}',
                 fontsize=16, fontweight='bold', y=0.995)

    # Try tight_layout, but catch overflow errors from extreme values
    try:
        plt.tight_layout()
    except (OverflowError, ValueError) as e:
        print(f"  ⚠️ Layout adjustment skipped due to extreme values: {e}")
        plt.subplots_adjust(top=0.93, bottom=0.08, hspace=0.3, wspace=0.3)

    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"✅ 圖表已儲存: {output_path}")


def plot_efficient_frontier(gurobi_data, cuopt_data, output_path):
    """
    繪製 Efficient Frontier（所有窗口）
    """
    print("\n📊 生成 Efficient Frontier...")

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    axes = axes.flatten()

    for idx, window in enumerate(WINDOWS):
        ax = axes[idx]

        # Gurobi
        if window in gurobi_data and gurobi_data[window] is not None:
            gurobi_summary = gurobi_data[window]['summary']
            # 計算風險（標準差）和收益
            if 'Return' in gurobi_summary.columns and len(gurobi_summary) > 1:
                gurobi_returns = gurobi_summary['Return'].dropna()
                gurobi_risk = gurobi_returns.std()
                gurobi_mean_return = gurobi_returns.mean()
                ax.scatter(gurobi_risk * 100, gurobi_mean_return * 100,
                          s=200, color='#1f77b4', alpha=0.6,
                          label=f'Gurobi', marker='o', edgecolors='black', linewidth=1.5)
            else:
                gurobi_risk, gurobi_mean_return = 0, 0
        else:
            gurobi_risk, gurobi_mean_return = 0, 0

        # cuOpt
        if window in cuopt_data and cuopt_data[window] is not None:
            cuopt_summary = cuopt_data[window]['summary']
            if 'Return' in cuopt_summary.columns and len(cuopt_summary) > 1:
                cuopt_returns = cuopt_summary['Return'].dropna()
                cuopt_risk = cuopt_returns.std()
                cuopt_mean_return = cuopt_returns.mean()
                ax.scatter(cuopt_risk * 100, cuopt_mean_return * 100,
                          s=200, color='#76B900', alpha=0.6,
                          label=f'cuOpt', marker='s', edgecolors='black', linewidth=1.5)
            else:
                cuopt_risk, cuopt_mean_return = 0, 0
        else:
            cuopt_risk, cuopt_mean_return = 0, 0

        # 計算 Sharpe Ratio（假設無風險利率為 0）
        if gurobi_risk > 0:
            gurobi_sharpe = gurobi_mean_return / gurobi_risk
            ax.text(gurobi_risk * 100, gurobi_mean_return * 100,
                   f'  SR={gurobi_sharpe:.2f}', fontsize=8, color='#1f77b4')

        if cuopt_risk > 0:
            cuopt_sharpe = cuopt_mean_return / cuopt_risk
            ax.text(cuopt_risk * 100, cuopt_mean_return * 100,
                   f'  SR={cuopt_sharpe:.2f}', fontsize=8, color='#76B900')

        ax.set_xlabel('Risk (Std Dev %)', fontsize=10)
        ax.set_ylabel('Expected Return (%)', fontsize=10)
        ax.set_title(f'{window.upper()} Window', fontsize=11, fontweight='bold')
        ax.legend(loc='best', fontsize=9)
        ax.grid(True, alpha=0.3)

    # 隱藏多餘的子圖
    axes[-1].axis('off')

    plt.suptitle('Efficient Frontier: Risk vs Return\nGurobi vs cuOpt',
                 fontsize=16, fontweight='bold', y=0.995)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"✅ 圖表已儲存: {output_path}")


def plot_solve_time_comparison(gurobi_data, cuopt_data, output_path):
    """
    繪製求解時間比較圖
    """
    print("\n📊 生成求解時間比較圖...")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    windows_list = []
    gurobi_times = []
    cuopt_times = []
    speedup_ratios = []

    for window in WINDOWS:
        # Gurobi
        if window in gurobi_data and gurobi_data[window] is not None:
            gurobi_summary = gurobi_data[window]['summary']
            # Gurobi 可能沒有 SolveTime，嘗試其他欄位
            if 'SolveTime' in gurobi_summary.columns:
                gurobi_time = gurobi_summary['SolveTime'].mean()
            else:
                # 估算或跳過
                gurobi_time = np.nan
        else:
            gurobi_time = np.nan

        # cuOpt
        if window in cuopt_data and cuopt_data[window] is not None:
            cuopt_summary = cuopt_data[window]['summary']
            if 'SolveTime' in cuopt_summary.columns:
                cuopt_time = cuopt_summary['SolveTime'].mean()
            else:
                cuopt_time = np.nan
        else:
            cuopt_time = np.nan

        if not np.isnan(gurobi_time) and not np.isnan(cuopt_time):
            windows_list.append(window)
            gurobi_times.append(gurobi_time)
            cuopt_times.append(cuopt_time)
            speedup_ratios.append(cuopt_time / gurobi_time if gurobi_time > 0 else 0)

    if len(windows_list) == 0:
        print("⚠️  Warning: No solve time data available")
        return

    # 圖1：求解時間對比（對數尺度）
    x = np.arange(len(windows_list))
    width = 0.35

    ax1.bar(x - width/2, gurobi_times, width, label='Gurobi',
           color='#1f77b4', alpha=0.8, edgecolor='black')
    ax1.bar(x + width/2, cuopt_times, width, label='cuOpt',
           color='#76B900', alpha=0.8, edgecolor='black')

    ax1.set_yscale('log')
    ax1.set_xlabel('Window Size', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Average Solve Time (s, log scale)', fontsize=12, fontweight='bold')
    ax1.set_title('Solve Time Comparison', fontsize=14, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels([w.upper() for w in windows_list])
    ax1.legend(fontsize=11)
    ax1.grid(True, alpha=0.3, axis='y')

    # 標註數值
    for i, (g_time, c_time) in enumerate(zip(gurobi_times, cuopt_times)):
        ax1.text(i - width/2, g_time, f'{g_time:.2f}s',
                ha='center', va='bottom', fontsize=8, fontweight='bold')
        ax1.text(i + width/2, c_time, f'{c_time:.2f}s',
                ha='center', va='bottom', fontsize=8, fontweight='bold')

    # 圖2：加速比
    colors = ['#FF6B6B' if ratio > 1 else '#76B900' for ratio in speedup_ratios]
    bars = ax2.bar(windows_list, speedup_ratios, color=colors, alpha=0.8, edgecolor='black')

    ax2.axhline(y=1, color='gray', linestyle='--', linewidth=2, label='No difference')
    ax2.set_xlabel('Window Size', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Ratio (cuOpt / Gurobi)', fontsize=12, fontweight='bold')
    ax2.set_title('Speed Ratio\n(<1 = cuOpt faster, >1 = Gurobi faster)',
                 fontsize=14, fontweight='bold')
    ax2.legend(fontsize=11)
    ax2.grid(True, alpha=0.3, axis='y')

    # 標註數值
    for i, (win, ratio) in enumerate(zip(windows_list, speedup_ratios)):
        label = f'{ratio:.2f}x'
        if ratio > 1:
            label += '\n(Gurobi faster)'
        else:
            label += '\n(cuOpt faster)'
        ax2.text(i, ratio, label, ha='center', va='bottom' if ratio > 1 else 'top',
                fontsize=9, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"✅ 圖表已儲存: {output_path}")


def plot_success_rate(gurobi_data, cuopt_data, output_path):
    """
    繪製成功率比較圖
    """
    print("\n📊 生成成功率比較圖...")

    fig, ax = plt.subplots(figsize=(12, 6))

    windows_list = []
    gurobi_success = []
    cuopt_success = []
    gurobi_total = []
    cuopt_total = []

    for window in WINDOWS:
        # Gurobi
        if window in gurobi_data and gurobi_data[window] is not None:
            gurobi_summary = gurobi_data[window]['summary']
            total = len(gurobi_summary)
            success = (gurobi_summary['Status'].str.lower() == 'optimal').sum()
            gurobi_success.append(success / total * 100 if total > 0 else 0)
            gurobi_total.append(total)
        else:
            gurobi_success.append(0)
            gurobi_total.append(0)

        # cuOpt
        if window in cuopt_data and cuopt_data[window] is not None:
            cuopt_summary = cuopt_data[window]['summary']
            total = len(cuopt_summary)
            success = (cuopt_summary['Status'].str.lower() == 'optimal').sum()
            cuopt_success.append(success / total * 100 if total > 0 else 0)
            cuopt_total.append(total)
        else:
            cuopt_success.append(0)
            cuopt_total.append(0)

        windows_list.append(window)

    x = np.arange(len(windows_list))
    width = 0.35

    bars1 = ax.bar(x - width/2, gurobi_success, width, label='Gurobi',
                   color='#1f77b4', alpha=0.8, edgecolor='black')
    bars2 = ax.bar(x + width/2, cuopt_success, width, label='cuOpt',
                   color='#76B900', alpha=0.8, edgecolor='black')

    ax.set_xlabel('Window Size', fontsize=12, fontweight='bold')
    ax.set_ylabel('Success Rate (%)', fontsize=12, fontweight='bold')
    ax.set_title('Success Rate Comparison: Gurobi vs cuOpt',
                fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels([w.upper() for w in windows_list])
    ax.set_ylim([0, 105])
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3, axis='y')

    # 標註數值
    for i, (g_rate, c_rate, g_tot, c_tot) in enumerate(zip(
        gurobi_success, cuopt_success, gurobi_total, cuopt_total)):
        ax.text(i - width/2, g_rate, f'{g_rate:.1f}%\n(n={g_tot})',
               ha='center', va='bottom', fontsize=8, fontweight='bold')
        ax.text(i + width/2, c_rate, f'{c_rate:.1f}%\n(n={c_tot})',
               ha='center', va='bottom', fontsize=8, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"✅ 圖表已儲存: {output_path}")


def generate_markdown_report(gurobi_data, cuopt_data, output_path):
    """
    生成完整的 Markdown 比較報告
    """
    print("\n📝 生成 Markdown 報告...")

    report = f"""# CVaR Portfolio Model: cuOpt vs Gurobi 完整比較報告

**生成時間**: {datetime.now().strftime('%Y-%m-%d %H:%M')}
**數據集**: Russell 3000 (2,009 stocks × 30 years)
**初始資金**: ${INITIAL_CAPITAL:,}
**Rebalancing**: 每 20 天一次

---

## 一、執行總結

"""

    # 統計總覽
    total_gurobi_periods = 0
    total_cuopt_periods = 0
    total_gurobi_success = 0
    total_cuopt_success = 0

    for window in WINDOWS:
        if window in gurobi_data and gurobi_data[window] is not None:
            summary = gurobi_data[window]['summary']
            total_gurobi_periods += len(summary)
            total_gurobi_success += (summary['Status'].str.lower() == 'optimal').sum()

        if window in cuopt_data and cuopt_data[window] is not None:
            summary = cuopt_data[window]['summary']
            total_cuopt_periods += len(summary)
            total_cuopt_success += (summary['Status'].str.lower() == 'optimal').sum()

    gurobi_success_rate = total_gurobi_success / total_gurobi_periods * 100 if total_gurobi_periods > 0 else 0
    cuopt_success_rate = total_cuopt_success / total_cuopt_periods * 100 if total_cuopt_periods > 0 else 0

    report += f"""
| Solver | 總 Periods | 成功數 | 失敗數 | 成功率 |
|--------|-----------|--------|--------|--------|
| **Gurobi** | {total_gurobi_periods:,} | {total_gurobi_success:,} | {total_gurobi_periods - total_gurobi_success:,} | **{gurobi_success_rate:.1f}%** |
| **cuOpt** | {total_cuopt_periods:,} | {total_cuopt_success:,} | {total_cuopt_periods - total_cuopt_success:,} | **{cuopt_success_rate:.1f}%** |

"""

    # 各窗口詳細對比
    report += """
---

## 二、各窗口詳細對比

### 2.1 性能對比表

| 窗口 | Periods | Gurobi 成功率 | cuOpt 成功率 | Gurobi 平均時間 | cuOpt 平均時間 | 速度比 |
|------|---------|--------------|-------------|----------------|---------------|--------|
"""

    for window in WINDOWS:
        gurobi_periods = 0
        cuopt_periods = 0
        gurobi_success = 0
        cuopt_success = 0
        gurobi_time = 0
        cuopt_time = 0

        if window in gurobi_data and gurobi_data[window] is not None:
            summary = gurobi_data[window]['summary']
            gurobi_periods = len(summary)
            gurobi_success = (summary['Status'].str.lower() == 'optimal').sum()
            if 'SolveTime' in summary.columns:
                gurobi_time = summary['SolveTime'].mean()

        if window in cuopt_data and cuopt_data[window] is not None:
            summary = cuopt_data[window]['summary']
            cuopt_periods = len(summary)
            cuopt_success = (summary['Status'].str.lower() == 'optimal').sum()
            if 'SolveTime' in summary.columns:
                cuopt_time = summary['SolveTime'].mean()

        gurobi_rate = gurobi_success / gurobi_periods * 100 if gurobi_periods > 0 else 0
        cuopt_rate = cuopt_success / cuopt_periods * 100 if cuopt_periods > 0 else 0
        speed_ratio = cuopt_time / gurobi_time if gurobi_time > 0 else 0

        report += f"| **{window}** | {gurobi_periods} | {gurobi_rate:.1f}% | {cuopt_rate:.1f}% | {gurobi_time:.2f}s | {cuopt_time:.2f}s | {speed_ratio:.2f}× |\n"

    # 財務績效比較
    report += """
---

## 三、財務績效比較

### 3.1 Market Value 演變

初始資金 **$1,000,000**，隨 rebalancing 的市值變化：

**⚠️ 注意**：由於數據中存在極端報酬事件（部分 period 報酬率超過 500%），累積市值呈現指數級增長。圖表使用**對數尺度（log scale）**以便觀察趨勢。極端報酬可能源於市場異常事件、股票分割或數據特性。

![Market Value](cvar_market_value.png)

#### 最終市值對比

| 窗口 | Gurobi 最終市值 | Gurobi 累積報酬 | cuOpt 最終市值 | cuOpt 累積報酬 |
|------|----------------|----------------|---------------|---------------|
"""

    for window in WINDOWS:
        gurobi_final = 0
        cuopt_final = 0

        if window in gurobi_data and gurobi_data[window] is not None:
            summary = gurobi_data[window]['summary']
            mv = calculate_cumulative_market_value(summary)
            gurobi_final = mv.iloc[-1]

        if window in cuopt_data and cuopt_data[window] is not None:
            summary = cuopt_data[window]['summary']
            mv = calculate_cumulative_market_value(summary)
            cuopt_final = mv.iloc[-1]

        gurobi_return = (gurobi_final / INITIAL_CAPITAL - 1) * 100
        cuopt_return = (cuopt_final / INITIAL_CAPITAL - 1) * 100

        report += f"| **{window}** | ${gurobi_final:,.0f} | {gurobi_return:+.2f}% | ${cuopt_final:,.0f} | {cuopt_return:+.2f}% |\n"

    report += """
### 3.2 Efficient Frontier

Risk vs Return 分析：

![Efficient Frontier](cvar_efficient_frontier.png)

### 3.3 Sharpe Ratio 比較

| 窗口 | Gurobi Sharpe | cuOpt Sharpe | 差異 |
|------|--------------|-------------|------|
"""

    for window in WINDOWS:
        gurobi_sharpe = 0
        cuopt_sharpe = 0

        # 從 Performance sheet 讀取 Sharpe Ratio（已經計算好的）
        if window in gurobi_data and gurobi_data[window] is not None:
            if 'performance' in gurobi_data[window] and gurobi_data[window]['performance'] is not None:
                perf = gurobi_data[window]['performance']
                if 'Sharpe' in perf.columns and len(perf) > 0:
                    gurobi_sharpe = perf['Sharpe'].iloc[0]  # Sharpe 在所有行都一樣
            else:
                # 如果沒有 Performance sheet，手動計算
                summary = gurobi_data[window]['summary']
                if 'ActualReturn' in summary.columns and len(summary) > 1:
                    returns = summary['ActualReturn'].dropna()
                    if returns.std() > 0:
                        gurobi_sharpe = returns.mean() / returns.std()

        if window in cuopt_data and cuopt_data[window] is not None:
            if 'performance' in cuopt_data[window] and cuopt_data[window]['performance'] is not None:
                perf = cuopt_data[window]['performance']
                if 'Sharpe' in perf.columns and len(perf) > 0:
                    cuopt_sharpe = perf['Sharpe'].iloc[0]
            else:
                # 如果沒有 Performance sheet，手動計算
                summary = cuopt_data[window]['summary']
                if 'ActualReturn' in summary.columns and len(summary) > 1:
                    returns = summary['ActualReturn'].dropna()
                    if returns.std() > 0:
                        cuopt_sharpe = returns.mean() / returns.std()

        diff = cuopt_sharpe - gurobi_sharpe
        report += f"| **{window}** | {gurobi_sharpe:.3f} | {cuopt_sharpe:.3f} | {diff:+.3f} |\n"

    # 求解時間分析
    report += """
---

## 四、求解時間分析

![Solve Time](cvar_solve_time.png)

### 4.1 時間增長趨勢

"""

    # 成功率分析
    report += """
---

## 五、成功率分析

![Success Rate](cvar_success_rate.png)

"""

    # 結論
    report += """
---

## 六、結論與建議

### 6.1 關鍵發現

"""

    if gurobi_success_rate > cuopt_success_rate:
        report += f"""
✅ **Gurobi 優勢**：
- 成功率更高：{gurobi_success_rate:.1f}% vs {cuopt_success_rate:.1f}%
- 穩定可靠

❌ **cuOpt 劣勢**：
- 成功率較低
- 可能在大規模問題上有困難
"""
    else:
        report += f"""
✅ **cuOpt 優勢**：
- 成功率相近或更高：{cuopt_success_rate:.1f}% vs {gurobi_success_rate:.1f}%

⚖️ **兩者接近**：
- 性能相當
"""

    report += """
### 6.2 使用建議

1. **小規模問題 (<120d)**：建議使用 Gurobi
2. **中等規模問題 (120d-600d)**：兩者皆可
3. **大規模問題 (>600d)**：需視具體情況

### 6.3 Trade-off 分析

| 指標 | Gurobi | cuOpt | 勝者 |
|------|--------|-------|------|
| 成功率 | {:.1f}% | {:.1f}% | {} |
| 求解時間 | - | - | - |
| 財務績效 | - | - | - |

---

**報告結束**
生成時間: {}
""".format(gurobi_success_rate, cuopt_success_rate,
          'Gurobi' if gurobi_success_rate > cuopt_success_rate else 'cuOpt',
          datetime.now().strftime('%Y-%m-%d %H:%M'))

    # 寫入文件
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"✅ 報告已儲存: {output_path}")


def main():
    """主函數"""
    print_section("CVaR Portfolio: cuOpt vs Gurobi 完整比較分析", width=100)
    print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # 1. 讀取所有數據
    print_section("1. 讀取數據")

    gurobi_data = {}
    cuopt_data = {}

    for window in WINDOWS:
        print(f"\n📂 讀取 {window} 窗口數據...")

        # Gurobi
        gurobi_result = load_solver_results('gurobi', window)
        if gurobi_result:
            gurobi_data[window] = gurobi_result
            print(f"  ✅ Gurobi: {len(gurobi_result['summary'])} periods")
        else:
            print(f"  ❌ Gurobi: 無數據")

        # cuOpt
        cuopt_result = load_solver_results('cuopt', window)
        if cuopt_result:
            cuopt_data[window] = cuopt_result
            print(f"  ✅ cuOpt: {len(cuopt_result['summary'])} periods")
        else:
            print(f"  ❌ cuOpt: 無數據")

    # 2. 生成圖表
    print_section("2. 生成圖表")

    # Market Value
    mv_path = OUTPUT_DIR / "cvar_market_value.png"
    plot_market_value_comparison(gurobi_data, cuopt_data, mv_path)

    # Efficient Frontier
    ef_path = OUTPUT_DIR / "cvar_efficient_frontier.png"
    plot_efficient_frontier(gurobi_data, cuopt_data, ef_path)

    # Solve Time
    st_path = OUTPUT_DIR / "cvar_solve_time.png"
    plot_solve_time_comparison(gurobi_data, cuopt_data, st_path)

    # Success Rate
    sr_path = OUTPUT_DIR / "cvar_success_rate.png"
    plot_success_rate(gurobi_data, cuopt_data, sr_path)

    # 3. 生成報告
    print_section("3. 生成報告")

    report_path = OUTPUT_DIR / "cvar_comparison_report.md"
    generate_markdown_report(gurobi_data, cuopt_data, report_path)

    # 完成
    print_section("✅ 分析完成！", width=100)
    print(f"\n📁 所有結果已儲存至: {OUTPUT_DIR}/")
    print(f"   - cvar_market_value.png")
    print(f"   - cvar_efficient_frontier.png")
    print(f"   - cvar_solve_time.png")
    print(f"   - cvar_success_rate.png")
    print(f"   - cvar_comparison_report.md")
    print(f"\n結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")


if __name__ == "__main__":
    main()
