#!/usr/bin/env python3
"""
資料清理 - 方案 1：刪除異常股票
刪除有異常值（絕對值 > 1）的股票列
"""

import pandas as pd
import numpy as np
from datetime import datetime

print("=" * 80)
print("資料清理 - 方案 1：刪除異常股票")
print("=" * 80)
print(f"執行時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# 讀取已四捨五入的數據
df = pd.read_csv('datasets/russell3000/us_stocks_30y_daily_returns_cleaned.csv',
                 index_col=0, parse_dates=True)

print(f"原始數據：{df.shape[0]} 行 × {df.shape[1]} 列")
print(f"時間範圍：{df.index[0]} 到 {df.index[-1]}")

# 找出有異常值的列（絕對值 > 1）
outlier_threshold = 1.0
outlier_cols = []

for col in df.columns:
    max_abs = df[col].abs().max()
    if max_abs > outlier_threshold:
        outlier_cols.append(col)

print(f"\n有異常值的股票：{len(outlier_cols)} 個")
print(f"將被刪除的股票前 20 個：")
for i, col in enumerate(outlier_cols[:20], 1):
    max_val = df[col].max()
    min_val = df[col].min()
    print(f"  {i:2d}. {col:6s}: 範圍 [{min_val:.4f}, {max_val:.4f}]")

if len(outlier_cols) > 20:
    print(f"  ... 共 {len(outlier_cols)} 個")

# 刪除異常列
df_clean = df.drop(columns=outlier_cols)

print(f"\n清理後數據：{df_clean.shape[0]} 行 × {df_clean.shape[1]} 列")
print(f"保留股票：{df_clean.shape[1]} 個")

# 檢查清理後的數據範圍
print(f"\n清理後數據統計：")
print(f"  數值範圍：[{df_clean.min().min():.4f}, {df_clean.max().max():.4f}]")
print(f"  平均報酬率：{df_clean.mean().mean():.6f}")
print(f"  平均標準差：{df_clean.std().mean():.6f}")
print(f"  零值比例：{(df_clean == 0).sum().sum() / (df_clean.shape[0] * df_clean.shape[1]) * 100:.2f}%")

# 保存清理後的數據
output_file = 'datasets/russell3000/us_stocks_30y_daily_returns_clean_method1.csv'
df_clean.to_csv(output_file)

print(f"\n✅ 清理完成")
print(f"輸出文件：{output_file}")
print(f"最終維度：{df_clean.shape[0]} 行 × {df_clean.shape[1]} 列")

# 保存被刪除的股票列表
removed_file = 'datasets/russell3000/removed_stocks_method1.txt'
with open(removed_file, 'w') as f:
    f.write(f"被刪除的股票列表（共 {len(outlier_cols)} 個）\n")
    f.write(f"刪除原因：有異常值（絕對值 > {outlier_threshold}）\n")
    f.write(f"刪除時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    for col in sorted(outlier_cols):
        max_val = df[col].max()
        min_val = df[col].min()
        f.write(f"{col}: 範圍 [{min_val:.4f}, {max_val:.4f}]\n")

print(f"被刪除股票列表：{removed_file}")

print("\n" + "=" * 80)
print("方案 1 完成：已刪除異常股票，保留乾淨數據")
print("=" * 80)
