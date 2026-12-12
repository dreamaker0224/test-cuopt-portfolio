"""
下載 Russell 3000 成分股列表

從多個來源獲取 Russell 3000 成分股列表並保存為 CSV
"""

import pandas as pd
import requests
from pathlib import Path
from datetime import datetime

OUTPUT_DIR = Path("datasets/russell3000")
OUTPUT_FILE = OUTPUT_DIR / "russell3000_tickers.csv"

def download_from_wikipedia():
    """從 Wikipedia 獲取 Russell 成分股"""
    tickers = []

    # Russell 1000
    try:
        url = "https://en.wikipedia.org/wiki/Russell_1000_Index"
        tables = pd.read_html(url)
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                tickers.extend(table[col].tolist())
                break
        print(f"✓ Russell 1000: {len(tickers)} 支")
    except Exception as e:
        print(f"✗ Russell 1000 失敗: {e}")

    # Russell 2000
    try:
        url = "https://en.wikipedia.org/wiki/Russell_2000_Index"
        tables = pd.read_html(url)
        for table in tables:
            if 'Symbol' in table.columns or 'Ticker' in table.columns:
                col = 'Symbol' if 'Symbol' in table.columns else 'Ticker'
                r2000 = table[col].tolist()
                tickers.extend(r2000)
                print(f"✓ Russell 2000: {len(r2000)} 支")
                break
    except Exception as e:
        print(f"✗ Russell 2000 失敗: {e}")

    return tickers

def download_from_ishares():
    """
    從 iShares Russell 3000 ETF (IWV) 獲取持股列表
    需要訪問: https://www.ishares.com/us/products/239714/ishares-russell-3000-etf
    """
    print("\n方法2: iShares IWV ETF")
    print("請手動從以下網址下載持股列表:")
    print("https://www.ishares.com/us/products/239714/ishares-russell-3000-etf")
    print("下載 CSV 後，將檔案命名為 'iwv_holdings.csv' 並放在 datasets/russell3000/ 目錄")
    return []

def clean_tickers(tickers):
    """清理 ticker 符號"""
    # 移除 NaN 和空值
    tickers = [t for t in tickers if pd.notna(t) and isinstance(t, str)]

    # 替換特殊字符
    tickers = [t.replace('.', '-').strip().upper() for t in tickers]

    # 去重並排序
    tickers = sorted(list(set(tickers)))

    return tickers

def main():
    print("="*70)
    print("下載 Russell 3000 成分股列表")
    print("="*70)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 方法1: Wikipedia
    print("\n方法1: Wikipedia")
    tickers = download_from_wikipedia()

    # 清理
    tickers = clean_tickers(tickers)

    print(f"\n總共獲取: {len(tickers)} 支股票")

    if len(tickers) < 100:
        print("\n⚠ 警告: 股票數量過少，可能需要手動下載完整列表")
        print("\n建議:")
        print("1. 從 https://www.ftserussell.com/ 下載官方列表")
        print("2. 從 https://www.ishares.com/ 下載 IWV ETF 持股")
        print("3. 使用金融數據供應商 API (Bloomberg, Refinitiv, etc.)")

    # 保存
    df = pd.DataFrame({'Ticker': tickers})
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"\n✓ 列表已保存到: {OUTPUT_FILE}")

    # 顯示前20個
    print(f"\n前20個股票代碼:")
    print(", ".join(tickers[:20]))

    return tickers

if __name__ == "__main__":
    main()
