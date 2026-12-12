#!/bin/bash
#
# Russell 3000 數據抓取 - 快速開始腳本
# 使用方法: ./run_russell3000_download.sh [模式]
#
# 模式:
#   test    - 測試模式（只下載前 100 支）
#   auto    - 自動模式（推薦，會嘗試從檔案讀取，失敗則用 Wikipedia）
#   file    - 從檔案讀取 ticker 列表
#   wiki    - 只從 Wikipedia 獲取
#

set -e  # 遇到錯誤立即退出

# 顏色輸出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 腳本路徑
SCRIPT_DIR="script/utils"
DATA_DIR="datasets/russell3000"
TICKER_FILE="$DATA_DIR/russell3000_tickers.csv"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Russell 3000 數據抓取工具${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 檢查 Python 依賴
echo -e "${YELLOW}檢查依賴套件...${NC}"
python3 -c "import yfinance" 2>/dev/null || {
    echo -e "${RED}✗ 缺少 yfinance 套件${NC}"
    echo -e "${YELLOW}安裝中...${NC}"
    pip install yfinance
}

python3 -c "import pandas" 2>/dev/null || {
    echo -e "${RED}✗ 缺少 pandas 套件${NC}"
    echo -e "${YELLOW}安裝中...${NC}"
    pip install pandas
}

echo -e "${GREEN}✓ 依賴套件檢查完成${NC}\n"

# 創建目錄
mkdir -p "$DATA_DIR"

# 確定執行模式
MODE=${1:-auto}

case $MODE in
    test)
        echo -e "${YELLOW}=== 測試模式 ===${NC}"
        echo "只下載前 100 支股票"
        echo ""
        python3 "$SCRIPT_DIR/fetch_russell3000_data_v2.py" \
            --source auto \
            --limit 100
        ;;

    auto)
        echo -e "${YELLOW}=== 自動模式 ===${NC}"
        echo "1. 先檢查是否有 ticker 列表檔案"
        echo "2. 如果沒有，從 Wikipedia 獲取"
        echo ""

        if [ -f "$TICKER_FILE" ]; then
            echo -e "${GREEN}✓ 找到 ticker 列表: $TICKER_FILE${NC}"
            NUM_TICKERS=$(tail -n +2 "$TICKER_FILE" | wc -l)
            echo -e "${GREEN}  共 $NUM_TICKERS 支股票${NC}"
            echo ""
        else
            echo -e "${YELLOW}⚠ 未找到 ticker 列表檔案${NC}"
            echo "  將從 Wikipedia 自動獲取（可能不完整）"
            echo ""
            echo -e "${BLUE}建議: 手動下載完整列表並保存為:${NC}"
            echo "  $TICKER_FILE"
            echo ""
            read -p "按 Enter 繼續，或 Ctrl+C 取消..."
        fi

        python3 "$SCRIPT_DIR/fetch_russell3000_data_v2.py" --source auto
        ;;

    file)
        echo -e "${YELLOW}=== 從檔案讀取模式 ===${NC}"

        if [ ! -f "$TICKER_FILE" ]; then
            echo -e "${RED}✗ 錯誤: ticker 列表檔案不存在${NC}"
            echo "  預期位置: $TICKER_FILE"
            echo ""
            echo -e "${YELLOW}請先執行以下步驟之一:${NC}"
            echo "  1. 運行: python3 $SCRIPT_DIR/download_russell3000_list.py"
            echo "  2. 手動下載並保存到上述路徑"
            echo "  3. 使用 'auto' 或 'wiki' 模式"
            exit 1
        fi

        NUM_TICKERS=$(tail -n +2 "$TICKER_FILE" | wc -l)
        echo -e "${GREEN}✓ 找到 ticker 列表: $NUM_TICKERS 支股票${NC}"
        echo ""

        python3 "$SCRIPT_DIR/fetch_russell3000_data_v2.py" \
            --source file \
            --file "$TICKER_FILE"
        ;;

    wiki)
        echo -e "${YELLOW}=== Wikipedia 模式 ===${NC}"
        echo "從 Wikipedia 獲取 Russell 1000 + Russell 2000"
        echo ""
        echo -e "${YELLOW}注意: 可能無法獲得完整的 Russell 3000 列表${NC}"
        echo ""

        python3 "$SCRIPT_DIR/fetch_russell3000_data_v2.py" --source wikipedia
        ;;

    *)
        echo -e "${RED}✗ 未知模式: $MODE${NC}"
        echo ""
        echo "使用方法: $0 [模式]"
        echo ""
        echo "可用模式:"
        echo "  test  - 測試模式（前 100 支股票）"
        echo "  auto  - 自動模式（推薦）"
        echo "  file  - 從檔案讀取"
        echo "  wiki  - 從 Wikipedia 獲取"
        echo ""
        echo "範例:"
        echo "  $0 test   # 快速測試"
        echo "  $0 auto   # 正式下載"
        exit 1
        ;;
esac

# 檢查執行結果
if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}下載完成!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""

    # 顯示結果檔案
    OUTPUT_FILE="$DATA_DIR/russell3000_2y_hourly_returns.csv"
    if [ -f "$OUTPUT_FILE" ]; then
        echo -e "${GREEN}✓ 數據檔案:${NC} $OUTPUT_FILE"

        # 檢查檔案大小
        SIZE=$(du -h "$OUTPUT_FILE" | cut -f1)
        echo -e "${GREEN}  檔案大小:${NC} $SIZE"

        # 統計股票數和時間點數
        NUM_STOCKS=$(head -1 "$OUTPUT_FILE" | awk -F',' '{print NF-1}')
        NUM_PERIODS=$(tail -n +2 "$OUTPUT_FILE" | wc -l)
        echo -e "${GREEN}  股票數:${NC} $NUM_STOCKS"
        echo -e "${GREEN}  時間點數:${NC} $NUM_PERIODS"

        # 檢查報告
        LATEST_REPORT=$(ls -t "$DATA_DIR"/data_quality_report_*.txt 2>/dev/null | head -1)
        if [ -n "$LATEST_REPORT" ]; then
            echo ""
            echo -e "${GREEN}✓ 質量報告:${NC} $LATEST_REPORT"
            echo ""
            echo -e "${BLUE}報告摘要:${NC}"
            head -20 "$LATEST_REPORT"
        fi

        echo ""
        echo -e "${BLUE}後續步驟:${NC}"
        echo "  1. 查看完整報告: cat $LATEST_REPORT"
        echo "  2. 驗證數據: python script/utils/validate_vrp_data.py $OUTPUT_FILE"
        echo "  3. 運行優化: python script/gurobi/omega_gurobi_parameterized.py 1d 7"
    else
        echo -e "${YELLOW}⚠ 未找到輸出檔案${NC}"
    fi

else
    echo ""
    echo -e "${RED}========================================${NC}"
    echo -e "${RED}下載失敗!${NC}"
    echo -e "${RED}========================================${NC}"
    echo ""
    echo -e "${YELLOW}請檢查錯誤訊息並重試${NC}"
    exit 1
fi
