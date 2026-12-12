#!/bin/bash
# 準備 cuOpt Bug Report 提交包

set -e

echo "========================================"
echo "  準備 NVIDIA cuOpt Bug Report 提交包"
echo "========================================"
echo ""

# 檢查當前目錄
if [ ! -f "NVIDIA_CUOPT_ISSUE_INFEASIBLE.md" ]; then
    echo "錯誤：請在 lingo-to-cuopt-parser 目錄下執行此腳本"
    exit 1
fi

# 選項
echo "選擇提交方式："
echo "1) 創建 .zip 檔案（上傳到 Forum/Email）"
echo "2) 準備 GitHub 提交（推薦）"
echo "3) 檢視所有檔案（不打包）"
echo ""
read -p "請選擇 (1-3): " choice

case $choice in
    1)
        echo ""
        echo "創建 .zip 檔案..."

        # 創建臨時目錄
        TEMP_DIR=$(mktemp -d)
        SUBMIT_DIR="$TEMP_DIR/cuopt_bug_report"
        mkdir -p "$SUBMIT_DIR"

        # 複製檔案
        echo "- 複製主報告..."
        cp NVIDIA_CUOPT_ISSUE_INFEASIBLE.md "$SUBMIT_DIR/"

        echo "- 複製 MRE..."
        mkdir -p "$SUBMIT_DIR/nvidia_issue_mre"
        cp nvidia_issue_mre/README.md "$SUBMIT_DIR/nvidia_issue_mre/"
        cp nvidia_issue_mre/generate_synthetic_data.py "$SUBMIT_DIR/nvidia_issue_mre/"
        cp nvidia_issue_mre/omega_cuopt_bug_mre.py "$SUBMIT_DIR/nvidia_issue_mre/"
        cp nvidia_issue_mre/HOW_TO_SUBMIT.md "$SUBMIT_DIR/nvidia_issue_mre/"

        # 創建壓縮檔
        OUTPUT_FILE="cuopt_pdlp_infeasibility_bug_$(date +%Y%m%d).zip"
        cd "$TEMP_DIR"
        zip -r "$OUTPUT_FILE" cuopt_bug_report/
        mv "$OUTPUT_FILE" ~/lab/lingo-to-cuopt-parser/
        cd -

        # 清理
        rm -rf "$TEMP_DIR"

        echo ""
        echo "✓ 完成！檔案已創建："
        echo "  $PWD/$OUTPUT_FILE"
        echo ""
        echo "檔案大小："
        ls -lh "$OUTPUT_FILE"
        echo ""
        echo "注意：合成數據 CSV (270MB) 未包含在壓縮檔中"
        echo "      在 issue 中註明：'Run generate_synthetic_data.py to create it'"
        ;;

    2)
        echo ""
        echo "準備 GitHub 提交..."
        echo ""
        echo "建議的 GitHub repo 名稱："
        echo "  cuopt-pdlp-infeasibility-bug"
        echo ""
        echo "要包含的檔案："
        echo "  1. NVIDIA_CUOPT_ISSUE_INFEASIBLE.md （主報告）"
        echo "  2. nvidia_issue_mre/ （MRE 目錄）"
        echo "     - README.md"
        echo "     - generate_synthetic_data.py"
        echo "     - omega_cuopt_bug_mre.py"
        echo "     - HOW_TO_SUBMIT.md"
        echo ""
        echo "不要包含："
        echo "  ✗ synthetic_russell3000_30y_daily.csv (太大)"
        echo "  ✗ test_*.log (測試日誌)"
        echo ""

        # 創建 .gitignore
        cat > nvidia_issue_mre/.gitignore <<EOF
# 自動生成的檔案
*.csv
*.log
*.pyc
__pycache__/
EOF

        echo "✓ 已創建 nvidia_issue_mre/.gitignore"
        echo ""
        echo "接下來的步驟："
        echo ""
        echo "1. 在 GitHub 創建新 public repo: cuopt-pdlp-infeasibility-bug"
        echo ""
        echo "2. 在專案根目錄執行："
        echo "   cd nvidia_issue_mre"
        echo "   git init"
        echo "   git add ."
        echo "   git commit -m 'Minimal reproducible example for cuOpt PDLP false infeasibility'"
        echo "   git remote add origin https://github.com/<username>/cuopt-pdlp-infeasibility-bug.git"
        echo "   git push -u origin main"
        echo ""
        echo "3. 複製 NVIDIA_CUOPT_ISSUE_INFEASIBLE.md 到 repo 根目錄作為 README"
        echo ""
        ;;

    3)
        echo ""
        echo "檢視提交內容..."
        echo ""
        echo "=== 主報告 ==="
        echo "檔案：NVIDIA_CUOPT_ISSUE_INFEASIBLE.md"
        wc -l NVIDIA_CUOPT_ISSUE_INFEASIBLE.md
        echo ""

        echo "=== MRE 目錄 ==="
        echo "目錄：nvidia_issue_mre/"
        ls -lh nvidia_issue_mre/ | grep -v total
        echo ""

        echo "=== 檔案完整性檢查 ==="

        if [ -f "NVIDIA_CUOPT_ISSUE_INFEASIBLE.md" ]; then
            echo "✓ 主報告存在"
        else
            echo "✗ 缺少主報告"
        fi

        if [ -f "nvidia_issue_mre/README.md" ]; then
            echo "✓ MRE README 存在"
        else
            echo "✗ 缺少 MRE README"
        fi

        if [ -f "nvidia_issue_mre/generate_synthetic_data.py" ]; then
            echo "✓ 數據生成腳本存在"
        else
            echo "✗ 缺少數據生成腳本"
        fi

        if [ -f "nvidia_issue_mre/omega_cuopt_bug_mre.py" ]; then
            echo "✓ Bug 重現腳本存在"
        else
            echo "✗ 缺少 Bug 重現腳本"
        fi

        if [ -f "nvidia_issue_mre/HOW_TO_SUBMIT.md" ]; then
            echo "✓ 提交指南存在"
        else
            echo "✗ 缺少提交指南"
        fi

        echo ""
        echo "=== 總大小（不含 CSV）==="
        du -sh nvidia_issue_mre/ --exclude="*.csv"
        ;;

    *)
        echo "無效的選擇"
        exit 1
        ;;
esac

echo ""
echo "========================================"
echo "提交建議："
echo "  1. 前往 https://forums.developer.nvidia.com/"
echo "  2. 選擇 Acceleration > cuOpt"
echo "  3. 創建新主題，貼上報告內容"
echo "  4. 附加 MRE（.zip 或 GitHub 連結）"
echo "========================================"
echo ""
echo "完成！"
