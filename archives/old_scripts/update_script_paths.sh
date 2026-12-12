#!/bin/bash
# 更新根目錄執行腳本中的路徑參考
# 將 script/cuopt/omega_*.py -> script/omega/cuopt/omega_*.py
# 將 script/gurobi/omega_*.py -> script/omega/gurobi/omega_*.py
# 將 script/*/mad_*.py -> script/mad/*/mad_*.py
# 將 script/*/vrp_*.py -> script/vrp/*/vrp_*.py

echo "=================================="
echo "更新根目錄腳本路徑參考"
echo "=================================="
echo ""

# 要更新的檔案列表
FILES=(
    "run_vrp_cuopt.sh"
    "run_vrp_gurobi.sh"
    "run_omega_cuopt_4threads.sh"
    "run_omega_cuopt_safe.sh"
    "compare_mad_performance.sh"
    "compare_native_vs_pulp.sh"
    "explain_omega_cuopt_scale.sh"
)

cd /home/justin/lab/lingo-to-cuopt-parser

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "更新 $file ..."

        # 備份
        cp "$file" "${file}.bak"

        # 更新路徑
        sed -i 's|script/cuopt/omega_|script/omega/cuopt/omega_|g' "$file"
        sed -i 's|script/gurobi/omega_|script/omega/gurobi/omega_|g' "$file"
        sed -i 's|script/cuopt/mad_|script/mad/cuopt/mad_|g' "$file"
        sed -i 's|script/gurobi/mad_|script/mad/gurobi/mad_|g' "$file"
        sed -i 's|script/pulp/MAD/|script/mad/pulp/|g' "$file"
        sed -i 's|script/cuopt/vrp/|script/vrp/cuopt/|g' "$file"
        sed -i 's|script/gurobi/vrp/|script/vrp/gurobi/|g' "$file"

        echo "  ✓ 完成 (備份: ${file}.bak)"
    fi
done

echo ""
echo "✓ 路徑更新完成！"
echo ""
echo "備份檔案位置："
ls -1 *.sh.bak 2>/dev/null
