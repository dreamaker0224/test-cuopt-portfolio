#!/usr/bin/env python3
"""
清理 Russell 3000 資料集：
1. 移除值前面的單引號 '
2. 移除所有 return 都是 0 的股票欄位
"""

import pandas as pd
import numpy as np
from datetime import datetime

def clean_dataset(input_file, output_file):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] 開始讀取檔案: {input_file}")

    # 讀取 CSV 檔案
    df = pd.read_csv(input_file, index_col=0)

    print(f"原始資料大小: {df.shape[0]} 列 × {df.shape[1]} 欄")
    print(f"資料範圍: {df.index[0]} 到 {df.index[-1]}")

    # 1. 移除值前面的單引號
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] 移除單引號...")

    # 檢查是否有包含單引號的值
    def remove_leading_quote(val):
        if isinstance(val, str) and val.startswith("'"):
            return val[1:]
        return val

    # 應用到所有值
    df = df.map(remove_leading_quote)

    # 確保所有值都是數值型態
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    print("單引號移除完成")

    # 2. 移除所有 return 都是 0 的欄位
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] 檢查全為 0 的欄位...")

    # 找出所有值都是 0 或 NaN 的欄位
    zero_columns = []
    for col in df.columns:
        non_zero = df[col].fillna(0).abs().sum()
        if non_zero == 0:
            zero_columns.append(col)

    print(f"發現 {len(zero_columns)} 個全為 0 的欄位:")
    if zero_columns:
        for col in zero_columns[:10]:  # 只顯示前 10 個
            print(f"  - {col}")
        if len(zero_columns) > 10:
            print(f"  ... 還有 {len(zero_columns) - 10} 個")

    # 移除這些欄位
    df_cleaned = df.drop(columns=zero_columns)

    print(f"\n清理後資料大小: {df_cleaned.shape[0]} 列 × {df_cleaned.shape[1]} 欄")
    print(f"移除了 {len(zero_columns)} 個欄位")

    # 儲存結果
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] 儲存到: {output_file}")
    df_cleaned.to_csv(output_file)

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] 清理完成！")

    # 儲存被移除的股票清單
    removed_list_file = input_file.replace('.csv', '_removed_stocks.txt')
    with open(removed_list_file, 'w') as f:
        f.write(f"清理時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"移除了 {len(zero_columns)} 個全為 0 的股票欄位:\n\n")
        for col in zero_columns:
            f.write(f"{col}\n")

    print(f"被移除的股票清單已儲存到: {removed_list_file}")

    return df_cleaned, zero_columns

if __name__ == "__main__":
    input_file = "datasets/russell3000/us_stocks_30y_daily_returns_clean.csv"
    output_file = "datasets/russell3000/us_stocks_30y_daily_returns_clean.csv"

    df_cleaned, removed = clean_dataset(input_file, output_file)

    print("\n" + "="*60)
    print("清理摘要:")
    print(f"  處理的檔案: {input_file}")
    print(f"  原始欄位數: {df_cleaned.shape[1] + len(removed)}")
    print(f"  清理後欄位數: {df_cleaned.shape[1]}")
    print(f"  移除欄位數: {len(removed)}")
    print(f"  保留率: {df_cleaned.shape[1] / (df_cleaned.shape[1] + len(removed)) * 100:.1f}%")
    print("="*60)
