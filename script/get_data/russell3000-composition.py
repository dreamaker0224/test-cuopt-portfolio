"""
Multi-Index Stock Data Downloader
目標：抓取至少 2000 支美股數據（Russell 3000 代理）

數據來源策略：
1. Russell 1000 + Russell 2000 (Wikipedia) - 主要來源
2. 如果失敗：S&P 500 + S&P 400 (Mid Cap) + S&P 600 (Small Cap)
3. 補充：NASDAQ 100, Dow Jones 30
"""

import yfinance as yf
import pandas as pd
import time
import requests
import numpy as np
import os
from datetime import datetime

def get_ticker_lists():
    """
    從多個來源獲取股票列表
    返回：(tickers, source_description)
    """
    all_tickers = []
    sources = []

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    # === 策略 1: Russell 1000 + Russell 2000 ===
    print("\n【策略 1】嘗試獲取 Russell 1000 + Russell 2000...")

    # Russell 1000
    try:
        url = 'https://en.wikipedia.org/wiki/Russell_1000_Index'
        response = requests.get(url, headers=headers, timeout=10)
        tables = pd.read_html(response.text)
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                r1000 = table[col].tolist()
                all_tickers.extend(r1000)
                sources.append(f"Russell 1000: {len(r1000)} 支")
                print(f"  ✓ Russell 1000: {len(r1000)} 支")
                break
    except Exception as e:
        print(f"  ✗ Russell 1000 失敗: {e}")

    # Russell 2000
    try:
        url = 'https://en.wikipedia.org/wiki/Russell_2000_Index'
        response = requests.get(url, headers=headers, timeout=10)
        tables = pd.read_html(response.text)
        initial_count = len(all_tickers)
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                r2000 = table[col].tolist()
                all_tickers.extend(r2000)
                sources.append(f"Russell 2000: {len(r2000)} 支")
                print(f"  ✓ Russell 2000: {len(r2000)} 支")
                break
    except Exception as e:
        print(f"  ✗ Russell 2000 失敗: {e}")

    # === 策略 2: S&P 系列指數 ===
    if len(all_tickers) < 500:
        print("\n【策略 2】Russell 數據不足，使用 S&P 系列指數...")

        # S&P 500
        try:
            url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
            response = requests.get(url, headers=headers, timeout=10)
            table = pd.read_html(response.text)[0]
            sp500 = table['Symbol'].tolist()
            all_tickers.extend(sp500)
            sources.append(f"S&P 500: {len(sp500)} 支")
            print(f"  ✓ S&P 500: {len(sp500)} 支")
        except Exception as e:
            print(f"  ✗ S&P 500 失敗: {e}")

        # S&P 400 (Mid Cap)
        try:
            url = 'https://en.wikipedia.org/wiki/List_of_S%26P_400_companies'
            response = requests.get(url, headers=headers, timeout=10)
            table = pd.read_html(response.text)[0]
            sp400 = table['Symbol'].tolist()
            all_tickers.extend(sp400)
            sources.append(f"S&P 400 Mid Cap: {len(sp400)} 支")
            print(f"  ✓ S&P 400 Mid Cap: {len(sp400)} 支")
        except Exception as e:
            print(f"  ✗ S&P 400 失敗: {e}")

        # S&P 600 (Small Cap)
        try:
            url = 'https://en.wikipedia.org/wiki/List_of_S%26P_600_companies'
            response = requests.get(url, headers=headers, timeout=10)
            table = pd.read_html(response.text)[0]
            sp600 = table['Symbol'].tolist()
            all_tickers.extend(sp600)
            sources.append(f"S&P 600 Small Cap: {len(sp600)} 支")
            print(f"  ✓ S&P 600 Small Cap: {len(sp600)} 支")
        except Exception as e:
            print(f"  ✗ S&P 600 失敗: {e}")

    # === 策略 3: 補充其他指數 ===
    if len(all_tickers) < 1500:
        print("\n【策略 3】補充 NASDAQ 100 和 Dow Jones...")

        # NASDAQ 100
        try:
            url = 'https://en.wikipedia.org/wiki/NASDAQ-100'
            response = requests.get(url, headers=headers, timeout=10)
            tables = pd.read_html(response.text)
            for table in tables:
                if 'Ticker' in table.columns or 'Symbol' in table.columns:
                    col = 'Ticker' if 'Ticker' in table.columns else 'Symbol'
                    nasdaq100 = table[col].tolist()
                    all_tickers.extend(nasdaq100)
                    sources.append(f"NASDAQ 100: {len(nasdaq100)} 支")
                    print(f"  ✓ NASDAQ 100: {len(nasdaq100)} 支")
                    break
        except Exception as e:
            print(f"  ✗ NASDAQ 100 失敗: {e}")

        # Dow Jones
        try:
            url = 'https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average'
            response = requests.get(url, headers=headers, timeout=10)
            tables = pd.read_html(response.text)
            for table in tables:
                if 'Symbol' in table.columns or 'Ticker' in table.columns:
                    col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                    dow30 = table[col].tolist()
                    all_tickers.extend(dow30)
                    sources.append(f"Dow Jones 30: {len(dow30)} 支")
                    print(f"  ✓ Dow Jones 30: {len(dow30)} 支")
                    break
        except Exception as e:
            print(f"  ✗ Dow Jones 失敗: {e}")

    # 清理和去重
    all_tickers = [str(t).replace('.', '-').strip().upper()
                   for t in all_tickers if pd.notna(t)]
    all_tickers = sorted(list(set(all_tickers)))

    return all_tickers, sources


