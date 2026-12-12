#!/bin/bash
# Quick view of all Gurobi reports and results

echo "════════════════════════════════════════════════════════════════"
echo "  Gurobi 報告和結果快速查看"
echo "════════════════════════════════════════════════════════════════"
echo ""

echo "📊 報告文件："
echo ""
echo "1. 【最新】Gurobi vs cuOpt 完整對比（推薦）"
echo "   位置：docs/GUROBI_VS_CUOPT_FINAL_REPORT.md"
echo "   日期：$(stat -c %y docs/GUROBI_VS_CUOPT_FINAL_REPORT.md 2>/dev/null | cut -d' ' -f1)"
echo "   大小：$(stat -c %s docs/GUROBI_VS_CUOPT_FINAL_REPORT.md 2>/dev/null | numfmt --to=iec)"
echo ""

echo "2. MAD Portfolio 對比"
echo "   位置：docs/analysis/MAD_GUROBI_VS_CUOPT_COMPARISON.md"
echo "   日期：$(stat -c %y docs/analysis/MAD_GUROBI_VS_CUOPT_COMPARISON.md 2>/dev/null | cut -d' ' -f1)"
echo ""

echo "3. cuOpt vs Gurobi 分析"
echo "   位置：docs/analysis/CUOPT_VS_GUROBI_ANALYSIS.md"
echo "   日期：$(stat -c %y docs/analysis/CUOPT_VS_GUROBI_ANALYSIS.md 2>/dev/null | cut -d' ' -f1)"
echo ""

echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📁 Omega Ratio 優化結果（Excel）："
echo ""
ls -lh results/gurobi/trading_time/omega_gurobi_*.xlsx 2>/dev/null | awk '{print "   "$9" ("$5")"}'
echo ""

echo "════════════════════════════════════════════════════════════════"
echo ""
echo "🎯 快速查看選項："
echo ""
echo "  1) 查看最新完整報告"
echo "  2) 查看 MAD 對比報告"
echo "  3) 查看性能分析報告"
echo "  4) 查看所有 Excel 結果"
echo "  5) 查看最新測試日誌"
echo "  6) 顯示對比結果摘要"
echo "  0) 退出"
echo ""

read -p "請選擇 (0-6): " choice

case $choice in
    1)
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        less docs/GUROBI_VS_CUOPT_FINAL_REPORT.md
        ;;
    2)
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        less docs/analysis/MAD_GUROBI_VS_CUOPT_COMPARISON.md
        ;;
    3)
        echo ""
        echo "════════════════════════════════════════════════════════════════"
        less docs/analysis/CUOPT_VS_GUROBI_ANALYSIS.md
        ;;
    4)
        echo ""
        echo "📁 Gurobi Excel 結果文件："
        echo ""
        ls -lh results/gurobi/trading_time/*.xlsx
        echo ""
        echo "📁 MAD 結果："
        ls -lh results/gurobi/MAD/*.xlsx 2>/dev/null
        ls -lh results/pulp/MAD/*gurobi*.xlsx 2>/dev/null
        ;;
    5)
        echo ""
        echo "📝 最新測試日誌（最後 100 行）："
        echo ""
        tail -100 docker_workspace/results/gurobi_vs_cuopt_docker_comparison.log
        ;;
    6)
        echo ""
        ./show_gurobi_vs_cuopt_results.sh
        ;;
    0)
        echo "退出"
        ;;
    *)
        echo "無效選擇"
        ;;
esac

echo ""
