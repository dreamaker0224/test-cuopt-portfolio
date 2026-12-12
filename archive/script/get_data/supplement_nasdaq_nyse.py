"""
補充股票列表 - 從 NASDAQ 和 NYSE 交易所獲取所有上市公司
目標：補充到 4,000+ 支股票
"""

import yfinance as yf
import pandas as pd
import time
import requests
import numpy as np
import os
from datetime import datetime
from io import StringIO

def get_nasdaq_nyse_tickers():
    """
    獲取 NASDAQ 和 NYSE 所有上市公司
    使用 FTP 數據或 API
    """
    all_tickers = []
    sources = []

    print("="*70)
    print("獲取交易所完整上市公司列表")
    print("="*70 + "\n")

    # 方法 1: 使用 NASDAQ 官方 FTP
    # ftp://ftp.nasdaqtrader.com/SymbolDirectory/
    # 這裡使用 HTTP 鏡像

    print("【1】NASDAQ 上市公司")
    try:
        # NASDAQ 官方符號目錄
        url = "ftp://ftp.nasdaqtrader.com/SymbolDirectory/nasdaqlisted.txt"
        # 備用 HTTP
        nasdaq_df = pd.read_csv(
            "http://www.nasdaqtrader.com/dynamic/SymFTPClient/SymFTPClient.aspx?id=nasdaqlisted",
            sep='|'
        )
        # 移除尾部分隔符行
        nasdaq_df = nasdaq_df[nasdaq_df['Symbol'] != 'Symbol']
        nasdaq_tickers = nasdaq_df['Symbol'].tolist()
        # 清理特殊字符
        nasdaq_tickers = [t.strip() for t in nasdaq_tickers if isinstance(t, str) and len(t) <= 5]
        all_tickers.extend(nasdaq_tickers)
        sources.append(f"NASDAQ: {len(nasdaq_tickers)}")
        print(f"  ✓ NASDAQ: {len(nasdaq_tickers)} 支")
    except Exception as e:
        print(f"  ✗ NASDAQ: {e}")
        print("  嘗試備用方法...")
        # 備用: 從預定義範圍生成
        nasdaq_tickers = []

    print("\n【2】NYSE/AMEX 上市公司")
    try:
        # NYSE 和 AMEX 列表
        other_df = pd.read_csv(
            "http://www.nasdaqtrader.com/dynamic/SymFTPClient/SymFTPClient.aspx?id=otherlisted",
            sep='|'
        )
        other_df = other_df[other_df['ACT Symbol'] != 'ACT Symbol']
        other_tickers = other_df['ACT Symbol'].tolist()
        other_tickers = [t.strip() for t in other_tickers if isinstance(t, str) and len(t) <= 5]
        all_tickers.extend(other_tickers)
        sources.append(f"NYSE/AMEX: {len(other_tickers)}")
        print(f"  ✓ NYSE/AMEX: {len(other_tickers)} 支")
    except Exception as e:
        print(f"  ✗ NYSE/AMEX: {e}")

    # 清理
    all_tickers = [t.upper().strip() for t in all_tickers if isinstance(t, str)]
    all_tickers = sorted(list(set(all_tickers)))

    print(f"\n總計: {len(all_tickers)} 支（去重後）")
    return all_tickers, sources


