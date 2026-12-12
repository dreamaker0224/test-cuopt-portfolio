#!/bin/bash
# 清理舊的 results 目錄結構
# ⚠️  警告：執行前請確認所有檔案已正確複製！

set -e

RESULTS_DIR="/home/justin/lab/lingo-to-cuopt-parser/results"

echo "=================================="
echo "清理舊的 results 目錄結構"
echo "=================================="
echo ""

cd "$RESULTS_DIR"

# 備份舊結構
echo "1. 創建備份..."
BACKUP_DIR="../archives/results_backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"
cp -r cuopt gurobi pulp "$BACKUP_DIR/" 2>/dev/null || true
echo "   備份位置: $BACKUP_DIR"
echo ""

# 刪除舊的檔案
echo "2. 清理舊檔案..."

# 刪除 gurobi 舊檔案
rm -f gurobi/omega_*.xlsx
rm -f gurobi/*comparison*.xlsx
rm -f gurobi/*comparison*.png
rm -f gurobi/*.md
rm -f gurobi/*.log
rm -rf gurobi/trading_time
rm -rf gurobi/MAD

# 刪除 cuopt 舊檔案
rm -rf cuopt/trading_time
rm -rf cuopt/testing
rm -rf cuopt/MAD

# 刪除 pulp 舊結構
rm -rf pulp/MAD

# 刪除空目錄
rmdir gurobi 2>/dev/null || echo "   gurobi/ 目錄不是空的，保留"
rmdir cuopt 2>/dev/null || echo "   cuopt/ 目錄不是空的，保留"
rmdir pulp 2>/dev/null || echo "   pulp/ 目錄不是空的，保留"

echo ""
echo "3. 清理完成！"
echo ""
echo "新的結構："
find . -maxdepth 2 -type d | grep -E "(vrp|omega|mad|utils)" | sort
echo ""
echo "✓ 舊檔案已備份到: $BACKUP_DIR"
echo "✓ 如有問題可從備份還原"
