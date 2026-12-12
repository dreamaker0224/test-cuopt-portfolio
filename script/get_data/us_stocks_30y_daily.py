"""
大規模美股數據下載器
目標：4,000+ 支股票 × 30 年日資料

策略：
1. Russell 3000 (主體)
2. S&P 系列 (500 + 400 + 600)
3. NASDAQ Composite 前2000名（補充科技股）
4. NYSE 上市公司（補充傳統股）
5. 去重後力求達到 4,000+ 支
"""

import yfinance as yf
import pandas as pd
import time
import requests
import numpy as np
import os
from datetime import datetime
from io import StringIO

def get_comprehensive_ticker_list():
    """
    從多個來源獲取盡可能多的美股 ticker
    目標：4,000+ 支
    """
    all_tickers = []
    sources = []

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    print("="*70)
    print("階段 1：獲取 Ticker 列表")
    print("="*70 + "\n")

    # === 1. Russell 系列 ===
    print("【1】Russell 1000 + 2000")
    try:
        url = 'https://en.wikipedia.org/wiki/Russell_1000_Index'
        response = requests.get(url, headers=headers, timeout=10)
        tables = pd.read_html(StringIO(response.text))
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                r1000 = table[col].tolist()
                all_tickers.extend(r1000)
                sources.append(f"Russell 1000: {len(r1000)}")
                print(f"  ✓ Russell 1000: {len(r1000)} 支")
                break
    except Exception as e:
        print(f"  ✗ Russell 1000: {e}")

    try:
        url = 'https://en.wikipedia.org/wiki/Russell_2000_Index'
        response = requests.get(url, headers=headers, timeout=10)
        tables = pd.read_html(StringIO(response.text))
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                r2000 = table[col].tolist()
                all_tickers.extend(r2000)
                sources.append(f"Russell 2000: {len(r2000)}")
                print(f"  ✓ Russell 2000: {len(r2000)} 支")
                break
    except Exception as e:
        print(f"  ✗ Russell 2000: {e}")

    # === 2. S&P 系列 ===
    print("\n【2】S&P 500 + 400 + 600")
    for name, url in [
        ('S&P 500', 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'),
        ('S&P 400', 'https://en.wikipedia.org/wiki/List_of_S%26P_400_companies'),
        ('S&P 600', 'https://en.wikipedia.org/wiki/List_of_S%26P_600_companies')
    ]:
        try:
            response = requests.get(url, headers=headers, timeout=10)
            table = pd.read_html(StringIO(response.text))[0]
            if 'Symbol' in table.columns:
                tickers = table['Symbol'].tolist()
            elif 'Ticker symbol' in table.columns:
                tickers = table['Ticker symbol'].tolist()
            else:
                tickers = table.iloc[:, 0].tolist()
            all_tickers.extend(tickers)
            sources.append(f"{name}: {len(tickers)}")
            print(f"  ✓ {name}: {len(tickers)} 支")
        except Exception as e:
            print(f"  ✗ {name}: {e}")

    # === 3. NASDAQ 100 ===
    print("\n【3】NASDAQ 100")
    try:
        url = 'https://en.wikipedia.org/wiki/NASDAQ-100'
        response = requests.get(url, headers=headers, timeout=10)
        tables = pd.read_html(StringIO(response.text))
        for table in tables:
            if 'Ticker' in table.columns or 'Symbol' in table.columns:
                col = 'Ticker' if 'Ticker' in table.columns else 'Symbol'
                nasdaq = table[col].tolist()
                all_tickers.extend(nasdaq)
                sources.append(f"NASDAQ 100: {len(nasdaq)}")
                print(f"  ✓ NASDAQ 100: {len(nasdaq)} 支")
                break
    except Exception as e:
        print(f"  ✗ NASDAQ 100: {e}")

    # === 4. Dow Jones ===
    print("\n【4】Dow Jones 30")
    try:
        url = 'https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average'
        response = requests.get(url, headers=headers, timeout=10)
        tables = pd.read_html(StringIO(response.text))
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                dow = table[col].tolist()
                all_tickers.extend(dow)
                sources.append(f"Dow Jones 30: {len(dow)}")
                print(f"  ✓ Dow Jones 30: {len(dow)} 支")
                break
    except Exception as e:
        print(f"  ✗ Dow Jones: {e}")

    # === 5. 補充策略：使用 yfinance screener ===
    # 註：這部分需要額外的 API 或手動列表
    # 如果上述來源不足 4000，建議從預先準備的完整列表讀取

    # 清理和去重
    all_tickers = [str(t).replace('.', '-').strip().upper()
                   for t in all_tickers if pd.notna(t)]
    all_tickers = sorted(list(set(all_tickers)))

    print("\n" + "="*70)
    print(f"Ticker 獲取完成")
    print("="*70)
    print(f"去重前總數: {len(all_tickers) + sum(len(s.split(':')[1].split()[0]) for s in sources if ':' in s)}")
    print(f"去重後總數: {len(all_tickers)}")
    print(f"\n數據來源:")
    for source in sources:
        print(f"  • {source}")

    return all_tickers, sources


def download_large_dataset(
    filename_prefix="us_stocks_30y_daily",
    period="30y",
    interval="1d",
    min_stocks=4000
):
    """
    下載大規模數據集

    Args:
        filename_prefix: 檔案名前綴
        period: 30y（30年）
        interval: 1d（日資料）
        min_stocks: 最少股票數目標
    """

    # 建立目錄
    output_dir = "./datasets/russell3000"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 檔案路徑
    close_file = os.path.join(output_dir, f"{filename_prefix}_close.csv")
    return_file = os.path.join(output_dir, f"{filename_prefix}_returns.csv")
    ticker_file = os.path.join(output_dir, f"{filename_prefix}_tickers.csv")
    report_file = os.path.join(output_dir, f"{filename_prefix}_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")

    print("\n" + "="*70)
    print("大規模美股數據下載器")
    print("="*70)
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"目標: {min_stocks}+ 支股票 × 30年日資料")
    print(f"時間範圍: {period}")
    print(f"時間間隔: {interval}\n")

    # 1. 獲取 ticker 列表
    tickers, sources = get_comprehensive_ticker_list()

    if len(tickers) < min_stocks:
        print(f"\n⚠ 警告: 只獲取到 {len(tickers)} 支，低於目標 {min_stocks}")
        print(f"建議: 從外部來源補充 ticker 列表")
        print(f"仍將繼續下載現有 {len(tickers)} 支股票...")

    # 保存 ticker 列表
    pd.DataFrame({'Ticker': tickers}).to_csv(ticker_file, index=False)
    print(f"\n✓ Ticker 列表已保存: {ticker_file}\n")

    # 2. 批次下載
    print("="*70)
    print(f"階段 2：批次下載數據（{period}, {interval}）")
    print("="*70 + "\n")

    all_closes = []
    failed_tickers = []
    batch_size = 100  # 30年數據量大，增加批次大小提高效率

    total_batches = (len(tickers) + batch_size - 1) // batch_size
    start_time = time.time()

    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        batch_num = i // batch_size + 1

        batch_start = time.time()
        print(f"批次 {batch_num}/{total_batches} ({i+1}-{min(i+batch_size, len(tickers))}):")

        try:
            data = yf.download(
                batch,
                period=period,
                interval=interval,
                group_by='ticker',
                threads=True,
                progress=False
            )

            success_count = 0
            for ticker in batch:
                try:
                    if isinstance(data.columns, pd.MultiIndex):
                        if ticker in data.columns.levels[0]:
                            close_data = data[ticker]['Close']
                            # 30年數據，要求至少50%有效數據
                            if not close_data.empty and close_data.notna().sum() > len(close_data) * 0.5:
                                series = close_data.rename(ticker)
                                all_closes.append(series)
                                success_count += 1
                            else:
                                failed_tickers.append(ticker)
                        else:
                            failed_tickers.append(ticker)
                    elif not data.empty and len(batch) == 1:
                        if 'Close' in data:
                            close_data = data['Close']
                            if close_data.notna().sum() > len(close_data) * 0.5:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                            else:
                                failed_tickers.append(ticker)
                except Exception:
                    failed_tickers.append(ticker)

            batch_time = time.time() - batch_start
            elapsed_time = time.time() - start_time
            avg_time_per_batch = elapsed_time / batch_num
            remaining_batches = total_batches - batch_num
            eta_seconds = avg_time_per_batch * remaining_batches
            eta_minutes = eta_seconds / 60

            print(f"  成功: {success_count}/{len(batch)}")
            print(f"  累計: {len(all_closes)}/{i+len(batch)} ({len(all_closes)/(i+len(batch))*100:.1f}%)")
            print(f"  批次耗時: {batch_time:.1f}秒")
            print(f"  預估剩餘: {eta_minutes:.1f}分鐘\n")

        except Exception as e:
            print(f"  ✗ 批次錯誤: {e}\n")
            failed_tickers.extend(batch)

        # 批次間休息
        if i + batch_size < len(tickers):
            time.sleep(1)

    total_time = time.time() - start_time

    # 3. 處理數據
    print("\n" + "="*70)
    print("階段 3：數據處理")
    print("="*70 + "\n")

    if len(all_closes) == 0:
        print("✗ 錯誤: 沒有成功下載任何數據")
        return

    print("合併數據...")
    final_df = pd.concat(all_closes, axis=1)
    final_df.sort_index(inplace=True)
    print(f"  初始維度: {final_df.shape}")

    # 移除全空行
    final_df.dropna(how='all', inplace=True)
    print(f"  移除空行: {final_df.shape}")

    # 30年數據，放寬存續要求到70%
    threshold = 0.70
    keep_tickers = final_df.columns[final_df.count() >= (len(final_df) * threshold)]
    final_df = final_df[keep_tickers]
    print(f"  存續過濾 (>{threshold*100}%): {final_df.shape}")

    # Forward/Backward fill
    final_df = final_df.ffill().bfill()
    final_df = final_df.dropna()
    print(f"  填補缺失: {final_df.shape}")

    # 4. 計算 Returns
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

    # 5. 保存
    print("\n" + "="*70)
    print("階段 4：保存數據")
    print("="*70 + "\n")

    final_df.to_csv(close_file)
    print(f"✓ 收盤價: {close_file}")
    print(f"  大小: {os.path.getsize(close_file) / 1024**2:.1f} MB")

    returns_df.to_csv(return_file)
    print(f"✓ Returns: {return_file}")
    print(f"  大小: {os.path.getsize(return_file) / 1024**2:.1f} MB")

    # 6. 生成報告
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("大規模美股數據下載報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write("配置:\n")
        f.write(f"  時間範圍: {period}\n")
        f.write(f"  時間間隔: {interval}\n")
        f.write(f"  目標股票數: {min_stocks}\n\n")

        f.write("數據來源:\n")
        for source in sources:
            f.write(f"  • {source}\n")
        f.write(f"\n  初始 Ticker: {len(tickers)}\n\n")

        f.write("下載結果:\n")
        f.write(f"  成功: {len(all_closes)}\n")
        f.write(f"  失敗: {len(failed_tickers)}\n")
        f.write(f"  成功率: {len(all_closes)/len(tickers)*100:.1f}%\n")
        f.write(f"  總耗時: {total_time/60:.1f} 分鐘\n\n")

        f.write("最終數據:\n")
        f.write(f"  收盤價: {final_df.shape}\n")
        f.write(f"  Returns: {returns_df.shape}\n")
        f.write(f"  時間範圍: {returns_df.index[0]} ~ {returns_df.index[-1]}\n\n")

        f.write("Returns 統計:\n")
        f.write(f"  平均值: {returns_df.mean().mean():.6f}\n")
        f.write(f"  標準差: {returns_df.std().mean():.6f}\n")
        f.write(f"  最小值: {returns_df.min().min():.6f}\n")
        f.write(f"  最大值: {returns_df.max().max():.6f}\n\n")

        if len(failed_tickers) <= 100:
            f.write(f"失敗 Ticker ({len(failed_tickers)}):\n")
            for ticker in failed_tickers:
                f.write(f"  {ticker}\n")

    print(f"✓ 報告: {report_file}")

    # 7. 總結
    print("\n" + "="*70)
    print("完成!")
    print("="*70 + "\n")

    print(f"數據集組成:")
    for source in sources:
        print(f"  • {source}")

    print(f"\n最終結果:")
    print(f"  初始 Ticker: {len(tickers)}")
    print(f"  成功下載: {len(all_closes)}")
    print(f"  最終保留: {final_df.shape[1]} 支股票")
    print(f"  時間點數: {returns_df.shape[0]}")
    print(f"  總耗時: {total_time/60:.1f} 分鐘")
    print(f"  達成目標: {'✓ 是' if final_df.shape[1] >= min_stocks else f'✗ 否 (差 {min_stocks - final_df.shape[1]} 支)'}")

    print(f"\n檔案位置: {output_dir}")
    print(f"  • {os.path.basename(close_file)} ({os.path.getsize(close_file)/1024**2:.1f} MB)")
    print(f"  • {os.path.basename(return_file)} ({os.path.getsize(return_file)/1024**2:.1f} MB)")


if __name__ == "__main__":
    # 下載 30年日資料，目標4000+支股票
    download_large_dataset(
        filename_prefix="us_stocks_30y_daily",
        period="30y",
        interval="1d",
        min_stocks=4000
    )
