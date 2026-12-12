#!/usr/bin/env python3
"""
cuOpt 30年日資料執行器 (Subprocess 隔離模式 - 軟約束版本)
執行 5 個窗口：60d, 120d, 240d, 600d, 1200d
每 20 天 rebalancing 一次

策略：使用軟約束 prev_weights（不等式 + epsilon）避免 ParseError
  - 將等式約束改為 +/- 0.1% 的不等式約束
  - 清理極小值（< 1e-8 → 0）
  - 避免數值不穩定導致的 SIGSEGV 崩潰
"""

import subprocess
import json
import time
import os
import openpyxl
from datetime import datetime
import sys

# 窗口配置（與 Gurobi 對應）
WINDOWS = [
    ('60d', 60),
    ('120d', 120),
    ('240d', 240),
    ('600d', 600),
    ('1200d', 1200)
]

STEP = 20  # Rebalancing every 20 days
TOTAL_PERIODS = 7547  # 30年日資料總交易日數

class WindowExecutor:
    """執行單一窗口的所有 periods"""

    def __init__(self, window_name, window_size):
        self.window_name = window_name
        self.window_size = window_size
        self.output_excel = f'results/cuopt/daily_soft_constraint/omega_cuopt_{window_name}.xlsx'
        self.prev_weights_json = None

        # 計算實際可執行的 periods 數量
        # num_periods = (M - PERIOD) // STEP
        self.num_periods = (TOTAL_PERIODS - window_size) // STEP

        print(f"\n{'='*80}")
        print(f"窗口: {window_name} ({window_size} days)")
        print(f"總 periods: {self.num_periods}")
        print(f"輸出: {self.output_excel}")
        print(f"模式: 軟約束 (epsilon = 0.001)")
        print(f"{'='*80}\n")

        # 初始化 Excel
        self._init_excel()

    def _init_excel(self):
        """初始化 Excel 文件"""
        os.makedirs(os.path.dirname(self.output_excel), exist_ok=True)

        self.wb = openpyxl.Workbook()

        # Summary sheet
        self.summary_sheet = self.wb.active
        self.summary_sheet.title = "Summary"
        headers = ["Period", "Status", "SolveTime", "TotalTime", "Objective",
                   "Return", "MarketValue", "NumLong", "NumShort"]
        for col, h in enumerate(headers, 1):
            self.summary_sheet.cell(1, col, h)

        # Weights sheet
        self.weights_sheet = self.wb.create_sheet("Weights")

        # Performance sheet
        self.performance_sheet = self.wb.create_sheet("Performance")
        headers = ["Period", "Status", "SolveTime", "ModelBuildTime", "TotalTime"]
        for col, h in enumerate(headers, 1):
            self.performance_sheet.cell(1, col, h)

        self.wb.save(self.output_excel)

        self.summary_row = 2
        self.weights_row = 2
        self.performance_row = 2

    def get_gpu_memory(self):
        """獲取 GPU 0 的記憶體使用（MB）"""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits', '-i', '0'],
                capture_output=True,
                text=True,
                check=True,
                timeout=5
            )
            return int(result.stdout.strip())
        except:
            return None

    def solve_period(self, period_idx):
        """調用獨立進程求解單一 period（軟約束版本）"""
        cmd = ['python3', 'solve_single_period_daily_soft_constraint.py',
               str(period_idx), str(self.window_size)]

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

            # 從後往前找 JSON
            for line in reversed(lines):
                line = line.strip()
                if line.startswith('{') and line.endswith('}'):
                    try:
                        parsed = json.loads(line)
                        if 'period' in parsed and 'status' in parsed:
                            return parsed
                    except json.JSONDecodeError:
                        continue

            # 找不到有效 JSON
            return {
                'period': period_idx,
                'window_size': self.window_size,
                'status': 'ParseError',
                'success': False,
                'error': 'Could not find valid JSON output',
                'stderr': result.stderr[-500:] if result.stderr else '',
                'returncode': result.returncode
            }

        except subprocess.TimeoutExpired:
            return {
                'period': period_idx,
                'window_size': self.window_size,
                'status': 'Timeout',
                'success': False,
                'error': 'Timeout after 10 minutes'
            }
        except Exception as e:
            return {
                'period': period_idx,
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
        total_time = result.get('total_time', 0)

        # Summary
        self.summary_sheet.cell(self.summary_row, 1, period + 1)  # 1-based for display
        self.summary_sheet.cell(self.summary_row, 2, status)
        self.summary_sheet.cell(self.summary_row, 3, solve_time)
        self.summary_sheet.cell(self.summary_row, 4, total_time)

        if result.get('success'):
            self.summary_sheet.cell(self.summary_row, 5, result.get('objective', 0))
            self.summary_sheet.cell(self.summary_row, 6, result.get('return', 0))
            self.summary_sheet.cell(self.summary_row, 7, result.get('market_value', 0))
            self.summary_sheet.cell(self.summary_row, 8, result.get('num_long', 0))
            self.summary_sheet.cell(self.summary_row, 9, result.get('num_short', 0))

            # Performance
            self.performance_sheet.cell(self.performance_row, 1, period + 1)
            self.performance_sheet.cell(self.performance_row, 2, status)
            self.performance_sheet.cell(self.performance_row, 3, solve_time)
            self.performance_sheet.cell(self.performance_row, 4, result.get('model_build_time', 0))
            self.performance_sheet.cell(self.performance_row, 5, total_time)
            self.performance_row += 1

            # 更新 prev_weights
            if 'w_plus' in result and 'w_minus' in result:
                self.prev_weights_json = json.dumps({
                    'w_plus': result['w_plus'],
                    'w_minus': result['w_minus']
                })

        self.summary_row += 1

        # 每 10 個 periods 保存一次
        if self.summary_row % 10 == 2:
            self.wb.save(self.output_excel)

    def run(self):
        """執行所有 periods"""
        start_time = datetime.now()
        print(f"開始時間: {start_time.strftime('%Y-%m-%d %H:%M')}")
        print(f"GPU 0 起始記憶體: {self.get_gpu_memory()} MB\n")

        # 統計
        stats = {
            'Optimal': 0,
            'FeasibleFound': 0,
            'TimeLimit': 0,
            'NoTermination': 0,
            'ParseError': 0,
            'Timeout': 0,
            'Error': 0
        }

        exec_start = time.time()

        try:
            for period_idx in range(self.num_periods):
                # 求解
                result = self.solve_period(period_idx)

                # 保存
                self.save_result(result)

                # 統計
                status = result.get('status', 'Unknown')
                if status in stats:
                    stats[status] += 1
                elif status == 'OutOfBounds':
                    pass  # 忽略
                else:
                    stats['Error'] += 1

                # 顯示進度
                if result.get('success'):
                    icon = '✅'
                    print(f"{icon} Period {period_idx + 1}/{self.num_periods}: {status}, "
                          f"{result.get('time', 0):.3f}s, MV={result.get('market_value', 0):.2f}")
                else:
                    icon = '❌'
                    print(f"{icon} Period {period_idx + 1}/{self.num_periods}: {status}")

                # 每 50 個 periods 顯示統計
                if (period_idx + 1) % 50 == 0:
                    elapsed = time.time() - exec_start
                    avg_time = elapsed / (period_idx + 1)
                    remaining = (self.num_periods - period_idx - 1) * avg_time
                    gpu_mem = self.get_gpu_memory()

                    total_solved = sum(stats.values())
                    success_count = stats['Optimal'] + stats['FeasibleFound'] + stats['TimeLimit']
                    success_rate = success_count / total_solved * 100 if total_solved > 0 else 0

                    print(f"\n{'─'*60}")
                    print(f"進度: {period_idx + 1}/{self.num_periods} ({(period_idx + 1)/self.num_periods*100:.1f}%)")
                    print(f"已用: {elapsed/60:.1f} 分鐘, 預估剩餘: {remaining/60:.1f} 分鐘")
                    print(f"GPU 記憶體: {gpu_mem} MB")
                    print(f"成功率: {success_rate:.1f}% ({success_count}/{total_solved})")
                    print(f"{'─'*60}\n")

        except KeyboardInterrupt:
            print("\n⚠️  用戶中斷執行")

        finally:
            # 最終保存
            self.wb.save(self.output_excel)

            end_time = datetime.now()
            total_time = time.time() - exec_start

            print(f"\n{'='*80}")
            print(f"窗口 {self.window_name} 完成")
            print(f"{'='*80}")
            print(f"結束時間: {end_time.strftime('%Y-%m-%d %H:%M')}")
            print(f"總時間: {total_time/60:.1f} 分鐘 ({total_time/3600:.2f} 小時)")
            print(f"平均時間: {total_time/(self.summary_row-2):.2f}s/period")
            print()
            print("結果統計:")
            total = sum(stats.values())
            for status, count in sorted(stats.items()):
                if count > 0:
                    print(f"  {status}: {count} ({count/total*100:.1f}%)")
            print(f"\nGPU 記憶體: {self.get_gpu_memory()} MB")
            print(f"結果: {self.output_excel}")
            print()


# ============================================================================
# Main Execution
# ============================================================================
if __name__ == '__main__':
    overall_start = datetime.now()

    print("="*80)
    print("cuOpt 30年日資料優化 - Subprocess 隔離模式")
    print("="*80)
    print(f"開始時間: {overall_start.strftime('%Y-%m-%d %H:%M')}")
    print(f"窗口數: {len(WINDOWS)}")
    print(f"總預估 periods: ~{sum((TOTAL_PERIODS - ws) // STEP for _, ws in WINDOWS)}")
    print("="*80)

    for window_name, window_size in WINDOWS:
        executor = WindowExecutor(window_name, window_size)
        executor.run()

    overall_end = datetime.now()
    total_duration = (overall_end - overall_start).total_seconds()

    print("\n" + "="*80)
    print("🎉 所有窗口執行完成！")
    print("="*80)
    print(f"完成時間: {overall_end.strftime('%Y-%m-%d %H:%M')}")
    print(f"總執行時間: {total_duration/3600:.2f} 小時 ({total_duration/60:.1f} 分鐘)")
    print("="*80)
