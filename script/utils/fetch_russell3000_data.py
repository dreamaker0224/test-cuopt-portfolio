"""
Russell 3000 數據抓取腳本
參考 omega portfolio dataset 格式，使用 yfinance 下載 hourly returns 數據

處理策略：
1. 假日/暫停交易：用前向填充 (forward fill) 最後收盤價
2. 下市/未上市：移除該股票
3. 長期缺失數據：若缺失比例超過閾值則移除
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import time
from pathlib import Path

warnings.filterwarnings('ignore')

# ==================== 配置參數 ====================
START_DATE = "2023-04-04"  # 參考原始數據起始日期
END_DATE = "2025-04-04"    # 2年數據
INTERVAL = "1h"            # 小時級數據
MAX_MISSING_RATIO = 0.3    # 最大缺失比例（30%以上就移除該股票）
OUTPUT_DIR = Path("datasets/russell3000")
OUTPUT_FILE = OUTPUT_DIR / "russell3000_2y_hourly_returns.csv"

# ==================== 獲取 Russell 3000 成分股 ====================
def get_russell3000_tickers():
    """
    獲取 Russell 3000 成分股列表

    方法1: 從維基百科爬取（可能不完整）
    方法2: 從預定義列表讀取
    方法3: 使用 iShares IWV ETF 的持股作為代理
    """
    print("正在獲取 Russell 3000 成分股列表...")

    # 方法3: 使用 iShares Russell 3000 ETF (IWV) 作為代理
    # 註: 實際使用時可能需要手動下載成分股列表
    # 這裡提供一個簡化版本，使用 Russell 1000 + Russell 2000

    try:
        # 嘗試從 Wikipedia 獲取 Russell 1000
        url_r1000 = "https://en.wikipedia.org/wiki/Russell_1000_Index"
        tables = pd.read_html(url_r1000)
        russell1000 = []
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                russell1000.extend(table[col].tolist())
                break

        print(f"✓ 從 Wikipedia 獲取 Russell 1000: {len(russell1000)} 支股票")
    except Exception as e:
        print(f"✗ 無法從 Wikipedia 獲取 Russell 1000: {e}")
        russell1000 = []

    try:
        # 嘗試從 Wikipedia 獲取 Russell 2000
        url_r2000 = "https://en.wikipedia.org/wiki/Russell_2000_Index"
        tables = pd.read_html(url_r2000)
        russell2000 = []
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                russell2000.extend(table[col].tolist())
                break

        print(f"✓ 從 Wikipedia 獲取 Russell 2000: {len(russell2000)} 支股票")
    except Exception as e:
        print(f"✗ 無法從 Wikipedia 獲取 Russell 2000: {e}")
        russell2000 = []

    # 合併並去重
    all_tickers = list(set(russell1000 + russell2000))

    # 如果上述方法失敗，使用備選方案
    if len(all_tickers) < 100:
        print("⚠ Wikipedia 方法失敗，使用替代方案...")
        print("建議手動下載 Russell 3000 成分股列表")
        print("可從以下來源獲取：")
        print("1. https://www.ishares.com/us/products/239714/ishares-russell-3000-etf")
        print("2. https://www.ftserussell.com/products/indices/russell-us")

        # 返回 S&P 500 作為示範（實際應該使用完整 Russell 3000 列表）
        print("\n目前使用 S&P 500 作為示範...")
        sp500 = pd.read_html('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies')[0]
        all_tickers = sp500['Symbol'].tolist()

    # 清理 ticker 符號
    all_tickers = [t.replace('.', '-').strip() for t in all_tickers if isinstance(t, str)]
    all_tickers = sorted(list(set(all_tickers)))

    print(f"\n總共獲取 {len(all_tickers)} 支股票代碼")
    return all_tickers

# ==================== 下載數據 ====================
def download_stock_data(ticker, start_date, end_date, interval="1h", max_retries=3):
    """
    下載單支股票的數據，帶重試機制
    """
    for attempt in range(max_retries):
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(start=start_date, end=end_date, interval=interval)

            if df.empty:
                return None

            # 只保留 Close 價格
            return df['Close']

        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(1)  # 等待1秒後重試
                continue
            else:
                print(f"  ✗ {ticker}: {str(e)[:50]}")
                return None

    return None

def download_all_data(tickers, start_date, end_date, interval="1h"):
    """
    批量下載所有股票數據
    """
    print(f"\n開始下載數據: {start_date} 到 {end_date}, 間隔: {interval}")
    print(f"總共 {len(tickers)} 支股票\n")

    all_prices = {}
    failed_tickers = []

    for i, ticker in enumerate(tickers, 1):
        if i % 50 == 0:
            print(f"進度: {i}/{len(tickers)} ({i/len(tickers)*100:.1f}%)")

        prices = download_stock_data(ticker, start_date, end_date, interval)

        if prices is not None and len(prices) > 0:
            all_prices[ticker] = prices
        else:
            failed_tickers.append(ticker)

    print(f"\n下載完成:")
    print(f"  ✓ 成功: {len(all_prices)} 支")
    print(f"  ✗ 失敗: {len(failed_tickers)} 支")

    if len(failed_tickers) > 0 and len(failed_tickers) <= 20:
        print(f"\n失敗的股票: {', '.join(failed_tickers)}")

    return all_prices, failed_tickers

# ==================== 數據處理 ====================
def process_missing_data(df_prices, max_missing_ratio=0.3):
    """
    處理缺失數據：
    1. Forward fill: 假日/暫停交易用最後收盤價填充
    2. 移除缺失過多的股票
    """
    print("\n處理缺失數據...")

    # 轉換為 DataFrame
    df = pd.DataFrame(df_prices)

    print(f"原始數據: {df.shape[0]} 個時間點, {df.shape[1]} 支股票")

    # 1. 計算每支股票的缺失比例
    missing_ratios = df.isnull().sum() / len(df)
    stocks_to_remove = missing_ratios[missing_ratios > max_missing_ratio].index.tolist()

    print(f"\n缺失數據分析:")
    print(f"  - 缺失比例 0-10%: {(missing_ratios <= 0.1).sum()} 支")
    print(f"  - 缺失比例 10-20%: {((missing_ratios > 0.1) & (missing_ratios <= 0.2)).sum()} 支")
    print(f"  - 缺失比例 20-30%: {((missing_ratios > 0.2) & (missing_ratios <= 0.3)).sum()} 支")
    print(f"  - 缺失比例 >30% (將移除): {len(stocks_to_remove)} 支")

    # 2. 移除缺失過多的股票
    df = df.drop(columns=stocks_to_remove)
    print(f"\n移除後: {df.shape[1]} 支股票保留")

    # 3. Forward fill - 用最後一個有效價格填充（處理假日/暫停交易）
    df_filled = df.ffill()

    # 4. 如果開頭有缺失（股票尚未上市），用 backward fill
    df_filled = df_filled.bfill()

    # 5. 檢查是否還有缺失
    remaining_missing = df_filled.isnull().sum().sum()
    if remaining_missing > 0:
        print(f"\n⚠ 警告: 仍有 {remaining_missing} 個缺失值")
        # 最後用列均值填充
        df_filled = df_filled.fillna(df_filled.mean())

    print(f"✓ 缺失數據處理完成")

    return df_filled, stocks_to_remove

def calculate_returns(df_prices):
    """
    計算 hourly returns
    """
    print("\n計算 Hourly Returns...")

    # Returns = (P_t - P_{t-1}) / P_{t-1}
    df_returns = df_prices.pct_change()

    # 移除第一行（NaN）
    df_returns = df_returns.iloc[1:]

    # 將 inf 和 -inf 替換為 NaN，然後填充為 0
    df_returns = df_returns.replace([np.inf, -np.inf], np.nan)
    df_returns = df_returns.fillna(0)

    print(f"✓ Returns 計算完成: {df_returns.shape}")
    print(f"  - 時間範圍: {df_returns.index[0]} 到 {df_returns.index[-1]}")
    print(f"  - 統計:")
    print(f"    平均 return: {df_returns.mean().mean():.6f}")
    print(f"    標準差: {df_returns.std().mean():.6f}")
    print(f"    最大 return: {df_returns.max().max():.6f}")
    print(f"    最小 return: {df_returns.min().min():.6f}")

    return df_returns

# ==================== 主函數 ====================
def main():
    print("="*70)
    print("Russell 3000 數據抓取腳本")
    print("="*70)

    # 創建輸出目錄
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 獲取成分股列表
    tickers = get_russell3000_tickers()

    # 可選：限制股票數量以加快測試
    # tickers = tickers[:100]  # 測試用：只下載前100支

    # 2. 下載數據
    all_prices, failed_tickers = download_all_data(
        tickers,
        START_DATE,
        END_DATE,
        INTERVAL
    )

    if len(all_prices) == 0:
        print("\n✗ 錯誤: 沒有成功下載任何數據")
        return

    # 3. 處理缺失數據
    df_prices, removed_stocks = process_missing_data(
        all_prices,
        MAX_MISSING_RATIO
    )

    # 4. 計算 returns
    df_returns = calculate_returns(df_prices)

    # 5. 保存結果
    print(f"\n保存數據到 {OUTPUT_FILE}...")
    df_returns.to_csv(OUTPUT_FILE)
    print("✓ 保存完成")

    # 6. 生成報告
    report_file = OUTPUT_DIR / "data_quality_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("Russell 3000 數據質量報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write(f"數據範圍:\n")
        f.write(f"  起始日期: {START_DATE}\n")
        f.write(f"  結束日期: {END_DATE}\n")
        f.write(f"  時間間隔: {INTERVAL}\n")
        f.write(f"  總時間點: {len(df_returns)}\n\n")

        f.write(f"股票統計:\n")
        f.write(f"  初始股票數: {len(tickers)}\n")
        f.write(f"  下載成功: {len(all_prices)}\n")
        f.write(f"  下載失敗: {len(failed_tickers)}\n")
        f.write(f"  缺失過多被移除: {len(removed_stocks)}\n")
        f.write(f"  最終保留: {len(df_returns.columns)}\n\n")

        f.write(f"Returns 統計:\n")
        f.write(f"  平均 return: {df_returns.mean().mean():.6f}\n")
        f.write(f"  標準差: {df_returns.std().mean():.6f}\n")
        f.write(f"  最大 return: {df_returns.max().max():.6f}\n")
        f.write(f"  最小 return: {df_returns.min().min():.6f}\n\n")

        if len(removed_stocks) > 0:
            f.write(f"被移除的股票 (缺失>{MAX_MISSING_RATIO*100}%):\n")
            for stock in removed_stocks:
                f.write(f"  - {stock}\n")

    print(f"✓ 報告保存到 {report_file}")

    print("\n" + "="*70)
    print("完成!")
    print("="*70)
    print(f"\n最終數據集:")
    print(f"  - 檔案: {OUTPUT_FILE}")
    print(f"  - 規模: {len(df_returns)} periods × {len(df_returns.columns)} stocks")
    print(f"  - 格式: 與 omega portfolio dataset 相同 (hourly returns)")

if __name__ == "__main__":
    main()
