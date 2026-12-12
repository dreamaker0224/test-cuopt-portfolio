"""
補充下載 S&P 400 和 S&P 600 股票數據
合併到現有的 russell3000 數據集中
"""

import yfinance as yf
import pandas as pd
import time
import requests
import numpy as np
import os
from datetime import datetime

def get_sp_mid_small_cap():
    """獲取 S&P 400 和 S&P 600 列表"""
    all_tickers = []
    sources = []

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    # S&P 500
    print("\n獲取 S&P 500...")
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        response = requests.get(url, headers=headers, timeout=10)
        from io import StringIO
        table = pd.read_html(StringIO(response.text))[0]
        sp500 = table['Symbol'].tolist()
        all_tickers.extend(sp500)
        sources.append(f"S&P 500: {len(sp500)} 支")
        print(f"  ✓ S&P 500: {len(sp500)} 支")
    except Exception as e:
        print(f"  ✗ S&P 500 失敗: {e}")

    # S&P 400
    print("\n獲取 S&P 400 Mid Cap...")
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_400_companies'
        response = requests.get(url, headers=headers, timeout=10)
        from io import StringIO
        table = pd.read_html(StringIO(response.text))[0]
        # S&P 400 表格可能有不同的列名
        if 'Symbol' in table.columns:
            sp400 = table['Symbol'].tolist()
        elif 'Ticker symbol' in table.columns:
            sp400 = table['Ticker symbol'].tolist()
        else:
            sp400 = table.iloc[:, 0].tolist()  # 假設第一列是 symbol

        all_tickers.extend(sp400)
        sources.append(f"S&P 400 Mid Cap: {len(sp400)} 支")
        print(f"  ✓ S&P 400 Mid Cap: {len(sp400)} 支")
    except Exception as e:
        print(f"  ✗ S&P 400 失敗: {e}")

    # S&P 600
    print("\n獲取 S&P 600 Small Cap...")
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_600_companies'
        response = requests.get(url, headers=headers, timeout=10)
        from io import StringIO
        table = pd.read_html(StringIO(response.text))[0]
        if 'Symbol' in table.columns:
            sp600 = table['Symbol'].tolist()
        elif 'Ticker symbol' in table.columns:
            sp600 = table['Ticker symbol'].tolist()
        else:
            sp600 = table.iloc[:, 0].tolist()

        all_tickers.extend(sp600)
        sources.append(f"S&P 600 Small Cap: {len(sp600)} 支")
        print(f"  ✓ S&P 600 Small Cap: {len(sp600)} 支")
    except Exception as e:
        print(f"  ✗ S&P 600 失敗: {e}")

    # 清理
    all_tickers = [str(t).replace('.', '-').strip().upper()
                   for t in all_tickers if pd.notna(t)]
    all_tickers = sorted(list(set(all_tickers)))

    return all_tickers, sources


