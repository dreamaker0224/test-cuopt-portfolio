# Russell 3000 數據抓取 - 快速參考

**生成時間**: 2026-03-16 (詳細時間會在執行時顯示)

## 🚀 快速開始

### 方法 1: 一鍵執行（推薦）

```bash
# 測試模式（前 100 支股票，約 5-10 分鐘）
./run_russell3000_download.sh test

# 正式下載（全部股票，約 2-4 小時）
./run_russell3000_download.sh auto
```

### 方法 2: 手動執行

```bash
# 1. 安裝依賴
pip install yfinance pandas numpy

# 2. 下載數據
python script/utils/fetch_russell3000_data_v2.py --limit 100  # 測試
python script/utils/fetch_russell3000_data_v2.py              # 正式

# 3. 驗證數據
python script/utils/validate_russell3000_data.py \
    datasets/russell3000/russell3000_2y_hourly_returns.csv
```

## 📁 輸出檔案

```
datasets/russell3000/
├── russell3000_2y_hourly_returns.csv     # ← 主要輸出（用於優化）
├── russell3000_2y_hourly_prices.csv      # 價格數據（參考）
├── russell3000_tickers.csv               # Ticker 列表
└── data_quality_report_YYYYMMDD_HHMM.txt # 質量報告
```

## 🛠️ 已創建的工具

| 檔案 | 功能 | 使用場景 |
|------|------|----------|
| `run_russell3000_download.sh` | 一鍵下載腳本 | **推薦：最簡單的方式** |
| `fetch_russell3000_data_v2.py` | 主要下載腳本 | 完整功能，支持多種模式 |
| `download_russell3000_list.py` | 下載 ticker 列表 | 需要預先準備列表時使用 |
| `validate_russell3000_data.py` | 數據驗證工具 | 下載後檢查數據質量 |
| `docs/RUSSELL3000_DATA_GUIDE.md` | 完整使用手冊 | 詳細說明和疑難排解 |

## 📊 數據處理策略總結

### ✅ 已實現的處理

| 問題類型 | 處理方法 | 說明 |
|----------|----------|------|
| **假日/暫停交易** | Forward Fill | 用最後收盤價填充 |
| **下市/未上市** | 移除股票 | 缺失 >30% 的股票 |
| **零方差股票** | 移除股票 | 價格從不變動 |
| **極端值** | 替換為中位數 | \|return\| > 100% |
| **IPO 新股** | Backward Fill | 開頭缺失向後填充 |
| **股票分割** | 自動調整 | yfinance 自動處理 |

### ⚠️ 其他情況建議

| 問題類型 | 建議處理方法 | 是否實施 |
|----------|--------------|----------|
| **公司併購/改名** | 手動 ticker mapping | ✗ 未實現 |
| **低流動性** | 過濾最小交易量 | ✗ 未實現（可自行添加） |
| **小市值** | 過濾最小市值 | ✗ 未實現（可自行添加） |

## 🎯 使用範例

### 範例 1: 快速測試（推薦新手）

```bash
# 只下載 100 支股票，快速測試流程
./run_russell3000_download.sh test

# 預期執行時間: 5-10 分鐘
# 輸出: 100 支股票 × ~5000 periods
```

### 範例 2: 完整下載（生產環境）

```bash
# 下載完整數據集
./run_russell3000_download.sh auto

# 預期執行時間: 2-4 小時
# 輸出: 2000-2500 支股票 × ~5000 periods
```

### 範例 3: 使用自定義列表

```bash
# 1. 從 iShares 下載完整 Russell 3000 列表
#    https://www.ishares.com/us/products/239714/ishares-russell-3000-etf
#    保存為: datasets/russell3000/russell3000_tickers.csv

# 2. 使用該列表下載
./run_russell3000_download.sh file
```

### 範例 4: 自定義時間範圍

```bash
python script/utils/fetch_russell3000_data_v2.py \
    --start 2024-01-01 \
    --end 2026-01-01 \
    --limit 500
```

## 🔍 數據驗證

下載完成後務必驗證數據質量：

```bash
python script/utils/validate_russell3000_data.py \
    datasets/russell3000/russell3000_2y_hourly_returns.csv
```

### 評分標準

- **90-100 分**: 優秀 🟢 - 可直接使用
- **75-89 分**: 良好 🟡 - 輕微問題，可使用
- **60-74 分**: 可接受 🟠 - 有問題，建議檢查
- **< 60 分**: 需改進 🔴 - 必須修正後才能使用

## 📈 預期結果

### 數據規模比較

|  | S&P 500 (現有) | Russell 3000 (預期) |
|---|---------------|-------------------|
| **初始股票數** | 500 | ~3,000 |
| **最終保留** | 473 | 2,000-2,500* |
| **時間點** | 5,073 | ~5,000 |
| **檔案大小** | ~80 MB | ~300-400 MB |

\* 考慮下載失敗 (15-30%) 和質量過濾 (5-15%)

### 執行時間估計

| 階段 | 100 支測試 | 完整 3000 支 |
|------|-----------|-------------|
| 下載數據 | 5-8 分鐘 | 2-4 小時 |
| 質量控制 | < 1 分鐘 | 5-10 分鐘 |
| 計算 Returns | < 1 分鐘 | 2-5 分鐘 |
| **總計** | **10 分鐘** | **2.5-4.5 小時** |

## ⚙️ 參數調整

如需調整，修改 `fetch_russell3000_data_v2.py` 中的 `Config` 類：

```python
class Config:
    # 質量控制參數
    MAX_MISSING_RATIO = 0.3      # 缺失閾值 (30%)
    MIN_VALID_PERIODS = 100      # 最少數據點
    MAX_EXTREME_RETURN = 1.0     # 極端值閾值 (100%)

    # 下載參數
    BATCH_SIZE = 50              # 批次大小
    RETRY_DELAY = 2              # 重試延遲
```

## 🚨 常見問題

### Q1: 下載很慢怎麼辦？

```bash
# 分批下載
python fetch_russell3000_data_v2.py --limit 1000  # 第一批
# 修改腳本讀取不同的 ticker 列表，下載第二批
```

### Q2: 某些股票下載失敗？

**正常現象**，可能原因：
- 股票已下市
- Yahoo Finance 沒有該數據
- 時間範圍內尚未上市

預期失敗率：15-30%

### Q3: 記憶體不足？

```bash
# 增加 swap 空間，或分批處理
python fetch_russell3000_data_v2.py --limit 500
```

### Q4: API 請求被限制？

```python
# 修改腳本，增加延遲
time.sleep(0.5)  # 在 download_batch 中
```

## 📖 更多資訊

- **完整手冊**: `docs/RUSSELL3000_DATA_GUIDE.md`
- **疑難排解**: 見完整手冊第 8 節
- **參數說明**: 見完整手冊第 6 節

## 🎉 下一步

下載完成後：

```bash
# 1. 驗證數據
python script/utils/validate_russell3000_data.py \
    datasets/russell3000/russell3000_2y_hourly_returns.csv

# 2. 查看報告
cat datasets/russell3000/data_quality_report_*.txt

# 3. 開始優化（需修改腳本中的數據路徑）
python script/gurobi/omega_gurobi_parameterized.py 1d 7
```

## 📝 授權聲明

- 數據來源: Yahoo Finance (via yfinance)
- 僅供個人研究使用
- 商業用途需遵守相應授權協議