def download_multi_index_data(filename_prefix="russell3000_2y_hourly",
                               period="730d",
                               interval="1h",
                               min_stocks=2000):
    """
    下載多指數股票數據

    Args:
        filename_prefix: 檔案名前綴
        period: 時間範圍 (730d = 2年)
        interval: 時間間隔 (1h = 小時)
        min_stocks: 最少股票數目標
    """

    # 建立目標資料夾
    output_dir = "./datasets/russell3000"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"✓ 已建立資料夾: {output_dir}")

    # 定義完整路徑
    close_file = os.path.join(output_dir, f"{filename_prefix}_close.csv")
    return_file = os.path.join(output_dir, f"{filename_prefix}_returns.csv")
    ticker_file = os.path.join(output_dir, f"{filename_prefix}_tickers.csv")
    report_file = os.path.join(output_dir, f"{filename_prefix}_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")

    print("="*70)
    print("Multi-Index 股票數據下載器")
    print("="*70)
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"目標: 至少 {min_stocks} 支股票")
    print(f"時間範圍: {period}")
    print(f"時間間隔: {interval}\n")

    # 1. 取得股票清單
    tickers, sources = get_ticker_lists()

    if len(tickers) == 0:
        print("\n✗ 錯誤: 無法獲取任何股票列表")
        return

    print(f"\n{'='*70}")
    print(f"股票列表獲取完成")
    print(f"{'='*70}")
    print(f"初始股票數: {len(tickers)}")
    print(f"數據來源: {', '.join(sources)}\n")

    # 保存 ticker 列表
    pd.DataFrame({'Ticker': tickers}).to_csv(ticker_file, index=False)
    print(f"✓ Ticker 列表已保存: {ticker_file}\n")

    # 2. 批次下載數據
    all_closes = []
    batch_size = 50  # 每批 50 支
    failed_tickers = []

    print(f"{'='*70}")
    print(f"開始下載數據 ({period}, {interval})")
    print(f"{'='*70}\n")

    total_batches = (len(tickers) + batch_size - 1) // batch_size

    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        batch_num = i // batch_size + 1

        print(f"批次 {batch_num}/{total_batches} ({i+1}-{min(i+batch_size, len(tickers))}):")
        print(f"  範圍: {batch[0]} 到 {batch[-1]}...")

        try:
            # 使用 yfinance 批次下載
            data = yf.download(
                batch,
                period=period,
                interval=interval,
                group_by='ticker',
                threads=True,
                progress=False
            )

            # 提取每支股票的 Close 價格
            success_count = 0
            for ticker in batch:
                try:
                    if isinstance(data.columns, pd.MultiIndex):
                        if ticker in data.columns.levels[0]:
                            close_data = data[ticker]['Close']
                            if not close_data.empty and close_data.notna().sum() > 100:
                                series = close_data.rename(ticker)
                                all_closes.append(series)
                                success_count += 1
                            else:
                                failed_tickers.append(ticker)
                        else:
                            failed_tickers.append(ticker)
                    elif not data.empty and len(batch) == 1:
                        # 單支股票情況
                        if 'Close' in data:
                            close_data = data['Close']
                            if close_data.notna().sum() > 100:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                            else:
                                failed_tickers.append(ticker)
                except Exception as e:
                    failed_tickers.append(ticker)

            print(f"  成功: {success_count}/{len(batch)}")
            print(f"  累計: {len(all_closes)}/{i+len(batch)} ({len(all_closes)/(i+len(batch))*100:.1f}%)\n")

        except Exception as e:
            print(f"  ✗ 批次錯誤: {e}")
            failed_tickers.extend(batch)

        # 批次間休息
        if i + batch_size < len(tickers):
            time.sleep(2)

    # 3. 合併與清理數據
    print(f"{'='*70}")
    print("數據處理")
    print(f"{'='*70}\n")

    if len(all_closes) == 0:
        print("✗ 錯誤: 沒有成功下載任何數據")
        return

    print("合併數據...")
    final_df = pd.concat(all_closes, axis=1)
    final_df.sort_index(inplace=True)
    print(f"  初始維度: {final_df.shape}")

    # 移除全空行
    final_df.dropna(how='all', inplace=True)
    print(f"  移除空行後: {final_df.shape}")

    # 存續過濾：只保留有 80% 以上資料的股票
    threshold = 0.80
    keep_tickers = final_df.columns[final_df.count() >= (len(final_df) * threshold)]
    final_df = final_df[keep_tickers]
    print(f"  存續過濾 (>{threshold*100}% 數據): {final_df.shape}")

    # Forward fill 填補缺失值
    final_df = final_df.ffill()
    # Backward fill 處理開頭缺失
    final_df = final_df.bfill()
    # 移除仍有缺失的行
    final_df = final_df.dropna()
    print(f"  填補缺失後: {final_df.shape}")

    # 4. 計算收益率 (使用百分比 returns，與 omega portfolio 一致)
    print("\n計算 Returns...")
    returns_df = final_df.pct_change()
    returns_df.dropna(inplace=True)
    print(f"  Returns 維度: {returns_df.shape}")

    # 統計
    print(f"\n  Returns 統計:")
    print(f"    平均值: {returns_df.mean().mean():.6f}")
    print(f"    標準差: {returns_df.std().mean():.6f}")
    print(f"    最小值: {returns_df.min().min():.6f}")
    print(f"    最大值: {returns_df.max().max():.6f}")

    # 5. 儲存檔案
    print(f"\n{'='*70}")
    print("保存數據")
    print(f"{'='*70}\n")

    final_df.to_csv(close_file)
    print(f"✓ 收盤價: {close_file}")

    returns_df.to_csv(return_file)
    print(f"✓ Returns: {return_file}")

    # 6. 生成報告
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("Multi-Index 股票數據下載報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write("配置參數:\n")
        f.write(f"  時間範圍: {period}\n")
        f.write(f"  時間間隔: {interval}\n")
        f.write(f"  目標股票數: {min_stocks}\n\n")

        f.write("數據來源:\n")
        for source in sources:
            f.write(f"  - {source}\n")
        f.write(f"\n  初始 Ticker 總數: {len(tickers)}\n\n")

        f.write("下載結果:\n")
        f.write(f"  成功下載: {len(all_closes)}\n")
        f.write(f"  下載失敗: {len(failed_tickers)}\n")
        f.write(f"  成功率: {len(all_closes)/len(tickers)*100:.1f}%\n\n")

        f.write("最終數據:\n")
        f.write(f"  收盤價維度: {final_df.shape}\n")
        f.write(f"  Returns 維度: {returns_df.shape}\n")
        f.write(f"  時間範圍: {returns_df.index[0]} ~ {returns_df.index[-1]}\n\n")

        f.write("Returns 統計:\n")
        f.write(f"  平均值: {returns_df.mean().mean():.6f}\n")
        f.write(f"  標準差: {returns_df.std().mean():.6f}\n")
        f.write(f"  最小值: {returns_df.min().min():.6f}\n")
        f.write(f"  最大值: {returns_df.max().max():.6f}\n\n")

        if len(failed_tickers) > 0 and len(failed_tickers) <= 100:
            f.write(f"失敗的 Ticker ({len(failed_tickers)}):\n")
            for ticker in failed_tickers:
                f.write(f"  {ticker}\n")
        elif len(failed_tickers) > 100:
            f.write(f"失敗的 Ticker: {len(failed_tickers)} 支 (過多，未列出)\n")

    print(f"✓ 報告: {report_file}")

    # 7. 最終總結
    print(f"\n{'='*70}")
    print("完成!")
    print(f"{'='*70}\n")

    print(f"數據集組成:")
    for source in sources:
        print(f"  • {source}")

    print(f"\n最終結果:")
    print(f"  初始 Ticker: {len(tickers)}")
    print(f"  成功下載: {len(all_closes)}")
    print(f"  最終保留: {final_df.shape[1]} 支股票")
    print(f"  時間點數: {returns_df.shape[0]}")
    print(f"  達成目標: {'✓ 是' if final_df.shape[1] >= min_stocks else f'✗ 否 (差 {min_stocks - final_df.shape[1]} 支)'}")

    print(f"\n檔案位置: {output_dir}")
    print(f"  - {os.path.basename(close_file)}")
    print(f"  - {os.path.basename(return_file)}")
    print(f"  - {os.path.basename(ticker_file)}")
    print(f"  - {os.path.basename(report_file)}")

    print(f"\n數據與 omega portfolio 格式一致，可直接用於優化")


if __name__ == "__main__":
    # 下載 2 年 hourly 數據（與原始 sp500 數據一致）
    # Yahoo Finance hourly 數據限制 730 天
    download_multi_index_data(
        filename_prefix="russell3000_2y_hourly",
        period="730d",
        interval="1h",
        min_stocks=2000
    )
