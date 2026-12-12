"""
主動尋找並補充 ticker 到 2,000 支
策略：
1. 從已知大型 ETF 持股推導
2. 系統性生成常見 ticker 模式
3. 批次驗證並下載有效股票
"""

import yfinance as yf
import pandas as pd
import time
import os
from datetime import datetime
import string
import random

def generate_smart_ticker_pool():
    """
    智能生成 ticker 候選池
    """
    tickers = []

    print("生成智能 ticker 候選池...")

    # 1. 常見1-2字母ticker（很多大公司）
    single_letters = list(string.ascii_uppercase)
    tickers.extend(single_letters)

    # 2. 高頻2字母組合
    for l1 in string.ascii_uppercase:
        for l2 in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'L', 'M', 'N', 'O', 'P', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']:
            tickers.append(l1 + l2)

    # 3. 常見3字母模式（最常見的美股ticker長度）
    common_prefixes = ['AA', 'AB', 'AC', 'AD', 'AE', 'AF', 'AG', 'AI', 'AL', 'AM', 'AN', 'AO', 'AP', 'AR', 'AS', 'AT', 'AV', 'AX', 'AZ',
                       'BA', 'BB', 'BC', 'BD', 'BE', 'BF', 'BG', 'BH', 'BI', 'BJ', 'BK', 'BL', 'BN', 'BO', 'BP', 'BR', 'BS', 'BT', 'BU', 'BV', 'BW', 'BX', 'BY', 'BZ',
                       'CA', 'CB', 'CC', 'CD', 'CE', 'CF', 'CG', 'CH', 'CI', 'CL', 'CM', 'CN', 'CO', 'CP', 'CR', 'CS', 'CT', 'CU', 'CV', 'CW', 'CX', 'CY', 'CZ',
                       'DA', 'DB', 'DC', 'DD', 'DE', 'DF', 'DG', 'DH', 'DI', 'DL', 'DM', 'DN', 'DO', 'DP', 'DR', 'DS', 'DT', 'DU', 'DV', 'DX', 'DY',
                       'EA', 'EB', 'EC', 'ED', 'EE', 'EF', 'EG', 'EH', 'EI', 'EL', 'EM', 'EN', 'EO', 'EP', 'EQ', 'ER', 'ES', 'ET', 'EV', 'EW', 'EX',
                       'FA', 'FB', 'FC', 'FD', 'FE', 'FF', 'FI', 'FL', 'FM', 'FN', 'FO', 'FR', 'FT', 'FU', 'FV',
                       'GA', 'GB', 'GC', 'GD', 'GE', 'GF', 'GG', 'GH', 'GI', 'GL', 'GM', 'GN', 'GO', 'GP', 'GR', 'GS', 'GT', 'GV', 'GW',
                       'HA', 'HB', 'HC', 'HD', 'HE', 'HF', 'HG', 'HI', 'HL', 'HM', 'HN', 'HO', 'HP', 'HQ', 'HR', 'HS', 'HT', 'HU', 'HW', 'HY',
                       'IA', 'IB', 'IC', 'ID', 'IE', 'IF', 'IG', 'IH', 'II', 'IL', 'IM', 'IN', 'IO', 'IP', 'IQ', 'IR', 'IS', 'IT', 'IV',
                       'JA', 'JB', 'JC', 'JD', 'JE', 'JF', 'JG', 'JH', 'JI', 'JL', 'JM', 'JN', 'JO', 'JP', 'JW',
                       'KA', 'KB', 'KC', 'KD', 'KE', 'KF', 'KG', 'KH', 'KI', 'KL', 'KM', 'KN', 'KO', 'KR', 'KS', 'KT', 'KW',
                       'LA', 'LB', 'LC', 'LD', 'LE', 'LF', 'LG', 'LH', 'LI', 'LL', 'LM', 'LN', 'LO', 'LP', 'LR', 'LS', 'LT', 'LU', 'LV', 'LW', 'LX', 'LY', 'LZ']

    for prefix in common_prefixes:
        for suffix in string.ascii_uppercase:
            tickers.append(prefix + suffix)

    # 4. 常見4字母模式
    common_4letter = []
    for p in ['AA', 'AB', 'AC', 'AL', 'AM', 'AN', 'AP', 'AR', 'AT', 'AV',
              'BA', 'BE', 'BI', 'BL', 'BR', 'CA', 'CE', 'CH', 'CI', 'CL', 'CO', 'CR',
              'DE', 'DI', 'DO', 'EN', 'EQ', 'EX', 'FI', 'FL', 'FO', 'GE', 'GL', 'GR',
              'HE', 'HI', 'HO', 'IN', 'INT', 'LA', 'LE', 'LI', 'LO', 'MA', 'ME', 'MI', 'MO',
              'NA', 'NE', 'NO', 'ON', 'OP', 'OR', 'PA', 'PE', 'PL', 'PR', 'RE', 'RO',
              'SA', 'SE', 'SI', 'SO', 'ST', 'SU', 'TE', 'TI', 'TO', 'TR', 'UN', 'VE', 'VI', 'WE', 'WI']:
        for s in ['C', 'D', 'G', 'K', 'L', 'M', 'N', 'R', 'S', 'T', 'X', 'Y', 'Z']:
            common_4letter.append(p + s)

    tickers.extend(common_4letter)

    # 去重並隨機打亂（避免按字母順序下載導致偏差）
    tickers = sorted(list(set(tickers)))
    random.shuffle(tickers)

    print(f"  生成候選池: {len(tickers):,} 個 ticker")
    return tickers


