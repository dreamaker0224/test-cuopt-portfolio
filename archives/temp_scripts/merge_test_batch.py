#!/usr/bin/env python3
"""
合併測試批次結果到主文件
這樣後續批次可以從正確的 period 繼續
"""
import pandas as pd
import openpyxl
import shutil
from datetime import datetime

print("=" * 80)
print("  合併測試批次結果")
print("=" * 80)

# Backup original file
backup_file = f"debug_cuopt_run_until_crash_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
shutil.copy('debug_cuopt_run_until_crash.xlsx', backup_file)
print(f"✅ 原始文件已備份: {backup_file}")

# Load original file (Period 1-3252)
df_orig_summary = pd.read_excel('debug_cuopt_run_until_crash.xlsx', sheet_name='Summary')
df_orig_weights = pd.read_excel('debug_cuopt_run_until_crash.xlsx', sheet_name='Portfolio_Weights')
df_orig_metrics = pd.read_excel('debug_cuopt_run_until_crash.xlsx', sheet_name='Portfolio_Metrics')

print(f"✅ 原始數據: {len(df_orig_summary)} periods (Period 1-{df_orig_summary['Period'].max()})")

# Load test batch (Period 3254-3303)
df_test_summary = pd.read_excel('debug_cuopt_resumed.xlsx', sheet_name='Summary')
df_test_weights = pd.read_excel('debug_cuopt_resumed.xlsx', sheet_name='Portfolio_Weights')
df_test_metrics = pd.read_excel('debug_cuopt_resumed.xlsx', sheet_name='Portfolio_Metrics')

print(f"✅ 測試批次: {len(df_test_summary)} periods (Period {df_test_summary['Period'].min()}-{df_test_summary['Period'].max()})")

# Merge (append test batch to original)
df_merged_summary = pd.concat([df_orig_summary, df_test_summary], ignore_index=True)
df_merged_weights = pd.concat([df_orig_weights, df_test_weights], ignore_index=True)
df_merged_metrics = pd.concat([df_orig_metrics, df_test_metrics], ignore_index=True)

print(f"✅ 合併後: {len(df_merged_summary)} periods (Period 1-{df_merged_summary['Period'].max()})")

# Save to new combined file
combined_file = 'debug_cuopt_combined.xlsx'
with pd.ExcelWriter(combined_file, engine='openpyxl') as writer:
    df_merged_summary.to_excel(writer, sheet_name='Summary', index=False)
    df_merged_weights.to_excel(writer, sheet_name='Portfolio_Weights', index=False)
    df_merged_metrics.to_excel(writer, sheet_name='Portfolio_Metrics', index=False)

print(f"✅ 合併文件已保存: {combined_file}")
print()

# Update resume script to use combined file
print("📝 更新 resume script 使用合併文件...")
with open('script/cuopt/omega_cuopt_resume_from_crash.py', 'r') as f:
    content = f.read()

content = content.replace(
    "EXISTING_EXCEL = 'debug_cuopt_run_until_crash.xlsx'",
    "EXISTING_EXCEL = 'debug_cuopt_combined.xlsx'"
)

with open('script/cuopt/omega_cuopt_resume_from_crash.py', 'w') as f:
    f.write(content)

print("✅ Resume script 已更新")
print()

# Summary
print("=" * 80)
print("  準備就緒")
print("=" * 80)
print(f"合併文件: {combined_file}")
print(f"包含: Period 1-{df_merged_summary['Period'].max()} ({len(df_merged_summary)} periods)")
print(f"剩餘: Period {df_merged_summary['Period'].max() + 1}-5066 ({5066 - df_merged_summary['Period'].max()} periods)")
print()
print("🚀 現在可以執行:")
print("  ./execute_remaining_periods.sh")
print()
