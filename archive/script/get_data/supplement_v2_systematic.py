"""
補充策略 V2 - 使用多種方法生成大型股票池
目標：補充到 4,000+ 支股票
"""

import yfinance as yf
import pandas as pd
import time
import os
from datetime import datetime
import string

def generate_comprehensive_ticker_list():
    """
    生成綜合 ticker 列表
    策略：
    1. 從已知大型 ticker 池
    2. 系統性生成常見模式
    3. 驗證有效性
    """

    tickers = []

    # 1. 添加常見前綴的股票（系統性生成）
    print("生成候選 ticker 列表...")

    # 單字母到5字母的組合（常見美股ticker長度）
    # 為了效率，使用啟發式方法

    # 高頻前綴
    prefixes = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
                'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']

    # 生成1-4字母組合（限制以避免過多）
    for p1 in prefixes:
        tickers.append(p1)  # 單字母
        for p2 in prefixes[:20]:  # 限制組合數
            tickers.append(p1 + p2)  # 兩字母
            for p3 in prefixes[:10]:  # 進一步限制
                tickers.append(p1 + p2 + p3)  # 三字母
                for p4 in prefixes[:5]:
                    tickers.append(p1 + p2 + p3 + p4)  # 四字母

    # 2. 添加常見後綴
    common_suffixes = ['', '-A', '-B', '-C', '-P']
    extended_tickers = []
    for ticker in tickers[:1000]:  # 限制數量
        for suffix in common_suffixes:
            extended_tickers.append(ticker + suffix)

    tickers.extend(extended_tickers)

    # 去重
    tickers = sorted(list(set(tickers)))

    print(f"生成候選池: {len(tickers)} 個 ticker")

    return tickers


def validate_and_download_batch(tickers, existing_tickers, batch_size=100, target_total=4000):
    """
    驗證並下載有效股票
    """
    print(f"\n目標: 從現有 {len(existing_tickers)} 支補充到 {target_total} 支")
    target_new = target_total - len(existing_tickers)

    # 過濾已有
    new_tickers = [t for t in tickers if t not in existing_tickers]
    print(f"候選池（排除已有）: {len(new_tickers)} 個\n")

    all_closes = []
    failed = []

    total_batches = min(100, (len(new_tickers) + batch_size - 1) // batch_size)  # 最多100批
    start_time = time.time()

    for i in range(0, min(len(new_tickers), total_batches * batch_size), batch_size):
        # 如果已經達到目標，停止
        if len(all_closes) >= target_new:
            print(f"\n✓ 已達到目標 {target_new} 支，停止下載")
            break

        batch = new_tickers[i:i+batch_size]
        batch_num = i // batch_size + 1

        print(f"批次 {batch_num} ({i+1}-{min(i+batch_size, len(new_tickers))}):")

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
                            if not close_data.empty and close_data.notna().sum() > len(close_data) * 0.5:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                            else:
                                failed.append(ticker)
                        else:
                            failed.append(ticker)
                    elif not data.empty and len(batch) == 1:
                        if 'Close' in data:
                            close_data = data['Close']
                            if close_data.notna().sum() > len(close_data) * 0.5:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                except Exception:
                    failed.append(ticker)

            print(f"  成功: {success_count}/{len(batch)}, 累計: {len(all_closes)}")

        except Exception as e:
            print(f"  ✗ 批次錯誤: {e}")
            failed.extend(batch)

        time.sleep(0.5)

    return all_closes, failed


def supplement_v2():
    """補充下載 V2"""

    print("="*70)
    print("補充下載 V2 - 系統性生成ticker池")
    print("="*70)
    print(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    # 1. 讀取現有數據
    existing_file = "./datasets/russell3000/us_stocks_30y_daily_returns.csv"

    if not os.path.exists(existing_file):
        print(f"✗ 找不到現有數據")
        return

    print("讀取現有數據...")
    existing_df = pd.read_csv(existing_file, index_col=0, parse_dates=True)
    existing_tickers = set(existing_df.columns)
    print(f"  現有: {len(existing_tickers)} 支")
    print(f"  時間點: {len(existing_df)}\n")

    # 2. 生成候選ticker
    candidate_tickers = generate_comprehensive_ticker_list()

    # 3. 驗證並下載
    print("\n" + "="*70)
    print("批次驗證並下載")
    print("="*70)

    all_closes, failed = validate_and_download_batch(
        candidate_tickers,
        existing_tickers,
        batch_size=100,
        target_total=4000
    )

    if len(all_closes) == 0:
        print("\n✗ 沒有下載到新數據")
        return

    # 4. 處理並合併
    print("\n" + "="*70)
    print("處理並合併")
    print("="*70 + "\n")

    new_df = pd.concat(all_closes, axis=1)
    new_df.sort_index(inplace=True)
    new_df = new_df.ffill().bfill().dropna()

    print(f"新數據: {new_df.shape}")

    new_returns = new_df.pct_change().iloc[1:]

    # 對齊
    common_index = existing_df.index.intersection(new_returns.index)
    print(f"共同時間點: {len(common_index)}")

    existing_aligned = existing_df.loc[common_index]
    new_aligned = new_returns.loc[common_index]

    merged_df = pd.concat([existing_aligned, new_aligned], axis=1)
    merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]

    print(f"合併後: {merged_df.shape}")

    # 5. 保存
    output_file = "./datasets/russell3000/us_stocks_30y_daily_returns.csv"
    backup_file = "./datasets/russell3000/us_stocks_30y_daily_returns_backup_v2.csv"

    if os.path.exists(output_file):
        import shutil
        shutil.copy(output_file, backup_file)

    merged_df.to_csv(output_file)
    print(f"✓ 已保存: {output_file}")
    print(f"  大小: {os.path.getsize(output_file)/1024**2:.1f} MB")

    # 6. 報告
    print("\n" + "="*70)
    print("完成!")
    print("="*70)
    print(f"\n結果:")
    print(f"  原有: {len(existing_tickers)} 支")
    print(f"  新增: {len(all_closes)} 支")
    print(f"  合併後: {merged_df.shape[1]} 支")
    print(f"  達成 4000: {'✓ 是' if merged_df.shape[1] >= 4000 else f'✗ 否 (差 {4000 - merged_df.shape[1]} 支)'}")


if __name__ == "__main__":
    supplement_v2()
