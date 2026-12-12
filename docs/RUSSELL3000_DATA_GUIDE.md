# Russell 3000 數據抓取指南

**生成時間**: 2026-03-16

## 概述

這些腳本用於抓取 Russell 3000 成分股的 hourly returns 數據，格式與現有的 `sp500_2y_hourly_returns.csv` 相同，用於 Omega Ratio 投資組合優化。

## 檔案說明

### 1. `download_russell3000_list.py`
- **功能**: 下載 Russell 3000 成分股列表
- **來源**: Wikipedia (Russell 1000 + Russell 2000)
- **輸出**: `datasets/russell3000/russell3000_tickers.csv`

### 2. `fetch_russell3000_data.py`
- **功能**: 基礎版數據抓取腳本
- **特點**: 自動從 Wikipedia 獲取 ticker 列表並下載數據

### 3. `fetch_russell3000_data_v2.py` (推薦)
- **功能**: 改進版數據抓取腳本
- **特點**:
  - 支持多種 ticker 來源（檔案/Wikipedia/自動）
  - 批次下載，避免 API 限制
  - 完善的數據質量控制
  - 詳細的進度顯示和錯誤處理
  - 生成數據質量報告

## 使用流程

### 步驟 1: 獲取 Russell 3000 成分股列表

#### 方法 A: 使用腳本自動獲取（可能不完整）

```bash
cd /home/justin/lab/lingo-to-cuopt-parser
python script/utils/download_russell3000_list.py
```

**注意**: Wikipedia 可能無法提供完整的 Russell 3000 列表（約 3000 支），實際可能只能獲取 500-1000 支。

#### 方法 B: 手動下載完整列表（推薦）

1. **從 iShares 下載** (推薦)
   - 訪問: https://www.ishares.com/us/products/239714/ishares-russell-3000-etf
   - 點擊 "Holdings" → "Download" → "Full Holdings (CSV)"
   - 將檔案保存為 `datasets/russell3000/russell3000_tickers.csv`

2. **從 FTSE Russell 官網**
   - 訪問: https://www.ftserussell.com/products/indices/russell-us
   - 需要註冊帳號才能下載完整列表

3. **使用金融數據服務**
   - Bloomberg Terminal
   - Refinitiv Eikon
   - FactSet

#### 方法 C: 使用 S&P 500 作為替代測試

如果只是想測試腳本，可以先用 S&P 500：

```bash
# 腳本會自動 fallback 到 S&P 500
python script/utils/fetch_russell3000_data_v2.py --limit 100
```

### 步驟 2: 下載股票數據

#### 基本用法

```bash
# 使用自動模式（先嘗試讀檔，失敗則用 Wikipedia）
python script/utils/fetch_russell3000_data_v2.py

# 從指定檔案讀取 ticker 列表
python script/utils/fetch_russell3000_data_v2.py --source file --file datasets/russell3000/russell3000_tickers.csv

# 只從 Wikipedia 獲取
python script/utils/fetch_russell3000_data_v2.py --source wikipedia
```

#### 測試模式（推薦先測試）

```bash
# 只下載前 100 支股票測試
python script/utils/fetch_russell3000_data_v2.py --limit 100
```

#### 自定義時間範圍

```bash
# 自定義起始和結束日期
python script/utils/fetch_russell3000_data_v2.py --start 2024-01-01 --end 2026-01-01
```

### 步驟 3: 檢查結果

下載完成後會生成以下檔案：

```
datasets/russell3000/
├── russell3000_2y_hourly_returns.csv     # Returns 數據（用於優化）
├── russell3000_2y_hourly_prices.csv      # 價格數據（參考用）
├── russell3000_tickers.csv               # Ticker 列表
└── data_quality_report_YYYYMMDD_HHMM.txt # 數據質量報告
```

## 缺失數據處理策略

### 已實現的處理方法

1. **假日/暫停交易 (短期缺失)**
   - **方法**: Forward Fill (ffill)
   - **原理**: 用最後一個有效收盤價填充
   - **適用**: 週末、假日、盤中暫停交易
   - **程式碼**: `df.ffill()`

2. **下市/未上市 (長期缺失)**
   - **方法**: 移除股票
   - **條件**: 缺失比例 > 30% (可調整 `MAX_MISSING_RATIO`)
   - **原因**: 數據不完整，無法提供可靠的優化結果

3. **零方差股票**
   - **方法**: 移除股票
   - **原因**: 價格從不變動，無投資價值

### 其他可能遇到的缺失情況與建議

#### 3. 公司併購/重組

**情況**: 股票代碼變更（如 FB → META）

**建議處理方法**:
```python
# 在下載前先處理 ticker mapping
ticker_mapping = {
    'FB': 'META',      # Facebook → Meta
    'GOOGL': 'GOOG',   # 使用主要交易代碼
    # ... 更多映射
}
```

**是否實施**:
- ✗ 未實現
- 建議: 如果你有已知的 ticker 變更列表，可以在下載前先映射

#### 4. 數據品質問題（異常值）

**情況**: 錯誤的價格數據（如閃崩、數據錯誤）

**已實現**:
```python
MAX_EXTREME_RETURN = 1.0  # 100%
# 超過 100% 的 return 視為異常，用中位數替換
```

**建議調整**: 根據你的需求調整閾值

#### 5. IPO 新股

**情況**: 股票在時間範圍內才開始交易

