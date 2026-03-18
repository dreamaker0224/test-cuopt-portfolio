import yfinance as yf
import pandas as pd
import time
import requests
import numpy as np
import os

def download_sp500_data(filename_prefix="sp500_30y_daily", period="30y", interval="1d"):
    # 建立目標資料夾 ./datasets
    output_dir = "./datasets"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"已建立資料夾: {output_dir}")

    # 定義完整路徑
    close_file = os.path.join(output_dir, f"{filename_prefix}_close.csv")
    return_file = os.path.join(output_dir, f"{filename_prefix}_returns.csv")

    # 1. 取得 S&P 500 清單
    print("正在取得 S&P 500 成分股清單...")
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    try:
        response = requests.get(url, headers=headers)
        table = pd.read_html(response.text)
        tickers = table[0]['Symbol'].tolist()
        tickers = [t.replace('.', '-') for t in tickers]
    except Exception as e:
        print(f"清單取得失敗: {e}")
        return

    all_closes = []
    batch_size = 40 
    
    print(f"開始抓取 {period} 資料 (頻率: {interval})...")
    
    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        print(f"正在抓取批次 {i//batch_size + 1}: {batch[0]} 到 {batch[-1]}...")
        
        try:
            data = yf.download(batch, period=period, interval=interval, group_by='ticker', threads=True)
            
            for ticker in batch:
                if isinstance(data.columns, pd.MultiIndex):
                    if ticker in data.columns.levels[0] and not data[ticker].empty:
                        series = data[ticker]['Close'].rename(ticker)
                        all_closes.append(series)
                elif not data.empty:
                    # 處理單一股票回傳格式
                    if 'Close' in data:
                        all_closes.append(data['Close'].rename(ticker))
                    
        except Exception as e:
            print(f"抓取批次發生錯誤: {e}")
            
        time.sleep(3) # 保持禮貌

    # 3. 合併與清理數據
    print("正在合併數據並執行存續過濾...")
    final_df = pd.concat(all_closes, axis=1)
    final_df.sort_index(inplace=True)

    # 移除全空行
    final_df.dropna(how='all', inplace=True)
    
    # 存續過濾：只保留有 90% 以上資料的股票 (針對長週期壓測)
    threshold = 0.90
    keep_tickers = final_df.columns[final_df.count() >= (len(final_df) * threshold)]
    final_df = final_df[keep_tickers]

    # 清洗：填補並移除殘餘空值
    final_df = final_df.ffill().dropna()

    # 4. 計算收益率 (Log Returns)
    returns_df = np.log(final_df / final_df.shift(1))
    returns_df.dropna(inplace=True)

    # 5. 儲存檔案到 ./datasets
    final_df.to_csv(close_file)
    returns_df.to_csv(return_file)
    
    print("-" * 30)
    print(f"檔案儲存成功！位置：{output_dir}")
    print(f"收盤價檔案: {os.path.basename(close_file)} (維度: {final_df.shape})")
    print(f"收益率檔案: {os.path.basename(return_file)} (維度: {returns_df.shape})")
    print("-" * 30)

if __name__ == "__main__":
    # 你可以透過修改這些參數來抓取不同階段的 Dataset
    # 例如：download_sp500_data(filename_prefix="sp500_2y_hourly", period="730d", interval="1h")
    download_sp500_data(filename_prefix="sp500_30y_daily", period="30y", interval="1d")