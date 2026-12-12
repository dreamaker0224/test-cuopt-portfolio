"""
Russell 3000 數據抓取腳本 - 改進版
支持從多個來源讀取 ticker 列表，並提供更完善的數據質量控制
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import time
import argparse
from pathlib import Path

warnings.filterwarnings('ignore')

# ==================== 配置參數 ====================
class Config:
    # 數據範圍（Yahoo Finance hourly 數據只保留 730 天）
    START_DATE = "2024-03-17"  # 730 天前（從 2026-03-16 往回算）
    END_DATE = "2026-03-16"    # 今天
    INTERVAL = "1h"

    # 質量控制
    MAX_MISSING_RATIO = 0.3     # 超過30%缺失就移除
    MIN_VALID_PERIODS = 100     # 最少需要100個有效數據點
    MAX_EXTREME_RETURN = 1.0    # 超過100%的return視為異常

    # 批次下載參數
    BATCH_SIZE = 50             # 每批下載50支股票
    RETRY_DELAY = 2             # 失敗後等待秒數
    MAX_RETRIES = 3             # 最大重試次數

    # 輸出
    OUTPUT_DIR = Path("datasets/russell3000")
    OUTPUT_FILE = OUTPUT_DIR / "russell3000_2y_hourly_returns.csv"
    PRICE_FILE = OUTPUT_DIR / "russell3000_2y_hourly_prices.csv"
    TICKER_FILE = OUTPUT_DIR / "russell3000_tickers.csv"

# ==================== Ticker 來源 ====================
def load_tickers_from_file(filepath):
    """從 CSV 檔案讀取 ticker 列表"""
    try:
        df = pd.read_csv(filepath)
        if 'Ticker' in df.columns:
            tickers = df['Ticker'].tolist()
        elif 'Symbol' in df.columns:
            tickers = df['Symbol'].tolist()
        else:
            # 假設第一列是 ticker
            tickers = df.iloc[:, 0].tolist()

        tickers = [str(t).strip().upper() for t in tickers if pd.notna(t)]
        print(f"✓ 從檔案讀取 {len(tickers)} 支股票")
        return tickers
    except Exception as e:
        print(f"✗ 讀取檔案失敗: {e}")
        return []

def get_tickers_from_wikipedia():
    """從 Wikipedia 獲取 ticker"""
    print("從 Wikipedia 獲取 ticker...")
    tickers = []

    # 先嘗試 Russell 1000
    try:
        url = "https://en.wikipedia.org/wiki/Russell_1000_Index"
        tables = pd.read_html(url, header=0)
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                tickers.extend(table[col].tolist())
                break
        print(f"  ✓ Russell 1000: {len(tickers)} 支")
    except Exception as e:
        print(f"  ✗ Russell 1000: {e}")

    # 嘗試 Russell 2000
    try:
        url = "https://en.wikipedia.org/wiki/Russell_2000_Index"
        tables = pd.read_html(url, header=0)
        initial_count = len(tickers)
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                new_tickers = table[col].tolist()
                tickers.extend(new_tickers)
                print(f"  ✓ Russell 2000: {len(new_tickers)} 支")
                break
    except Exception as e:
        print(f"  ✗ Russell 2000: {e}")

    # 如果都失敗，使用 S&P 500 作為測試替代
    if len(tickers) == 0:
        print(f"\n  ⚠ Russell 列表獲取失敗，使用 S&P 500 替代...")
        try:
            url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            tables = pd.read_html(url, header=0)
            sp500 = tables[0]
            tickers = sp500['Symbol'].tolist()
            print(f"  ✓ S&P 500: {len(tickers)} 支")
        except Exception as e:
            print(f"  ✗ S&P 500 也失敗: {e}")

    return tickers

def get_tickers(source='auto', custom_file=None):
    """
    獲取 ticker 列表

    Args:
        source: 'file', 'wikipedia', 'auto'
        custom_file: 自定義檔案路徑
    """
    tickers = []

    if source == 'file' or (source == 'auto' and custom_file):
        filepath = custom_file or Config.TICKER_FILE
        if Path(filepath).exists():
            tickers = load_tickers_from_file(filepath)
        else:
            print(f"⚠ 檔案不存在: {filepath}")

    if len(tickers) == 0 and source in ['wikipedia', 'auto']:
        tickers = get_tickers_from_wikipedia()

    # 清理
    tickers = [t.replace('.', '-').strip().upper() for t in tickers if isinstance(t, str) and pd.notna(t)]
    tickers = sorted(list(set(tickers)))

    print(f"\n總共 {len(tickers)} 支唯一股票代碼")
    return tickers

# ==================== 數據下載 ====================
def download_batch(tickers_batch, start_date, end_date, interval="1h"):
    """批次下載數據"""
    results = {}
    failed = []

    for ticker in tickers_batch:
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(start=start_date, end=end_date, interval=interval, timeout=10)

            if not df.empty and len(df) > Config.MIN_VALID_PERIODS:
                results[ticker] = df['Close']
                print(f"    ✓ {ticker}: {len(df)} periods")
            else:
                failed.append(ticker)
                print(f"    ✗ {ticker}: 數據不足 ({len(df)} periods)")

        except Exception as e:
            failed.append(ticker)
            print(f"    ✗ {ticker}: {str(e)[:50]}")

        time.sleep(0.1)  # 避免請求過快

    return results, failed

def download_all_data(tickers, start_date, end_date, interval="1h", batch_size=50):
    """批次下載所有數據"""
    print(f"\n開始下載數據")
    print(f"  時間範圍: {start_date} 到 {end_date}")
    print(f"  間隔: {interval}")
    print(f"  總數: {len(tickers)} 支")
    print(f"  批次大小: {batch_size}\n")

    all_prices = {}
    all_failed = []

    # 分批下載
    num_batches = (len(tickers) + batch_size - 1) // batch_size

    for i in range(num_batches):
        start_idx = i * batch_size
        end_idx = min((i + 1) * batch_size, len(tickers))
        batch = tickers[start_idx:end_idx]

        print(f"批次 {i+1}/{num_batches} ({start_idx+1}-{end_idx}):")

        batch_results, batch_failed = download_batch(batch, start_date, end_date, interval)
        all_prices.update(batch_results)
        all_failed.extend(batch_failed)

        # 顯示進度
        success_rate = len(all_prices) / (start_idx + len(batch)) * 100
        print(f"  累計: 成功 {len(all_prices)}, 失敗 {len(all_failed)}, 成功率 {success_rate:.1f}%\n")

        # 批次間休息
        if i < num_batches - 1:
            time.sleep(1)

    print(f"下載完成:")
    print(f"  ✓ 成功: {len(all_prices)} 支")
    print(f"  ✗ 失敗: {len(all_failed)} 支")

    return all_prices, all_failed

# ==================== 數據質量控制 ====================
def quality_control(df_prices, config=Config):
    """
    數據質量控制
    1. 移除缺失過多的股票
    2. 檢測異常值
    3. Forward fill 處理假日/暫停交易
    """
    print("\n" + "="*70)
    print("數據質量控制")
    print("="*70)

    df = pd.DataFrame(df_prices)
    print(f"\n原始數據: {df.shape[0]} periods × {df.shape[1]} stocks")

    # 1. 缺失數據分析
    print("\n【1】缺失數據分析")
    missing_ratios = df.isnull().sum() / len(df)

    print(f"  缺失比例分布:")
    print(f"    0-5%:   {(missing_ratios <= 0.05).sum():4d} 支 (優質)")
    print(f"    5-10%:  {((missing_ratios > 0.05) & (missing_ratios <= 0.10)).sum():4d} 支 (良好)")
    print(f"    10-20%: {((missing_ratios > 0.10) & (missing_ratios <= 0.20)).sum():4d} 支 (可接受)")
    print(f"    20-30%: {((missing_ratios > 0.20) & (missing_ratios <= 0.30)).sum():4d} 支 (邊緣)")
    print(f"    >30%:   {(missing_ratios > 0.30).sum():4d} 支 (移除)")

    # 移除缺失過多的股票
    stocks_high_missing = missing_ratios[missing_ratios > config.MAX_MISSING_RATIO].index.tolist()
    df = df.drop(columns=stocks_high_missing)
    print(f"\n  → 移除 {len(stocks_high_missing)} 支股票 (缺失>{config.MAX_MISSING_RATIO*100}%)")
    print(f"  → 保留 {df.shape[1]} 支股票")

    # 2. Forward Fill (假日/暫停交易)
    print("\n【2】填充缺失數據")
    before_fill = df.isnull().sum().sum()
    df = df.ffill()  # 向前填充
    df = df.bfill()  # 向後填充（處理開頭缺失）
    after_fill = df.isnull().sum().sum()
    print(f"  填充前: {before_fill:,} 個缺失值")
    print(f"  填充後: {after_fill:,} 個缺失值")

    # 如果還有缺失，用0填充
    if after_fill > 0:
        df = df.fillna(0)
        print(f"  剩餘缺失用 0 填充")

    # 3. 檢測零方差股票（價格從不變動）
    print("\n【3】檢測零方差股票")
    zero_var_stocks = df.columns[df.std() == 0].tolist()
    if len(zero_var_stocks) > 0:
        df = df.drop(columns=zero_var_stocks)
        print(f"  → 移除 {len(zero_var_stocks)} 支零方差股票")
    else:
        print(f"  ✓ 無零方差股票")

    print(f"\n最終數據: {df.shape[0]} periods × {df.shape[1]} stocks")

    return df, {
        'high_missing': stocks_high_missing,
        'zero_variance': zero_var_stocks
    }

def calculate_returns_with_qc(df_prices, config=Config):
    """計算 returns 並進行質量控制"""
    print("\n" + "="*70)
    print("計算 Returns")
    print("="*70)

    # 計算 returns
    df_returns = df_prices.pct_change()
    df_returns = df_returns.iloc[1:]  # 移除第一行 NaN

    # 處理 inf
    df_returns = df_returns.replace([np.inf, -np.inf], np.nan)

    print(f"\nReturns 統計:")
    print(f"  平均值: {df_returns.mean().mean():.6f}")
    print(f"  中位數: {df_returns.median().median():.6f}")
    print(f"  標準差: {df_returns.std().mean():.6f}")
    print(f"  最小值: {df_returns.min().min():.6f}")
    print(f"  最大值: {df_returns.max().max():.6f}")

    # 檢測極端值
    print(f"\n極端值檢測 (|return| > {config.MAX_EXTREME_RETURN}):")
    extreme_mask = (df_returns.abs() > config.MAX_EXTREME_RETURN)
    num_extremes = extreme_mask.sum().sum()

    if num_extremes > 0:
        print(f"  發現 {num_extremes} 個極端值")
        print(f"  處理: 將極端值設為 NaN 後填充")
        df_returns[extreme_mask] = np.nan
        df_returns = df_returns.fillna(df_returns.median())
    else:
        print(f"  ✓ 無極端值")

    # 填充剩餘 NaN
    df_returns = df_returns.fillna(0)

    return df_returns

# ==================== 報告生成 ====================
def generate_report(df_returns, removed_stocks, failed_tickers, config=Config):
    """生成數據質量報告"""
    report_file = config.OUTPUT_DIR / f"data_quality_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("Russell 3000 數據質量報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write("配置參數:\n")
        f.write(f"  時間範圍: {config.START_DATE} ~ {config.END_DATE}\n")
        f.write(f"  時間間隔: {config.INTERVAL}\n")
        f.write(f"  最大缺失比例: {config.MAX_MISSING_RATIO*100}%\n")
        f.write(f"  最小有效期數: {config.MIN_VALID_PERIODS}\n\n")

        f.write("數據統計:\n")
        f.write(f"  時間點數: {len(df_returns):,}\n")
        f.write(f"  最終股票數: {len(df_returns.columns):,}\n")
        f.write(f"  下載失敗: {len(failed_tickers):,}\n")
        f.write(f"  質量過濾移除: {len(removed_stocks.get('high_missing', [])) + len(removed_stocks.get('zero_variance', [])):,}\n\n")

        f.write("Returns 統計:\n")
        f.write(f"  平均 return: {df_returns.mean().mean():.6f}\n")
        f.write(f"  標準差: {df_returns.std().mean():.6f}\n")
        f.write(f"  最大 return: {df_returns.max().max():.6f}\n")
        f.write(f"  最小 return: {df_returns.min().min():.6f}\n\n")

        if len(removed_stocks.get('high_missing', [])) > 0:
            f.write(f"\n移除股票 - 缺失過多 ({len(removed_stocks['high_missing'])}):\n")
            for stock in removed_stocks['high_missing'][:50]:  # 只列前50個
                f.write(f"  {stock}\n")
            if len(removed_stocks['high_missing']) > 50:
                f.write(f"  ... 還有 {len(removed_stocks['high_missing'])-50} 支\n")

    print(f"\n✓ 報告保存: {report_file}")
    return report_file

# ==================== 主函數 ====================
def main():
    parser = argparse.ArgumentParser(description='抓取 Russell 3000 數據')
    parser.add_argument('--source', choices=['file', 'wikipedia', 'auto'], default='auto',
                        help='Ticker 來源')
    parser.add_argument('--file', type=str, help='自定義 ticker 檔案路徑')
    parser.add_argument('--limit', type=int, help='限制股票數量（測試用）')
    parser.add_argument('--start', type=str, help='起始日期 (YYYY-MM-DD)')
    parser.add_argument('--end', type=str, help='結束日期 (YYYY-MM-DD)')

    args = parser.parse_args()

    # 更新配置
    if args.start:
        Config.START_DATE = args.start
    if args.end:
        Config.END_DATE = args.end

    print("="*70)
    print("Russell 3000 數據抓取腳本")
    print("="*70)
    print(f"\n時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # 創建目錄
    Config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 獲取 tickers
    tickers = get_tickers(source=args.source, custom_file=args.file)

    if len(tickers) == 0:
        print("\n✗ 錯誤: 無法獲取 ticker 列表")
        print("\n建議:")
        print("1. 使用 download_russell3000_list.py 下載列表")
        print("2. 手動下載並用 --file 參數指定")
        return

    # 測試模式：限制數量
    if args.limit:
        tickers = tickers[:args.limit]
        print(f"\n⚠ 測試模式: 只處理前 {args.limit} 支股票")

    # 2. 下載數據
    all_prices, failed_tickers = download_all_data(
        tickers,
        Config.START_DATE,
        Config.END_DATE,
        Config.INTERVAL,
        Config.BATCH_SIZE
    )

    if len(all_prices) == 0:
        print("\n✗ 錯誤: 沒有成功下載任何數據")
        return

    # 3. 質量控制
    df_prices, removed_stocks = quality_control(all_prices, Config)

    # 4. 計算 returns
    df_returns = calculate_returns_with_qc(df_prices, Config)

    # 5. 保存數據
    print("\n" + "="*70)
    print("保存數據")
    print("="*70)

    # Returns
    df_returns.to_csv(Config.OUTPUT_FILE)
    print(f"✓ Returns: {Config.OUTPUT_FILE}")

    # Prices (可選)
    df_prices.to_csv(Config.PRICE_FILE)
    print(f"✓ Prices: {Config.PRICE_FILE}")

    # 6. 生成報告
    report_file = generate_report(df_returns, removed_stocks, failed_tickers, Config)

    # 7. 完成
    print("\n" + "="*70)
    print("完成!")
    print("="*70)
    print(f"\n最終數據集:")
    print(f"  檔案: {Config.OUTPUT_FILE}")
    print(f"  規模: {len(df_returns):,} periods × {len(df_returns.columns):,} stocks")
    print(f"  格式: Hourly returns (與 omega portfolio 相同)")
    print(f"\n時間範圍:")
    print(f"  起始: {df_returns.index[0]}")
    print(f"  結束: {df_returns.index[-1]}")
    print(f"\n質量指標:")
    success_rate = len(all_prices) / len(tickers) * 100
    retention_rate = len(df_returns.columns) / len(all_prices) * 100
    print(f"  下載成功率: {success_rate:.1f}%")
    print(f"  質量保留率: {retention_rate:.1f}%")
    print(f"  整體保留率: {len(df_returns.columns)/len(tickers)*100:.1f}%")

if __name__ == "__main__":
    main()