**已實現**: Backward Fill (bfill)
- 對於開頭的缺失數據，用第一個有效價格向後填充
- 或者直接設為 0（表示該股票尚未存在）

**建議**:
- 如果不想包含新股，可以增加 `MIN_VALID_PERIODS` 要求
- 目前設定: 最少需要 100 個有效數據點

#### 6. 盤中數據缺失（流動性低）

**情況**: 小型股可能某些小時沒有交易

**已實現**: Forward Fill
- 用最近一次成交價填充

**建議**: 如果需要，可以額外標記這些股票為「低流動性」

#### 7. 分拆/股票分割

**情況**: 股票分割導致價格突變

**已實現**: yfinance 會自動調整歷史價格（adjusted close）

**建議**: ✓ 無需額外處理

### 建議的額外處理方法

如果你還遇到其他情況，可以考慮：

#### A. 添加最小交易量過濾
```python
# 在 download_batch 函數中添加
if 'Volume' in df.columns:
    avg_volume = df['Volume'].mean()
    if avg_volume < MIN_VOLUME:  # 例如: 100,000
        return None  # 跳過低流動性股票
```

#### B. 添加市值過濾
```python
# 使用 yfinance 獲取市值
stock = yf.Ticker(ticker)
market_cap = stock.info.get('marketCap', 0)
if market_cap < MIN_MARKET_CAP:  # 例如: 1億美元
    return None
```

#### C. 分段處理不同時期
```python
# 如果某支股票在中間下市，可以保留前半段數據
# 將時間分段，每段獨立優化
```

## 配置參數調整

主要參數在 `Config` 類中，可根據需求調整：

```python
class Config:
    # 數據範圍
    START_DATE = "2023-04-04"     # 起始日期
    END_DATE = "2025-04-04"       # 結束日期
    INTERVAL = "1h"               # 時間間隔

    # 質量控制
    MAX_MISSING_RATIO = 0.3       # 最大缺失比例（30%）
    MIN_VALID_PERIODS = 100       # 最少有效數據點
    MAX_EXTREME_RETURN = 1.0      # 極端值閾值（100%）

    # 下載參數
    BATCH_SIZE = 50               # 批次大小
    RETRY_DELAY = 2               # 重試延遲（秒）
    MAX_RETRIES = 3               # 最大重試次數
```

## 預期結果

### 數據規模

| 項目 | S&P 500 (現有) | Russell 3000 (預期) |
|------|----------------|---------------------|
| 股票數 | 473 | 2,000-2,500* |
| 時間點 | 5,073 | ~5,000 |
| 總數據點 | ~2.4M | ~10-12M |
| 檔案大小 | ~80 MB | ~300-400 MB |

\* 考慮到下載失敗、質量過濾等因素，實際保留股票數可能為 2000-2500 支

### 執行時間估計

- **下載數據**: 2-4 小時（3000 支股票，每批 50 支）
- **質量控制**: 5-10 分鐘
- **計算 Returns**: 2-5 分鐘
- **總計**: 約 2.5-4.5 小時

### 質量指標預期

- **下載成功率**: 70-85%（部分股票可能已下市或數據不全）
- **質量保留率**: 85-95%（通過質量控制的比例）
- **整體保留率**: 60-80%（最終保留的股票比例）

## 疑難排解

### 問題 1: 下載速度過慢

**解決方案**:
```bash
# 增加批次大小（可能增加失敗率）
# 修改 Config.BATCH_SIZE = 100

# 或分批下載
python fetch_russell3000_data_v2.py --limit 500  # 第一批
# 手動修改 ticker 列表，下載第二批
```

### 問題 2: yfinance API 限制

**解決方案**:
```python
# 增加延遲
time.sleep(0.5)  # 在 download_batch 中

# 或使用代理
import yfinance as yf
yf.pdr_override()  # 使用 pandas_datareader 後端
```

### 問題 3: 記憶體不足

**解決方案**:
```bash
# 分批處理，每次只處理部分股票
python fetch_russell3000_data_v2.py --limit 1000
# 然後合併結果
```

### 問題 4: 時區問題

**說明**: yfinance 返回的時間可能帶有時區信息

**已處理**: 數據會保留時區信息，與原始 S&P 500 數據格式一致

## 後續步驟

下載完成後，可以：

1. **驗證數據質量**
   ```bash
   python script/utils/validate_vrp_data.py datasets/russell3000/russell3000_2y_hourly_returns.csv
   ```

2. **運行 Omega 優化**
   ```bash
   # 修改腳本中的數據路徑
   python script/gurobi/omega_gurobi_parameterized.py 1d 7
   ```

3. **比較不同規模的性能**
   - S&P 500 (473 stocks)
   - Russell 1000 (~800-900 stocks after filtering)
   - Russell 3000 (~2000-2500 stocks after filtering)

## 注意事項

1. **API 使用限制**: yfinance 是免費服務，頻繁請求可能被限制
2. **數據準確性**: yfinance 數據來自 Yahoo Finance，可能有延遲或錯誤
3. **歷史數據**: 部分小型股可能沒有完整的歷史數據
4. **計算資源**: Russell 3000 優化問題規模更大，需要更多 GPU/CPU 資源

## 授權與使用

- yfinance: Apache License 2.0
- 數據來源: Yahoo Finance（僅供個人研究使用）
- 商業用途需遵守相應的數據授權協議