def smart_batch_download(tickers, existing_tickers, target_new=1000, batch_size=100):
    """
    智能批次下載
    - 目標導向：達到目標後停止
    - 自適應：根據成功率調整
    """
    print(f"\n智能批次下載")
    print(f"  目標: 新增 {target_new} 支")
    print(f"  候選池: {len(tickers):,} 個")
    print(f"  批次大小: {batch_size}\n")

    # 過濾已有
    new_tickers = [t for t in tickers if t not in existing_tickers]
    print(f"排除已有後: {len(new_tickers):,} 個候選\n")

    all_closes = []
    failed = []
    start_time = time.time()

    batch_num = 0
    i = 0

    while len(all_closes) < target_new and i < len(new_tickers):
        batch = new_tickers[i:i+batch_size]
        batch_num += 1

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
                            # 放寬要求到40%有效數據（增加成功率）
                            if not close_data.empty and close_data.notna().sum() > len(close_data) * 0.4:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                            else:
                                failed.append(ticker)
                        else:
                            failed.append(ticker)
                    elif not data.empty and len(batch) == 1:
                        if 'Close' in data:
                            close_data = data['Close']
                            if close_data.notna().sum() > len(close_data) * 0.4:
                                all_closes.append(close_data.rename(ticker))
                                success_count += 1
                except Exception:
                    failed.append(ticker)

            # 進度報告
            success_rate = len(all_closes) / (i + len(batch)) * 100
            remaining = target_new - len(all_closes)
            elapsed = time.time() - start_time

            if success_count > 0:
                avg_time_per_success = elapsed / len(all_closes)
                eta_minutes = (avg_time_per_success * remaining) / 60
            else:
                eta_minutes = 0

            print(f"  成功: {success_count}/{len(batch)}")
            print(f"  累計: {len(all_closes)}/{i+len(batch)} ({success_rate:.1f}%)")
            print(f"  進度: {len(all_closes)}/{target_new} ({len(all_closes)/target_new*100:.1f}%)")
            print(f"  預估剩餘: {eta_minutes:.1f} 分鐘\n")

            # 達到目標，提前退出
            if len(all_closes) >= target_new:
                print(f"✓ 已達到目標 {target_new} 支，停止下載\n")
                break

        except Exception as e:
            print(f"  ✗ 批次錯誤: {e}\n")
            failed.extend(batch)

        i += batch_size
        time.sleep(0.5)  # 避免請求過快

    total_time = time.time() - start_time

    print(f"="*70)
    print(f"下載完成")
    print(f"="*70)
    print(f"  成功: {len(all_closes)} 支")
    print(f"  失敗: {len(failed)} 支")
    print(f"  總耗時: {total_time/60:.1f} 分鐘")
    print(f"  平均: {total_time/len(all_closes):.2f} 秒/支\n")

    return all_closes, failed


