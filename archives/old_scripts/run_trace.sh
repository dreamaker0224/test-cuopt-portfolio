#!/bin/bash
# One-click cuOpt trace execution

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  cuOpt Trace - 一鍵執行"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check files
echo "檢查環境..."
python3 -c "import cuopt; print(f'✅ cuOpt {cuopt.__version__}')"
python3 -c "import pandas; print('✅ pandas')"
python3 -c "import openpyxl; print('✅ openpyxl')"

if [ ! -f "datasets/sp500_2y_hourly_returns.csv" ]; then
    echo "❌ 找不到數據文件: datasets/sp500_2y_hourly_returns.csv"
    exit 1
fi
echo "✅ 數據文件"

if [ ! -f "omega_cuopt_simple.py" ]; then
    echo "❌ 找不到: omega_cuopt_simple.py"
    exit 1
fi
echo "✅ 執行腳本"

if [ ! -f "parse_cuopt_log.py" ]; then
    echo "❌ 找不到: parse_cuopt_log.py"
    exit 1
fi
echo "✅ 解析腳本"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  步驟 1/2: 執行 cuOpt (約 1-2 分鐘)"
echo "════════════════════════════════════════════════════════════════"
echo ""

python3 omega_cuopt_simple.py 2>&1 | tee cuopt_output.log

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  步驟 2/2: 解析 Log 並生成 Excel"
echo "════════════════════════════════════════════════════════════════"
echo ""

python3 parse_cuopt_log.py cuopt_output.log

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  ✅ 完成！"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "生成的文件："
echo "  📄 cuopt_output.log  - 完整輸出"
echo "  📊 cuopt_output.xlsx - Excel 報告"
echo ""
echo "查看 Excel："
echo "  libreoffice cuopt_output.xlsx"
echo ""