def supplement_download():
    """補充下載股票數據"""

    print("="*70)
    print("補充下載 - NASDAQ/NYSE 完整列表")
    print("="*70)
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # 1. 讀取已有數據
    existing_file = "./datasets/russell3000/us_stocks_30y_daily_returns.csv"

    if not os.path.exists(existing_file):
        print(f"✗ 找不到現有數據: {existing_file}")
        return

    print(f"讀取現有數據...")
    existing_df = pd.read_csv(existing_file, index_col=0, parse_dates=True)
    existing_tickers = set(existing_df.columns)
    print(f"  現有股票數: {len(existing_tickers)}")
    print(f"  時間點數: {len(existing_df)}\n")

    # 2. 獲取交易所完整列表
    all_tickers, sources = get_nasdaq_nyse_tickers()

    if len(all_tickers) == 0:
        print("\n✗ 無法獲取交易所列表")
        return

    # 3. 過濾已有股票
    new_tickers = [t for t in all_tickers if t not in existing_tickers]
    print(f"\n排除已有股票:")
    print(f"  總 ticker: {len(all_tickers)}")
    print(f"  已有: {len(existing_tickers)}")
    print(f"  需補充: {len(new_tickers)}\n")

    if len(new_tickers) == 0:
        print("✓ 所有股票都已存在")
        return

    # 計算需要多少才能達到 4000
    target_total = 4000
    target_new = target_total - len(existing_tickers)
    print(f"目標: 補充 {target_new} 支以達到 {target_total} 支總數")

    if len(new_tickers) < target_new:
        print(f"⚠ 可用 ticker 不足: 只有 {len(new_tickers)} 支\n")
    else:
        # 限制下載數量
        new_tickers = new_tickers[:target_new]
        print(f"限制補充數量為 {target_new} 支\n")

    # 4. 批次下載
    print("="*70)
    print(f"開始補充下載（30y, 1d）")
    print("="*70 + "\n")

    all_closes = []
    failed_tickers = []
    batch_size = 100

    total_batches = (len(new_tickers) + batch_size - 1) // batch_size
    start_time = time.time()

    for i in range(0, len(new_tickers), batch_size):
        batch = new_tickers[i : i + batch_size]
        batch_num = i // batch_size + 1

        batch_start = time.time()
        print(f"批次 {batch_num}/{total_batches} ({i+1}-{min(i+batch_size, len(new_tickers))}):")

        try:
            data = yf.download(
                batch,
                period="30y",
                interval="1d",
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
                            # 30年數據，要求至少50%有效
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
            avg_time = elapsed_time / batch_num
            eta_min = avg_time * (total_batches - batch_num) / 60

            print(f"  成功: {success_count}/{len(batch)}")
            print(f"  累計: {len(all_closes)}/{i+len(batch)}")
            print(f"  預估剩餘: {eta_min:.1f}分鐘\n")

        except Exception as e:
            print(f"  ✗ 批次錯誤: {e}\n")
            failed_tickers.extend(batch)

        if i + batch_size < len(new_tickers):
            time.sleep(1)

    total_time = time.time() - start_time

    # 5. 處理並合併
    if len(all_closes) == 0:
        print("✗ 沒有成功下載新數據")
        return

    print("\n" + "="*70)
    print("處理並合併數據")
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

    existing_aligned = existing_df.loc[common_index]
    new_aligned = new_returns.loc[common_index]

    # 合併
    merged_df = pd.concat([existing_aligned, new_aligned], axis=1)
    merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]

    print(f"合併後維度: {merged_df.shape}")

    # 6. 保存
    output_file = "./datasets/russell3000/us_stocks_30y_daily_returns.csv"
    backup_file = "./datasets/russell3000/us_stocks_30y_daily_returns_backup.csv"

    if os.path.exists(output_file):
        import shutil
        shutil.copy(output_file, backup_file)
        print(f"✓ 已備份: {backup_file}")

    merged_df.to_csv(output_file)
    print(f"✓ 已保存: {output_file}")
    print(f"  大小: {os.path.getsize(output_file)/1024**2:.1f} MB")

    # 7. 報告
    report_file = f"./datasets/russell3000/us_stocks_30y_supplement_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("30年日資料補充下載報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write("補充來源:\n")
        for source in sources:
            f.write(f"  • {source}\n")
        f.write(f"\n  候選: {len(all_tickers)}\n")
        f.write(f"  需補充: {len(new_tickers)}\n")
        f.write(f"  成功: {len(all_closes)}\n")
        f.write(f"  失敗: {len(failed_tickers)}\n")
        f.write(f"  耗時: {total_time/60:.1f} 分鐘\n\n")

        f.write("最終數據:\n")
        f.write(f"  原有: {len(existing_tickers)} 支\n")
        f.write(f"  新增: {len(all_closes)} 支\n")
        f.write(f"  合併後: {merged_df.shape[1]} 支\n")
        f.write(f"  時間點: {merged_df.shape[0]}\n")

    print(f"✓ 報告: {report_file}")

    print("\n" + "="*70)
    print("完成!")
    print("="*70)
    print(f"\n最終結果:")
    print(f"  原有: {len(existing_tickers)} 支")
    print(f"  新增: {len(all_closes)} 支")
    print(f"  合併後: {merged_df.shape[1]} 支")
    print(f"  達成 4000: {'✓ 是' if merged_df.shape[1] >= 4000 else f'✗ 否 (差 {4000 - merged_df.shape[1]} 支)'}")


if __name__ == "__main__":
    supplement_download()