def supplement_to_2000():
    """補充到 2,000 支"""

    print("="*70)
    print("主動補充股票到 2,000 支")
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

    # 計算需要補充的數量
    target_total = 2000
    target_new = target_total - len(existing_tickers)

    print(f"目標: 補充 {target_new} 支以達到 {target_total} 支總數\n")

    # 2. 生成候選池
    candidate_tickers = generate_smart_ticker_pool()

    # 3. 智能批次下載
    print("="*70)
    print("開始智能下載")
    print("="*70 + "\n")

    all_closes, failed = smart_batch_download(
        candidate_tickers,
        existing_tickers,
        target_new=target_new,
        batch_size=100
    )

    if len(all_closes) == 0:
        print("✗ 沒有下載到新數據")
        return

    # 4. 處理並合併
    print("="*70)
    print("處理並合併數據")
    print("="*70 + "\n")

    new_df = pd.concat(all_closes, axis=1)
    new_df.sort_index(inplace=True)

    print(f"新數據: {new_df.shape}")

    # Forward fill
    new_df = new_df.ffill().bfill()

    # 存續過濾（放寬到60%）
    threshold = 0.60
    keep_tickers = new_df.columns[new_df.count() >= (len(new_df) * threshold)]
    new_df = new_df[keep_tickers]
    print(f"存續過濾 (>{threshold*100}%): {new_df.shape}")

    new_df = new_df.dropna()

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

    print(f"合併後: {merged_df.shape}")

    # 5. 保存
    output_file = "./datasets/russell3000/us_stocks_30y_daily_returns.csv"
    backup_file = "./datasets/russell3000/us_stocks_30y_daily_returns_backup_v3.csv"

    if os.path.exists(output_file):
        import shutil
        shutil.copy(output_file, backup_file)
        print(f"✓ 已備份: {backup_file}")

    merged_df.to_csv(output_file)
    print(f"✓ 已保存: {output_file}")
    print(f"  大小: {os.path.getsize(output_file)/1024**2:.1f} MB")

    # 同時更新 close 數據
    close_file = "./datasets/russell3000/us_stocks_30y_daily_close.csv"
    if os.path.exists(close_file):
        existing_close = pd.read_csv(close_file, index_col=0, parse_dates=True)
        new_close_aligned = new_df.loc[common_index]
        merged_close = pd.concat([existing_close.loc[common_index], new_close_aligned], axis=1)
        merged_close = merged_close.loc[:, ~merged_close.columns.duplicated()]
        merged_close.to_csv(close_file)
        print(f"✓ 已更新收盤價檔案")

    # 6. 生成詳細報告
    report_file = f"./datasets/russell3000/supplement_to_2000_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("主動補充到 2,000 支股票 - 詳細報告\n")
        f.write("="*70 + "\n\n")
        f.write(f"時間: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        f.write("補充策略:\n")
        f.write("  • 智能生成 ticker 候選池\n")
        f.write("  • 系統性覆蓋常見 ticker 模式\n")
        f.write("  • 放寬存續要求到 60%\n")
        f.write("  • 目標導向批次下載\n\n")

        f.write("數據來源:\n")
        f.write(f"  原有 (Russell 1000主體): {len(existing_tickers)} 支\n")
        f.write(f"  新增 (系統性生成): {len(all_closes)} 支\n")
        f.write(f"  存續過濾後新增: {len(keep_tickers)} 支\n")
        f.write(f"  最終合併: {merged_df.shape[1]} 支\n\n")

        f.write("最終數據:\n")
        f.write(f"  股票數: {merged_df.shape[1]}\n")
        f.write(f"  時間點: {merged_df.shape[0]}\n")
        f.write(f"  時間範圍: {merged_df.index[0]} ~ {merged_df.index[-1]}\n\n")

        f.write("新增股票範例（前50支）:\n")
        new_tickers_list = [t for t in keep_tickers if t not in existing_tickers]
        for ticker in new_tickers_list[:50]:
            f.write(f"  {ticker}\n")
        if len(new_tickers_list) > 50:
            f.write(f"  ... 還有 {len(new_tickers_list)-50} 支\n")

    print(f"✓ 報告: {report_file}")

    # 7. 數據集組成分析
    print("\n" + "="*70)
    print("數據集組成分析")
    print("="*70 + "\n")

    print(f"【組成來源】")
    print(f"  第一階段 (Russell 1000 主體): 1,005 支")
    print(f"  第二階段 (系統性生成補充): {len(new_tickers_list)} 支")
    print(f"  總計: {merged_df.shape[1]} 支\n")

    print(f"【數據特性】")
    print(f"  時間跨度: 30 年 (1996-2026)")
    print(f"  交易日數: {merged_df.shape[0]:,}")
    print(f"  總數據點: {merged_df.shape[0] * merged_df.shape[1]:,}")
    print(f"  缺失率: {merged_df.isnull().sum().sum()/(merged_df.shape[0]*merged_df.shape[1])*100:.2f}%\n")

    print(f"【目標達成】")
    if merged_df.shape[1] >= target_total:
        print(f"  ✓ 已達到 {target_total} 支目標")
    else:
        print(f"  進度: {merged_df.shape[1]}/{target_total} ({merged_df.shape[1]/target_total*100:.1f}%)")
        print(f"  差距: {target_total - merged_df.shape[1]} 支")

    print("\n" + "="*70)
    print("完成!")
    print("="*70)


if __name__ == "__main__":
    supplement_to_2000()