def supplement_data():
    """補充下載並合併數據"""

    print("="*70)
    print("S&P 系列數據補充下載")
    print("="*70)
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # 讀取現有數據
    existing_file = "./datasets/russell3000/russell3000_2y_hourly_returns.csv"

    if not os.path.exists(existing_file):
        print(f"✗ 找不到現有數據: {existing_file}")
        return

    print(f"讀取現有數據: {existing_file}")
    existing_df = pd.read_csv(existing_file, index_col=0, parse_dates=True)
    print(f"  現有股票數: {existing_df.shape[1]}")
    print(f"  時間點數: {existing_df.shape[0]}\n")

    existing_tickers = set(existing_df.columns)

    # 獲取 S&P 列表
    all_tickers, sources = get_sp_mid_small_cap()

    print(f"\n總共獲取: {len(all_tickers)} 個 Ticker")
    print(f"來源: {', '.join(sources)}\n")

    # 過濾掉已有的
    new_tickers = [t for t in all_tickers if t not in existing_tickers]
    print(f"排除已有股票後: {len(new_tickers)} 支需要下載\n")

    if len(new_tickers) == 0:
        print("✓ 所有股票都已存在，無需補充")
        return

    # 下載新數據
    print("="*70)
    print(f"開始下載新股票數據")
    print("="*70 + "\n")

    all_closes = []
    failed_tickers = []
    batch_size = 50

    total_batches = (len(new_tickers) + batch_size - 1) // batch_size

    for i in range(0, len(new_tickers), batch_size):
        batch = new_tickers[i : i + batch_size]
        batch_num = i // batch_size + 1

        print(f"批次 {batch_num}/{total_batches} ({i+1}-{min(i+batch_size, len(new_tickers))}):")

        try:
            data = yf.download(
                batch,
                period="730d",
                interval="1h",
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
                            if not close_data.empty and close_data.notna().sum() > 100:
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
                            if close_data.notna().sum() > 100:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                            else:
                                failed_tickers.append(ticker)
                except Exception:
                    failed_tickers.append(ticker)

            print(f"  成功: {success_count}/{len(batch)}")
            print(f"  累計: {len(all_closes)}/{i+len(batch)}\n")

        except Exception as e:
            print(f"  ✗ 批次錯誤: {e}")
            failed_tickers.extend(batch)

        if i + batch_size < len(new_tickers):
            time.sleep(2)

    if len(all_closes) == 0:
        print("✗ 沒有成功下載新數據")
        return

    # 處理新數據
    print("\n" + "="*70)
    print("處理新數據")
    print("="*70 + "\n")

    new_df = pd.concat(all_closes, axis=1)
    new_df.sort_index(inplace=True)
    new_df = new_df.ffill().bfill().dropna()

    print(f"新數據維度: {new_df.shape}")

    # 計算 returns
    new_returns = new_df.pct_change().iloc[1:]

    # 對齊時間索引
    common_index = existing_df.index.intersection(new_returns.index)
    print(f"共同時間點: {len(common_index)}")

    if len(common_index) < 1000:
        print("⚠ 警告: 共同時間點過少，可能時間範圍不匹配")

    # 合併
    print("\n合併數據...")
    existing_aligned = existing_df.loc[common_index]
    new_aligned = new_returns.loc[common_index]

    merged_df = pd.concat([existing_aligned, new_aligned], axis=1)
    merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]

    print(f"合併後維度: {merged_df.shape}")

    # 保存
    output_file = "./datasets/russell3000/russell3000_2y_hourly_returns.csv"
    backup_file = "./datasets/russell3000/russell3000_2y_hourly_returns_backup.csv"

    # 備份舊檔案
    if os.path.exists(output_file):
        import shutil
        shutil.copy(output_file, backup_file)
        print(f"✓ 已備份舊檔案: {backup_file}")

    merged_df.to_csv(output_file)
    print(f"✓ 已保存合併數據: {output_file}")

    # 更新報告
    report_file = f"./datasets/russell3000/russell3000_supplement_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("S&P 系列補充下載報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write("原始數據:\n")
        f.write(f"  股票數: {existing_df.shape[1]}\n")
        f.write(f"  時間點: {existing_df.shape[0]}\n\n")

        f.write("補充來源:\n")
        for source in sources:
            f.write(f"  - {source}\n")
        f.write(f"\n  候選 Ticker: {len(all_tickers)}\n")
        f.write(f"  需下載: {len(new_tickers)}\n")
        f.write(f"  成功: {len(all_closes)}\n")
        f.write(f"  失敗: {len(failed_tickers)}\n\n")

        f.write("最終數據:\n")
        f.write(f"  股票數: {merged_df.shape[1]}\n")
        f.write(f"  時間點: {merged_df.shape[0]}\n")
        f.write(f"  新增: {merged_df.shape[1] - existing_df.shape[1]} 支\n")

    print(f"✓ 報告: {report_file}")

    print("\n" + "="*70)
    print("完成!")
    print("="*70)
    print(f"\n最終結果:")
    print(f"  原有: {existing_df.shape[1]} 支")
    print(f"  新增: {len(all_closes)} 支")
    print(f"  合併後: {merged_df.shape[1]} 支")
    print(f"  達成 2000 目標: {'✓ 是' if merged_df.shape[1] >= 2000 else f'✗ 否 (差 {2000 - merged_df.shape[1]} 支)'}")


if __name__ == "__main__":
    supplement_data()
