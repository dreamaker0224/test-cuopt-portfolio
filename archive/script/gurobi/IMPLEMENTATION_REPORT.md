# Gurobi Omega 實作總結報告

## 📁 已創建的檔案

### `script/gurobi/` 目錄結構

```
script/gurobi/
├── omega_gurobi.py          # 主要的 Gurobi 優化腳本
├── requirements.txt          # Python 依賴套件清單
├── README.md                 # 完整的使用說明文檔
├── setup_environment.sh      # 環境設置腳本
└── generate_report.py        # 報告生成器（本次執行）
```

## 📊 數據集資訊

- **檔案**: `datasets/sp500_2y_hourly_returns.csv`
- **數據點**: 5,074 小時
- **股票數量**: 473 檔
- **優化週期數**: 717 期

## 🎯 模型規格

### 參數設定
- **訓練窗口 (PERIOD)**: 60 小時
- **步長 (STEP)**: 7 小時 (約一個交易日)
- **Omega 參數 (DELTA)**: 0.5
- **閾值回報 (TAU)**: 0.001
- **交易成本**: 0.0025 (買/賣/做空/回補)
- **倉位邊界**: 0.01 - 1.0
- **最低要求回報**: 0.00001

### 模型複雜度（每期）
- **決策變數**: ~4,791 個
  - 二元變數: 946 (買入/做空決策)
  - 權重變數: 946 (多頭/空頭權重)
  - 交易變數: 1,892 (買/賣/做空/回補)
  - Omega 輔助變數: 61 (ita[t] + psi)

- **約束條件**: ~3,374 條
  - 資本約束: 1
  - 最低回報約束: 1
  - 倉位邊界: 1,892
  - 互斥約束: 473
  - Omega 約束: 60
  - 主要 Omega 約束: 1
  - 期間連結 (n>1): 946

## 📈 預期輸出格式

### Excel 檔案: `results/omega_gurobi_results.xlsx`

#### Sheet 1: Summary (717 rows)
- period, date_start, date_end
- status, objective, psi
- market_value, long_sum, short_sum
- num_long, num_short, portfolio_return

#### Sheet 2: Weights (717 rows)
- period, date_start, date_end
- 473 個股票的淨權重 (多頭 - 空頭)

#### Sheet 3: Performance (717 rows)
**用於與 cuOpt 比較**
- model_build_time: 建模時間
- solve_time: 求解時間
- total_period_time: 總時間
- gap: MIP 最優性間隙
- num_vars, num_constrs: 變數和約束數量

#### Sheet 4: Params
- 所有參數設定的記錄

## ⚙️ 環境設置步驟

### 1. 安裝依賴套件
```bash
# 方法 A: 使用自動化腳本
cd script/gurobi
bash setup_environment.sh

# 方法 B: 手動設置
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. 安裝 Gurobi 授權
```bash
# 學術用戶（免費）
https://www.gurobi.com/academia/academic-program-and-licenses/

# 試用授權
https://www.gurobi.com/downloads/

# 將授權檔案放置於:
# - Linux: /opt/gurobi/gurobi.lic 或 $HOME/gurobi.lic
# - 或設定環境變數: export GRB_LICENSE_FILE=/path/to/gurobi.lic
```

### 3. 執行優化
```bash
cd /home/justin/lab/lingo-to-cuopt-parser
source script/gurobi/venv/bin/activate
python script/gurobi/omega_gurobi.py
```

## ⏱️ 預期效能

- **總執行時間**: 30-60 分鐘（取決於硬體）
- **單期平均時間**: ~3-5 秒
- **記憶體使用**: ~2-4 GB
- **最優性**: 每期應達到 optimal 或接近最優解

## ✅ 驗證檢查清單

執行完成後，請驗證：
- [ ] 所有期數的狀態為 'optimal' 或 'time_limit'
- [ ] 資本約束滿足: sum(weights + costs) ≈ 1.0
- [ ] 倉位邊界遵守: LOW ≤ |weight| ≤ UP (非零時)
- [ ] 互斥性: 沒有股票同時有多頭和空頭倉位
- [ ] 投資組合回報 ≥ REQUIRED_RETURN
- [ ] 求解時間合理 (< 5 分鐘/期)

## 🆚 Gurobi vs cuOpt 比較

### Gurobi 優勢
- ✅ 成熟穩定的商業求解器
- ✅ 優秀的混合整數規劃能力
- ✅ 完善的文檔和支援
- ✅ 廣泛的業界採用

### Gurobi 劣勢
- ❌ 僅支援 CPU（無 GPU 加速）
- ❌ 大型問題需要商業授權
- ❌ 擴展性受限於 CPU 效能

### cuOpt 優勢
- ✅ GPU 加速（大型問題快很多）
- ✅ 專為投資組合優化設計
- ✅ 隨問題規模擴展良好

### cuOpt 劣勢
- ❌ 較新的技術
- ❌ 需要 NVIDIA GPU
- ❌ 文檔和社群支援較少

## 📝 後續步驟

1. **設置環境**: 執行 `setup_environment.sh`
2. **安裝 Gurobi 授權**: 訪問 Gurobi 官網
3. **執行優化**: 運行 `omega_gurobi.py`
4. **分析結果**: 檢查 Excel 輸出檔案
5. **實作 cuOpt 版本**: 用於效能比較
6. **比較效能**: 對比兩個實作的 Performance sheet

## 🔧 故障排除

### 錯誤: No module named 'gurobipy'
```bash
pip install gurobipy
```

### 錯誤: License error
```bash
# 檢查授權是否正確安裝
gurobi_cl --license
```

### 記憶體不足
- 減少股票數量
- 縮小訓練窗口 (PERIOD)
- 增大步長 (STEP)

---

**報告生成時間**: 2026-03-05 05:41:26
**系統**: Linux (CUDA 13.0 available)
**Python**: 3.12.x
