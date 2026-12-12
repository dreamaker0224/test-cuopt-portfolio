#!/usr/bin/env python3
"""
cuOpt 多時間窗口測試執行器 - 執行剩餘窗口
只執行 1w, 1m, 3m, 1y（跳過已完成的 1d）
"""

import subprocess
import json
import time
import os
import pandas as pd
import openpyxl
from datetime import datetime
import sys

# 從 run_cuopt_multi_windows.py 導入 WindowExecutor
exec(open('run_cuopt_multi_windows.py').read(), globals())

# 只執行剩餘的 4 個窗口（跳過 1d）
REMAINING_WINDOWS = [
    ("1w", 35, "results/cuopt/trading_time/omega_cuopt_1w.xlsx"),
    ("1m", 140, "results/cuopt/trading_time/omega_cuopt_1m.xlsx"),
    ("3m", 420, "results/cuopt/trading_time/omega_cuopt_3m.xlsx"),
    ("1y", 1680, "results/cuopt/trading_time/omega_cuopt_1y.xlsx"),
]

if __name__ == '__main__':
    # 創建輸出目錄
    os.makedirs('results/cuopt/trading_time', exist_ok=True)

    print("=" * 80)
    print("cuOpt 多窗口測試 - 執行剩餘 4 個窗口")
    print("=" * 80)
    print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("窗口列表:")
    for name, size, output in REMAINING_WINDOWS:
        print(f"  - {name} (window_size={size})")
    print()
    print(f"預估總時間: 約 7.4 小時")
    print(f"預估完成: 約 {datetime.now().hour + 7}:{datetime.now().minute:02d}")
    print("=" * 80)
    print()

    for i, (window_name, window_size, output_file) in enumerate(REMAINING_WINDOWS, 1):
        print(f"\n{'=' * 80}")
        print(f"開始執行窗口 {i}/4: {window_name}")
        print(f"{'=' * 80}\n")

        executor = WindowExecutor(window_name, window_size, output_file)
        executor.run()

        if i < len(REMAINING_WINDOWS):
            print(f"\n{'=' * 80}")
            print(f"{window_name} 完成，等待 30 秒後繼續...")
            print(f"{'=' * 80}\n")
            time.sleep(30)

    print("\n" + "=" * 80)
    print("🎉 所有窗口測試完成！")
    print(f"完成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
