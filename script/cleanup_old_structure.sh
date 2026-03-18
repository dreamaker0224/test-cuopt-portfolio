#!/bin/bash
# 清理舊的目錄結構
# ⚠️  警告：執行前請確認背景程式已完成！
# 檢查指令：ps aux | grep omega_cuopt_run_until_crash

set -e

SCRIPT_DIR="/home/justin/lab/lingo-to-cuopt-parser/script"

echo "=================================="
echo "清理舊的 script 目錄結構"
echo "=================================="
echo ""

# 檢查背景程式
if ps aux | grep -v grep | grep "omega_cuopt_run_until_crash.py" > /dev/null; then
    echo "❌ 錯誤：omega_cuopt_run_until_crash.py 仍在執行中！"
    echo "請等待程式完成後再執行此腳本。"
    exit 1
fi

echo "✓ 未偵測到背景程式，可以安全清理"
echo ""

cd "$SCRIPT_DIR"

# 備份舊結構
echo "1. 創建備份..."
BACKUP_DIR="../archives/script_backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"
cp -r cuopt gurobi pulp "$BACKUP_DIR/"
echo "   備份位置: $BACKUP_DIR"
echo ""

# 刪除舊的檔案（保留新結構需要的）
echo "2. 清理舊檔案..."

# 刪除 cuopt 舊檔案
rm -f cuopt/omega_*.py
rm -f cuopt/test_*.py
rm -f cuopt/diagnose_*.py
rm -f cuopt/compare_*.py
rm -f cuopt/cuopt_example.py
rm -f cuopt/*.sh
rm -f cuopt/README.md
rm -f cuopt/IMPLEMENTATION_SUMMARY.md
rm -rf cuopt/MAD
rm -rf cuopt/vrp
rm -f cuopt/error_log.txt

# 刪除 gurobi 舊檔案
rm -f gurobi/omega_*.py
rm -f gurobi/generate_report.py
rm -f gurobi/*.sh
rm -f gurobi/README.md
rm -f gurobi/IMPLEMENTATION_REPORT.md
rm -f gurobi/requirements.txt
rm -rf gurobi/MAD
rm -rf gurobi/vrp

# 刪除 pulp 舊結構
rm -rf pulp/MAD

# 刪除空目錄
rmdir cuopt 2>/dev/null || echo "   cuopt/ 目錄不是空的，保留"
rmdir gurobi/venv 2>/dev/null || echo "   gurobi/venv 存在，保留"
rmdir gurobi 2>/dev/null || echo "   gurobi/ 目錄不是空的，保留"
rmdir pulp 2>/dev/null || echo "   pulp/ 目錄不是空的，保留"

echo ""
echo "3. 清理完成！"
echo ""
echo "新的結構："
tree -L 2 -I 'venv|__pycache__|*.pyc'
echo ""
echo "✓ 舊檔案已備份到: $BACKUP_DIR"
echo "✓ 如有問題可從備份還原"
