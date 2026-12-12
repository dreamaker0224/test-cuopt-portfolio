"""
數據驗證工具
檢查 Russell 3000 數據的完整性和質量
"""

import pandas as pd
import numpy as np
import sys
from pathlib import Path
from datetime import datetime

def validate_data(filepath):
    """驗證數據檔案"""
    print("="*70)
    print("數據驗證工具")
    print("="*70)
    print(f"\n檔案: {filepath}")
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # 讀取數據
    try:
        df = pd.read_csv(filepath, index_col=0, parse_dates=True)
        print(f"✓ 成功讀取數據")
    except Exception as e:
        print(f"✗ 讀取失敗: {e}")
        return False

    # 基本信息
    print("\n" + "="*70)
    print("基本信息")
    print("="*70)
    print(f"  形狀: {df.shape[0]:,} periods × {df.shape[1]:,} stocks")
    print(f"  記憶體使用: {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
    print(f"\n  時間範圍:")
    print(f"    起始: {df.index[0]}")
    print(f"    結束: {df.index[-1]}")
    print(f"    總天數: {(df.index[-1] - df.index[0]).days} 天")

    # 檢查索引
    print("\n" + "="*70)
    print("時間索引檢查")
    print("="*70)

    # 檢查是否有重複
    duplicates = df.index.duplicated().sum()
    if duplicates > 0:
        print(f"  ✗ 發現 {duplicates} 個重複的時間點")
    else:
        print(f"  ✓ 無重複時間點")

    # 檢查排序
    if df.index.is_monotonic_increasing:
        print(f"  ✓ 時間索引已排序")
    else:
        print(f"  ✗ 時間索引未排序")

    # 檢查時間間隔
    time_diffs = df.index.to_series().diff()
    most_common_diff = time_diffs.mode()[0] if len(time_diffs) > 0 else None
    print(f"  最常見時間間隔: {most_common_diff}")

    # 缺失數據檢查
    print("\n" + "="*70)
    print("缺失數據檢查")
    print("="*70)

    missing_count = df.isnull().sum().sum()
    missing_ratio = missing_count / (df.shape[0] * df.shape[1])

    print(f"  總缺失數: {missing_count:,} ({missing_ratio*100:.2f}%)")

    if missing_count > 0:
        print(f"\n  各股票缺失比例:")
        missing_by_stock = df.isnull().sum() / len(df)
        print(f"    0%:       {(missing_by_stock == 0).sum():4d} 支 (完美)")
        print(f"    0-1%:     {((missing_by_stock > 0) & (missing_by_stock <= 0.01)).sum():4d} 支 (優秀)")
        print(f"    1-5%:     {((missing_by_stock > 0.01) & (missing_by_stock <= 0.05)).sum():4d} 支 (良好)")
        print(f"    5-10%:    {((missing_by_stock > 0.05) & (missing_by_stock <= 0.10)).sum():4d} 支 (可接受)")
        print(f"    >10%:     {(missing_by_stock > 0.10).sum():4d} 支 (警告)")

        if (missing_by_stock > 0.10).sum() > 0:
            print(f"\n  ⚠ 缺失 >10% 的股票:")
            high_missing = missing_by_stock[missing_by_stock > 0.10].sort_values(ascending=False)
            for stock, ratio in high_missing.head(10).items():
                print(f"    {stock}: {ratio*100:.1f}%")
            if len(high_missing) > 10:
                print(f"    ... 還有 {len(high_missing)-10} 支")
    else:
        print(f"  ✓ 無缺失數據")

    # 數據質量檢查
    print("\n" + "="*70)
    print("數據質量檢查")
    print("="*70)

    # 統計
    print(f"\n  Returns 統計:")
    print(f"    平均值: {df.mean().mean():.6f}")
    print(f"    中位數: {df.median().median():.6f}")
    print(f"    標準差: {df.std().mean():.6f}")
    print(f"    最小值: {df.min().min():.6f}")
    print(f"    最大值: {df.max().max():.6f}")

    # 檢查 inf
    inf_count = np.isinf(df.values).sum()
    if inf_count > 0:
        print(f"\n  ✗ 發現 {inf_count} 個 inf 值")
    else:
        print(f"\n  ✓ 無 inf 值")

    # 檢查極端值
    extreme_threshold = 1.0  # 100%
    extreme_mask = df.abs() > extreme_threshold
    extreme_count = extreme_mask.sum().sum()

    if extreme_count > 0:
        print(f"  ⚠ 發現 {extreme_count} 個極端值 (|return| > {extreme_threshold*100}%)")
        extreme_by_stock = extreme_mask.sum()
        top_extreme = extreme_by_stock[extreme_by_stock > 0].sort_values(ascending=False).head(5)
        print(f"\n    極端值最多的股票:")
        for stock, count in top_extreme.items():
            print(f"      {stock}: {count} 次")
    else:
        print(f"  ✓ 無極端值 (|return| > {extreme_threshold*100}%)")

    # 零方差檢查
    zero_var = df.columns[df.std() == 0].tolist()
    if len(zero_var) > 0:
        print(f"\n  ✗ 發現 {len(zero_var)} 支零方差股票 (價格從不變動)")
        for stock in zero_var[:5]:
            print(f"    {stock}")
        if len(zero_var) > 5:
            print(f"    ... 還有 {len(zero_var)-5} 支")
    else:
        print(f"  ✓ 無零方差股票")

    # 相關性檢查（抽樣）
    print("\n" + "="*70)
    print("相關性分析 (抽樣 50 支)")
    print("="*70)

    sample_size = min(50, df.shape[1])
    sample_stocks = np.random.choice(df.columns, sample_size, replace=False)
    corr_matrix = df[sample_stocks].corr()

    print(f"\n  相關係數統計:")
    # 只看上三角（去除對角線）
    upper_triangle = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
    corr_values = upper_triangle.values.flatten()
    corr_values = corr_values[~np.isnan(corr_values)]

    print(f"    平均相關性: {corr_values.mean():.3f}")
    print(f"    中位數: {np.median(corr_values):.3f}")
    print(f"    最高相關性: {corr_values.max():.3f}")
    print(f"    最低相關性: {corr_values.min():.3f}")

    high_corr = (corr_values > 0.9).sum()
    if high_corr > 0:
        print(f"\n  ⚠ 發現 {high_corr} 對高度相關 (>0.9) 的股票")
    else:
        print(f"\n  ✓ 無異常高相關")

    # 綜合評分
    print("\n" + "="*70)
    print("綜合評分")
    print("="*70)

    score = 100
    issues = []

    if missing_ratio > 0.01:
        score -= 10
        issues.append(f"缺失數據較多 ({missing_ratio*100:.2f}%)")

    if inf_count > 0:
        score -= 20
        issues.append(f"含有 inf 值 ({inf_count})")

    if extreme_count > df.shape[0] * df.shape[1] * 0.001:  # 超過 0.1%
        score -= 10
        issues.append(f"極端值較多 ({extreme_count})")

    if len(zero_var) > 0:
        score -= 15
        issues.append(f"含有零方差股票 ({len(zero_var)})")

    if duplicates > 0:
        score -= 20
        issues.append(f"時間索引有重複 ({duplicates})")

    if not df.index.is_monotonic_increasing:
        score -= 15
        issues.append("時間索引未排序")

    print(f"\n  總分: {score}/100")

    if score >= 90:
        status = "優秀 ✓"
        color = "🟢"
    elif score >= 75:
        status = "良好 ✓"
        color = "🟡"
    elif score >= 60:
        status = "可接受 ⚠"
        color = "🟠"
    else:
        status = "需要改進 ✗"
        color = "🔴"

    print(f"  狀態: {color} {status}")

    if len(issues) > 0:
        print(f"\n  問題:")
        for issue in issues:
            print(f"    - {issue}")
    else:
        print(f"\n  ✓ 無明顯問題")

    # 建議
    print("\n" + "="*70)
    print("建議")
    print("="*70)

    if score >= 90:
        print("  ✓ 數據質量優秀，可直接用於優化")
    elif score >= 75:
        print("  數據質量良好，建議:")
        if missing_ratio > 0:
            print("    - 考慮填充缺失數據")
        if extreme_count > 0:
            print("    - 檢查並處理極端值")
    else:
        print("  ⚠ 建議改進:")
        if inf_count > 0:
            print("    - 必須移除 inf 值")
        if len(zero_var) > 0:
            print("    - 移除零方差股票")
        if duplicates > 0:
            print("    - 移除重複的時間點")
        if not df.index.is_monotonic_increasing:
            print("    - 排序時間索引")

    print("\n" + "="*70)
    print("驗證完成")
    print("="*70)

    return score >= 60  # 60 分以上視為合格

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python validate_russell3000_data.py <data_file.csv>")
        print("\n範例:")
        print("  python validate_russell3000_data.py datasets/russell3000/russell3000_2y_hourly_returns.csv")
        sys.exit(1)

    filepath = sys.argv[1]

    if not Path(filepath).exists():
        print(f"✗ 檔案不存在: {filepath}")
        sys.exit(1)

    passed = validate_data(filepath)

    sys.exit(0 if passed else 1)
