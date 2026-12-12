#!/usr/bin/env python3
"""
後處理腳本：將歸一化權重轉換為實際美元金額
Initial Capital: $1,000,000
"""

import pandas as pd
import numpy as np
import os
import sys
from datetime import datetime

# ============================================================================
# 配置
# ============================================================================
INITIAL_CAPITAL = 1_000_000  # $1 million

# 窗口列表
WINDOWS = ['60d', '120d', '240d', '600d', '1200d']

# 輸入/輸出目錄
INPUT_DIR = 'results/gurobi/daily'
OUTPUT_DIR = 'results/gurobi/daily_1m'

# ============================================================================
# 主處理函數
# ============================================================================
def convert_window_to_dollars(window_name):
    """
    轉換單個窗口的結果為美元金額

    Args:
        window_name: 窗口名稱 (如 '60d')
    """
    input_file = f'{INPUT_DIR}/omega_gurobi_{window_name}.xlsx'
    output_file = f'{OUTPUT_DIR}/omega_gurobi_{window_name}_1M.xlsx'

    print(f"\n{'='*70}")
    print(f"處理窗口: {window_name}")
    print(f"{'='*70}")

    if not os.path.exists(input_file):
        print(f"  ✗ 檔案不存在: {input_file}")
        return False

    try:
        # 讀取所有sheets
        print(f"  讀取檔案...")
        df_dict = pd.read_excel(input_file, sheet_name=None)

        # 處理 Summary sheet
        df_summary = df_dict['Summary'].copy()
        if 'market_value' in df_summary.columns:
            df_summary['market_value_dollar'] = df_summary['market_value'] * INITIAL_CAPITAL
        if 'long_sum' in df_summary.columns:
            df_summary['long_sum_dollar'] = df_summary['long_sum'] * INITIAL_CAPITAL
        if 'short_sum' in df_summary.columns:
            df_summary['short_sum_dollar'] = df_summary['short_sum'] * INITIAL_CAPITAL
        if 'portfolio_return' in df_summary.columns:
            # 注意：return是百分比，不需要乘以資本
            # 但可以計算實際dollar gain
            df_summary['dollar_gain'] = df_summary['portfolio_return'] * INITIAL_CAPITAL

        # 處理 Weights sheet
        df_weights = df_dict['Weights'].copy()

        # 找出股票欄位（排除metadata欄位）
        meta_cols = ['period', 'rebalance_period', 'train_start', 'train_end', 'predict_period']
        stock_cols = [col for col in df_weights.columns if col not in meta_cols]

        # 轉換權重為美元金額
        for stock in stock_cols:
            df_weights[f'{stock}_dollar'] = df_weights[stock] * INITIAL_CAPITAL

        # 重新排列欄位：metadata + 原始權重 + 美元金額
        weight_cols = [col for col in df_weights.columns if not col.endswith('_dollar')]
        dollar_cols = [col for col in df_weights.columns if col.endswith('_dollar')]
        df_weights = df_weights[weight_cols + dollar_cols]

        # Performance 和 Params 不需要修改（只是metrics）
        df_performance = df_dict['Performance'].copy()
        df_params = df_dict['Params'].copy()

        # 添加參數說明
        new_param = pd.DataFrame({
            'Parameter': ['INITIAL_CAPITAL', 'CONVERSION_DATE'],
            'Value': [INITIAL_CAPITAL, datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
        })
        df_params = pd.concat([df_params, new_param], ignore_index=True)

        # 保存結果
        print(f"  保存結果...")
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df_summary.to_excel(writer, sheet_name='Summary', index=False)
            df_weights.to_excel(writer, sheet_name='Weights', index=False)
            df_performance.to_excel(writer, sheet_name='Performance', index=False)
            df_params.to_excel(writer, sheet_name='Params', index=False)

        # 報告統計
        file_size = os.path.getsize(output_file) / 1024 / 1024
        print(f"  ✓ 完成")
        print(f"    輸出檔案: {output_file}")
        print(f"    檔案大小: {file_size:.1f} MB")

        if 'market_value_dollar' in df_summary.columns:
            avg_mv = df_summary['market_value_dollar'].mean()
            print(f"    平均Market Value: ${avg_mv:,.2f}")

        return True

    except Exception as e:
        print(f"  ✗ 處理錯誤: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函數"""

    print("="*70)
    print("權重轉換為實際美元金額")
    print("="*70)
    print(f"Initial Capital: ${INITIAL_CAPITAL:,}")
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 創建輸出目錄
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"\n輸出目錄: {OUTPUT_DIR}")

    # 處理每個窗口
    success_count = 0
    fail_count = 0

    for window in WINDOWS:
        if convert_window_to_dollars(window):
            success_count += 1
        else:
            fail_count += 1

    # 總結
    print(f"\n{'='*70}")
    print("轉換完成")
    print(f"{'='*70}")
    print(f"  成功: {success_count}/{len(WINDOWS)} 個窗口")
    print(f"  失敗: {fail_count}/{len(WINDOWS)} 個窗口")

    if success_count > 0:
        print(f"\n轉換後的結果保存於: {OUTPUT_DIR}/")
        print(f"\n檔案列表:")
        os.system(f"ls -lh {OUTPUT_DIR}/*.xlsx")

    print(f"\n{'='*70}")

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
