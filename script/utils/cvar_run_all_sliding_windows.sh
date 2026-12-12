#!/bin/bash
# CVaR Sliding Window 批次執行 - 所有窗口
# 每 20 天 rebalancing，10 分鐘時間限制

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_DIR="logs/cvar_sliding_window_${TIMESTAMP}"
mkdir -p "${LOG_DIR}"

echo "=========================================="
echo "CVaR Sliding Window 批次執行"
echo "=========================================="
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "測試窗口: 60d, 120d, 240d, 600d, 1200d"
echo "Rebalancing: 每 20 天"
echo "時間限制: 10 分鐘/期"
echo "日誌目錄: ${LOG_DIR}"
echo ""

# 測試窗口
WINDOWS=(60 120 240 600 1200)

for WINDOW in "${WINDOWS[@]}"; do
    echo ""
    echo "=========================================="
    echo "窗口: ${WINDOW}d"
    echo "=========================================="

    # cuOpt
    echo "[1/2] cuOpt ${WINDOW}d 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_cuopt_sliding_window.py ${WINDOW} > "${LOG_DIR}/cuopt_${WINDOW}d.log" 2>&1
    CUOPT_EXIT=$?

    if [ $CUOPT_EXIT -eq 0 ]; then
        echo "      cuOpt ${WINDOW}d 完成: $(date '+%H:%M:%S') ✓"
    else
        echo "      cuOpt ${WINDOW}d 失敗: $(date '+%H:%M:%S') ✗ (exit: $CUOPT_EXIT)"
    fi

    # Gurobi
    echo "[2/2] Gurobi ${WINDOW}d 開始: $(date '+%H:%M:%S')"
    python3 script/cvar/cvar_gurobi_sliding_window.py ${WINDOW} > "${LOG_DIR}/gurobi_${WINDOW}d.log" 2>&1
    GUROBI_EXIT=$?

    if [ $GUROBI_EXIT -eq 0 ]; then
        echo "      Gurobi ${WINDOW}d 完成: $(date '+%H:%M:%S') ✓"
    else
        echo "      Gurobi ${WINDOW}d 失敗: $(date '+%H:%M:%S') ✗ (exit: $GUROBI_EXIT)"
    fi
done

echo ""
echo "=========================================="
echo "所有測試完成"
echo "=========================================="
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "日誌目錄: ${LOG_DIR}"
echo "結果目錄: results/cvar/sliding_window/"
echo ""

# 生成摘要
echo "生成摘要..."
python3 << 'PYEOF'
import pandas as pd
from pathlib import Path
import sys

results_dir = Path('results/cvar/sliding_window')
if not results_dir.exists():
    print("No results found")
    sys.exit(0)

print("\n" + "=" * 80)
print("CVaR Sliding Window 測試摘要")
print("=" * 80)

windows = [60, 120, 240, 600, 1200]

for solver in ['cuopt', 'gurobi']:
    print(f"\n【{solver.upper()}】")
    print("-" * 80)
    print(f"{'窗口':>6s} {'期數':>6s} {'成功':>6s} {'成功率':>8s} {'平均時間':>10s} {'平均CVaR':>12s}")
    print("-" * 80)

    for window in windows:
        file = results_dir / f"cvar_{solver}_{window}d.xlsx"
        if file.exists():
            try:
                df = pd.read_excel(file, sheet_name='Summary')
                total = len(df)

                if solver == 'cuopt':
                    success = df['status'].isin(['Optimal', 'FeasibleFound', 'PrimalFeasible']).sum()
                else:
                    success = df['status'].isin(['Optimal', 'TimeLimit']).sum()

                success_rate = success / total * 100 if total > 0 else 0
                avg_time = df['solve_time'].mean()

                success_df = df[df['status'].isin(['Optimal', 'FeasibleFound', 'PrimalFeasible', 'TimeLimit'])]
                avg_cvar = success_df['cvar'].mean() if len(success_df) > 0 else 0

                print(f"{window:>5}d {total:>6d} {success:>6d} {success_rate:>7.1f}% {avg_time:>9.3f}s {avg_cvar:>12.6f}")
            except Exception as e:
                print(f"{window:>5}d {'ERROR':>6s} - {str(e)[:40]}")
        else:
            print(f"{window:>5}d {'N/A':>6s}")

print("\n" + "=" * 80)
PYEOF

echo ""
echo "完成！"
