#!/usr/bin/env python3
"""
cuOpt 多時間窗口測試執行器
對應 Gurobi 的 1d/1w/1m/3m/1y 測試
"""

import subprocess
import json
import time
import os
import pandas as pd
import openpyxl
from datetime import datetime
import sys

class WindowExecutor:
    """執行單一時間窗口的所有 periods"""

    def __init__(self, window_name, window_size, output_excel):
        self.window_name = window_name
        self.window_size = window_size
        self.output_excel = output_excel
        self.prev_weights_json = None

        # 計算實際可執行的 periods 數量
        # 數據總共有 5073 periods (從 Gurobi 結果看)
        self.total_periods = 5073
        self.max_period = self.total_periods - window_size  # 需要留出 window_size 的數據

        # 初始化 Excel
        self._init_excel()

    def _init_excel(self):
        """初始化 Excel 文件"""
        self.wb = openpyxl.Workbook()

        # Summary sheet
        self.summary_sheet = self.wb.active
        self.summary_sheet.title = "Summary"
        headers = ["Period", "Status", "Time", "Objective", "Return", "Long", "Short"]
        for col, h in enumerate(headers, 1):
            self.summary_sheet.cell(1, col, h)

        # Portfolio_Weights sheet
        self.portfolio_sheet = self.wb.create_sheet("Portfolio_Weights")

        # Metrics sheet
        self.metrics_sheet = self.wb.create_sheet("Portfolio_Metrics")
        headers = ["Period", "Objective", "Return", "Num_Long", "Num_Short"]
        for col, h in enumerate(headers, 1):
            self.metrics_sheet.cell(1, col, h)

        self.wb.save(self.output_excel)

        self.summary_row = 2
        self.portfolio_row = 2
        self.metrics_row = 2

    def get_gpu_memory(self):
        """獲取 GPU 0 的記憶體使用（MB）"""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits', '-i', '0'],
                capture_output=True,
                text=True,
                check=True
            )
            return int(result.stdout.strip())
        except:
            return None

    def solve_period(self, period):
        """調用獨立進程求解單一 period"""
        cmd = ['python3', 'solve_single_period_flexible.py', str(period), str(self.window_size)]
        if self.prev_weights_json:
            cmd.append(self.prev_weights_json)

        try:
            # 設置環境變量：只使用 GPU 0
            env = os.environ.copy()
            env['CUDA_VISIBLE_DEVICES'] = '0'

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,  # 10 分鐘超時
                env=env
            )

            # 解析結果（找到 JSON 行）
            output = result.stdout.strip()
            lines = output.split('\n')

            # 從後往前找 JSON（可能有多行以 { 開頭）
            for line in reversed(lines):
                line = line.strip()
                if line.startswith('{') and line.endswith('}'):
                    try:
                        parsed = json.loads(line)
                        # 驗證是否包含必要字段
                        if 'period' in parsed and 'status' in parsed:
                            return parsed
                    except json.JSONDecodeError:
                        continue  # 嘗試下一行

            # 如果找不到有效 JSON
            return {
                'period': period,
                'window_size': self.window_size,
                'status': 'ParseError',
                'success': False,
                'error': 'Could not find valid JSON output',
                'last_10_lines': lines[-10:] if len(lines) >= 10 else lines
            }

        except subprocess.TimeoutExpired:
            return {
                'period': period,
                'window_size': self.window_size,
                'status': 'Timeout',
                'success': False,
                'error': 'Timeout after 10 minutes'
            }
        except Exception as e:
            return {
                'period': period,
                'window_size': self.window_size,
                'status': 'Error',
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }

    def save_result(self, result):
        """保存結果到 Excel"""
        period = result['period']
        status = result.get('status', 'Unknown')
        solve_time = result.get('time', 0)

        # Summary
        self.summary_sheet.cell(self.summary_row, 1, period)
        self.summary_sheet.cell(self.summary_row, 2, status)
        self.summary_sheet.cell(self.summary_row, 3, solve_time)

        if result.get('success') and status in ['Optimal', 'FeasibleFound']:
            obj_val = result.get('objective', 0)
            port_return = result.get('return', 0)
            num_long = result.get('num_long', 0)
            num_short = result.get('num_short', 0)

            self.summary_sheet.cell(self.summary_row, 4, obj_val)
            self.summary_sheet.cell(self.summary_row, 5, port_return)
            self.summary_sheet.cell(self.summary_row, 6, num_long)
            self.summary_sheet.cell(self.summary_row, 7, num_short)

            # Metrics
            self.metrics_sheet.cell(self.metrics_row, 1, period)
            self.metrics_sheet.cell(self.metrics_row, 2, obj_val)
            self.metrics_sheet.cell(self.metrics_row, 3, port_return)
            self.metrics_sheet.cell(self.metrics_row, 4, num_long)
            self.metrics_sheet.cell(self.metrics_row, 5, num_short)
            self.metrics_row += 1

            # Portfolio weights
            if 'w_plus' in result and 'w_minus' in result:
                self.portfolio_sheet.cell(self.portfolio_row, 1, period)
                self.portfolio_sheet.cell(self.portfolio_row, 2, num_long)
                self.portfolio_sheet.cell(self.portfolio_row, 3, num_short)
                self.portfolio_row += 1

            # 更新 prev_weights 供下一個 period 使用
            if 'w_plus' in result and 'w_minus' in result:
                self.prev_weights_json = json.dumps({
                    'w_plus': result['w_plus'],
                    'w_minus': result['w_minus']
                })

        self.summary_row += 1

        # 每 10 個 periods 保存一次
        if self.summary_row % 10 == 0:
            self.wb.save(self.output_excel)

    def run(self):
        """執行所有 periods"""
        print("=" * 80)
        print(f"cuOpt 執行 - {self.window_name} (Window Size: {self.window_size})")
        print("=" * 80)
        print(f"開始時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"範圍: Period 1 ~ {self.max_period}")
        print(f"總數: {self.max_period} periods")
        print(f"輸出: {self.output_excel}")
        print(f"GPU: 只使用 GPU 0 (CUDA_VISIBLE_DEVICES=0)")
        print(f"Threads: 4")
        print()

        # 統計
        stats = {
            'Optimal': 0,
            'FeasibleFound': 0,
            'NoTermination': 0,
            'Error': 0,
            'Timeout': 0
        }

        gpu_mem_start = self.get_gpu_memory()
        print(f"GPU 記憶體起始: {gpu_mem_start} MB")
        print()
        print("-" * 80)

        start_time = time.time()

        try:
            for period in range(1, self.max_period + 1):
                # 求解
                result = self.solve_period(period)

                # 保存
                self.save_result(result)

                # 統計
                status = result.get('status', 'Unknown')
                if status in stats:
                    stats[status] += 1

                # 顯示進度
                if result.get('success') and status in ['Optimal', 'FeasibleFound']:
                    icon = '✅' if status == 'Optimal' else '⚠️'
                    print(f"{icon} Period {period}/{self.max_period}: {status}, "
                          f"{result.get('time', 0):.3f}s")
                else:
                    print(f"❌ Period {period}/{self.max_period}: {status}")

                # 每 50 個 periods 顯示統計
                if period % 50 == 0:
                    elapsed = time.time() - start_time
                    avg_time = elapsed / period
                    remaining = (self.max_period - period) * avg_time

                    gpu_mem_now = self.get_gpu_memory()

                    print()
                    print(f"  進度: {period}/{self.max_period} "
                          f"({period/self.max_period*100:.1f}%)")
                    print(f"  已用時間: {elapsed/60:.1f} 分鐘")
                    print(f"  預估剩餘: {remaining/60:.1f} 分鐘")
                    print(f"  GPU 記憶體: {gpu_mem_start} → {gpu_mem_now} MB "
                          f"({gpu_mem_now - gpu_mem_start:+d} MB)")
                    print(f"  統計: Optimal={stats['Optimal']}, "
                          f"FeasibleFound={stats['FeasibleFound']}, "
                          f"失敗={stats['NoTermination'] + stats['Error'] + stats['Timeout']}")
                    print("-" * 80)

        except KeyboardInterrupt:
            print("\n⚠️  用戶中斷執行")

        finally:
            # 最終保存
            self.wb.save(self.output_excel)

            total_time = time.time() - start_time
            gpu_mem_end = self.get_gpu_memory()

            print()
            print("=" * 80)
            print("執行完成")
            print("=" * 80)
            print(f"結束時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"總時間: {total_time/3600:.2f} 小時 ({total_time/60:.1f} 分鐘)")
            print(f"平均時間: {total_time/(self.summary_row-2):.2f}s/period")
            print()
            print("結果統計:")
            total = sum(stats.values())
            for status, count in sorted(stats.items()):
                if count > 0:
                    print(f"  {status}: {count} ({count/total*100:.1f}%)")
            print()
            print(f"GPU 記憶體: {gpu_mem_start} → {gpu_mem_end} MB "
                  f"({gpu_mem_end - gpu_mem_start:+d} MB累積)")
            print()
            print(f"📊 結果已保存: {self.output_excel}")


# 定義 5 個測試窗口（對應 Gurobi）
WINDOWS = [
    ("1d", 7, "results/cuopt/trading_time/omega_cuopt_1d.xlsx"),
    ("1w", 35, "results/cuopt/trading_time/omega_cuopt_1w.xlsx"),
    ("1m", 140, "results/cuopt/trading_time/omega_cuopt_1m.xlsx"),
    ("3m", 420, "results/cuopt/trading_time/omega_cuopt_3m.xlsx"),
    ("1y", 1680, "results/cuopt/trading_time/omega_cuopt_1y.xlsx"),
]


if __name__ == '__main__':
    # 創建輸出目錄
    os.makedirs('results/cuopt/trading_time', exist_ok=True)

    # 從命令行參數選擇要執行的窗口
    if len(sys.argv) > 1:
        window_idx = int(sys.argv[1])
        if 0 <= window_idx < len(WINDOWS):
            windows_to_run = [WINDOWS[window_idx]]
        else:
            print(f"錯誤: window_idx 必須在 0-{len(WINDOWS)-1} 之間")
            print("窗口選項:")
            for i, (name, size, _) in enumerate(WINDOWS):
                print(f"  {i}: {name} (window_size={size})")
            sys.exit(1)
    else:
        # 執行所有窗口（序列執行）
        windows_to_run = WINDOWS

    print(f"將執行 {len(windows_to_run)} 個窗口測試")
    print()

    for window_name, window_size, output_file in windows_to_run:
        executor = WindowExecutor(window_name, window_size, output_file)
        executor.run()
        print("\n" + "=" * 80)
        print(f"{window_name} 完成，等待 30 秒後繼續...")
        print("=" * 80 + "\n")
        time.sleep(30)

    print("🎉 所有窗口測試完成！")

# 添加 1.5y 窗口到 WINDOWS 列表
# 注意：這將在下次運行時生效
