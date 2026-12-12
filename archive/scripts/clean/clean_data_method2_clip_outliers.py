#!/usr/bin/env python3
"""
資料清理 - 方案 2：Clip 截斷異常值
保留所有股票，將異常值截斷到合理範圍 [-1, 1]
"""

import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("資料清理 - 方案 2：Clip 截斷異常值")
print("=" * 80)
print(f"執行時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# 讀取已四捨五入的數據
df = pd.read_csv('datasets/russell3000/us_stocks_30y_daily_returns_cleaned.csv',
                 index_col=0, parse_dates=True)

print(f"原始數據：{df.shape[0]} 行 × {df.shape[1]} 列")
print(f"時間範圍：{df.index[0]} 到 {df.index[-1]}")

# 統計處理前的異常值
outlier_threshold = 1.0
outliers_before = (df.abs() > outlier_threshold).sum().sum()
print(f"\n處理前異常值數量：{outliers_before:,} 個數據點")
print(f"異常值比例：{outliers_before / (df.shape[0] * df.shape[1]) * 100:.3f}%")

# 找出有異常值的股票
outlier_stocks = []
for col in df.columns:
    max_abs = df[col].abs().max()
    if max_abs > outlier_threshold:
        outlier_stocks.append({
            'stock': col,
            'max': df[col].max(),
            'min': df[col].min(),
            'max_abs': max_abs,
            'n_outliers': (df[col].abs() > outlier_threshold).sum()
        })

outlier_df = pd.DataFrame(outlier_stocks).sort_values('max_abs', ascending=False)
print(f"\n有異常值的股票：{len(outlier_df)} 個")
print(f"\n前 10 個最嚴重異常：")
print(outlier_df.head(10).to_string(index=False))

# Clip 到 [-1, 1] 範圍
clip_min = -1.0
clip_max = 1.0
df_clean = df.clip(lower=clip_min, upper=clip_max)

print(f"\n截斷範圍：[{clip_min}, {clip_max}]")

# 統計處理後的情況
outliers_after = (df_clean.abs() > outlier_threshold).sum().sum()
print(f"\n處理後異常值數量：{outliers_after:,} 個數據點")
print(f"修正的數據點：{outliers_before - outliers_after:,}")

# 檢查清理後的數據範圍
print(f"\n清理後數據統計：")
print(f"  股票數量：{df_clean.shape[1]}")
print(f"  數值範圍：[{df_clean.min().min():.4f}, {df_clean.max().max():.4f}]")
print(f"  平均報酬率：{df_clean.mean().mean():.6f}")
print(f"  平均標準差：{df_clean.std().mean():.6f}")
print(f"  零值比例：{(df_clean == 0).sum().sum() / (df_clean.shape[0] * df_clean.shape[1]) * 100:.2f}%")

# 保存清理後的數據
output_file = 'datasets/russell3000/us_stocks_30y_daily_returns_clean_method2.csv'
df_clean.to_csv(output_file)

print(f"\n✅ 清理完成")
print(f"輸出文件：{output_file}")
print(f"最終維度：{df_clean.shape[0]} 行 × {df_clean.shape[1]} 列")

# 保存修正記錄
log_file = 'datasets/russell3000/clip_log_method2.txt'
with open(log_file, 'w') as f:
    f.write(f"Clip 截斷記錄\n")
    f.write(f"截斷範圍：[{clip_min}, {clip_max}]\n")
    f.write(f"執行時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    f.write(f"處理前異常值：{outliers_before:,} 個數據點\n")
    f.write(f"處理後異常值：{outliers_after:,} 個數據點\n")
    f.write(f"修正數據點：{outliers_before - outliers_after:,}\n\n")
    f.write(f"受影響的股票（共 {len(outlier_df)} 個）：\n\n")
    for _, row in outlier_df.iterrows():
        f.write(f"{row['stock']:6s}: 原始範圍 [{row['min']:10.4f}, {row['max']:10.4f}], "
                f"修正 {row['n_outliers']} 個數據點\n")

print(f"修正記錄：{log_file}")

print("\n" + "=" * 80)
print("方案 2 完成：已截斷異常值，保留所有股票")
print("=" * 80)
