#!/usr/bin/env python3
"""
專案整理腳本
將非主要檔案移到 archive 目錄
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

# 創建 archive 目錄結構
def create_archive_structure():
    archive_dirs = [
        'archive/scripts/test',
        'archive/scripts/run',
        'archive/scripts/solve',
        'archive/scripts/clean',
        'archive/scripts/compare',
        'archive/scripts/analysis',
        'archive/scripts/shell',
        'archive/datasets/russell3000',
        'archive/datasets/sp500',
        'archive/results/gurobi',
        'archive/results/cuopt',
        'archive/reports',
        'archive/script/gurobi',
        'archive/script/cuopt',
        'archive/script/utils',
        'archive/script/get_data'
    ]

    for dir_path in archive_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)

    print("✅ Archive 目錄結構已創建")

# 保留的檔案清單
KEEP_FILES = {
    # Root directory - Test scripts (每個 model 保留一個主要測試)
    'test_mad_gurobi_single.py',
    'test_mad_cuopt_single.py',
    'test_omega_heuristic_v2.py',
    'test_longonly_heuristic_v2.py',

    # Root directory - Clean scripts
    'clean_data_method1_remove_outliers.py',

    # Root directory - Reports
    'README.md',
    'CLAUDE.md',
    'DATA_CLEANING_REPORT.md',
    'CUOPT_MAD_SEGFAULT_ROOT_CAUSE_ANALYSIS.md',
    'OMEGA_HEURISTIC_TEST_REPORT.md',
    'MAD_GUROBI_VS_CUOPT_TEST_REPORT.md',

    # VRP related (保留主要的)
    'VRP_QUICK_START.md',

    # Datasets - Russell 3000 (保留主要數據集)
    'datasets/russell3000/us_stocks_30y_daily_returns.csv',
    'datasets/russell3000/us_stocks_30y_daily_close.csv',
    'datasets/russell3000/us_stocks_30y_daily_tickers.csv',

    # Script - Get data (抓資料的腳本)
    'script/get_data/us_stocks_30y_daily.py',
    'script/get_data/russell3000-composition.py',
    'script/get_data/sp500-composition.py',

    # Script - Gurobi & cuOpt (保留主要的參數化腳本)
    'script/gurobi/omega_gurobi_parameterized.py',
    'script/gurobi/mad_gurobi_daily.py',
    'script/cuopt/omega_cuopt_parameterized.py',

    # Results - Gurobi Omega (保留一個主要結果)
    'results/gurobi/daily/omega_gurobi_60d.xlsx',

    # Results - cuOpt Omega (保留一個主要結果)
    'results/cuopt/daily/omega_cuopt_60d.xlsx',

    # Results - 比較報告
    'results/cuopt/daily/CUOPT_VS_GUROBI_30Y_DAILY_COMPARISON.md',

    # Results - Gurobi MAD (如果有)
    'results/gurobi/daily/mad_gurobi_60d.xlsx',
}

def should_keep(file_path):
    """判斷檔案是否應該保留"""
    # 轉換為相對路徑
    rel_path = str(file_path)
    if rel_path.startswith('./'):
        rel_path = rel_path[2:]

    # 檢查是否在保留清單中
    if rel_path in KEEP_FILES or file_path.name in KEEP_FILES:
        return True

    # 保留目錄
    if file_path.is_dir():
        # 不移動這些目錄
        if file_path.name in ['archive', '.git', '__pycache__', '.claude', 'venv', 'env']:
            return True
        if str(file_path).startswith('archive'):
            return True

    return False

def move_to_archive(file_path, archive_base='archive'):
    """將檔案移到 archive"""
    rel_path = str(file_path)
    if rel_path.startswith('./'):
        rel_path = rel_path[2:]

    # 計算目標路徑
    if file_path.is_file():
        # 根據檔案類型決定 archive 位置
        if rel_path.startswith('datasets/'):
            archive_path = Path(archive_base) / rel_path
        elif rel_path.startswith('results/'):
            archive_path = Path(archive_base) / rel_path
        elif rel_path.startswith('script/'):
            archive_path = Path(archive_base) / rel_path
        elif file_path.suffix == '.py':
            # 根據檔案名前綴分類
            name = file_path.name
            if name.startswith('test_'):
                archive_path = Path(archive_base) / 'scripts' / 'test' / name
            elif name.startswith('run_'):
                archive_path = Path(archive_base) / 'scripts' / 'run' / name
            elif name.startswith('solve_'):
                archive_path = Path(archive_base) / 'scripts' / 'solve' / name
            elif name.startswith('clean_'):
                archive_path = Path(archive_base) / 'scripts' / 'clean' / name
            elif name.startswith('compare_'):
                archive_path = Path(archive_base) / 'scripts' / 'compare' / name
            elif name.startswith('analyze_') or name.startswith('generate_'):
                archive_path = Path(archive_base) / 'scripts' / 'analysis' / name
            else:
                archive_path = Path(archive_base) / 'scripts' / name
        elif file_path.suffix == '.sh':
            archive_path = Path(archive_base) / 'scripts' / 'shell' / file_path.name
        elif file_path.suffix == '.md':
            archive_path = Path(archive_base) / 'reports' / file_path.name
        else:
            archive_path = Path(archive_base) / rel_path

        # 創建目標目錄
        archive_path.parent.mkdir(parents=True, exist_ok=True)

        # 移動檔案
        try:
            shutil.move(str(file_path), str(archive_path))
            return True, str(archive_path)
        except Exception as e:
            return False, str(e)

    return False, "Not a file"

def organize_project():
    """整理專案"""
    print("=" * 80)
    print(f"專案整理 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    # 創建 archive 目錄
    create_archive_structure()

    # 統計
    stats = {
        'kept': 0,
        'archived': 0,
        'errors': 0
    }

    archived_files = []

    # 掃描根目錄檔案
    print("\n📁 整理根目錄檔案...")
    root_files = [f for f in Path('.').glob('*') if f.is_file()]
    for file_path in sorted(root_files):
        if should_keep(file_path):
            print(f"  ✅ 保留: {file_path.name}")
            stats['kept'] += 1
        else:
            success, result = move_to_archive(file_path)
            if success:
                print(f"  📦 移動: {file_path.name} → {result}")
                archived_files.append((str(file_path), result))
                stats['archived'] += 1
            else:
                print(f"  ❌ 錯誤: {file_path.name} - {result}")
                stats['errors'] += 1

    # 掃描 datasets 目錄
    print("\n📁 整理 datasets...")
    if Path('datasets').exists():
        for file_path in Path('datasets').rglob('*'):
            if file_path.is_file() and not should_keep(file_path):
                success, result = move_to_archive(file_path)
                if success:
                    print(f"  📦 移動: {file_path} → archive/")
                    archived_files.append((str(file_path), result))
                    stats['archived'] += 1

    # 掃描 results 目錄
    print("\n📁 整理 results...")
    if Path('results').exists():
        for file_path in Path('results').rglob('*'):
            if file_path.is_file() and not should_keep(file_path):
                success, result = move_to_archive(file_path)
                if success:
                    print(f"  📦 移動: {file_path} → archive/")
                    archived_files.append((str(file_path), result))
                    stats['archived'] += 1

    # 掃描 script 目錄
    print("\n📁 整理 script...")
    if Path('script').exists():
        for file_path in Path('script').rglob('*'):
            if file_path.is_file() and not should_keep(file_path):
                success, result = move_to_archive(file_path)
                if success:
                    print(f"  📦 移動: {file_path} → archive/")
                    archived_files.append((str(file_path), result))
                    stats['archived'] += 1

    # 生成報告
    print("\n" + "=" * 80)
    print("整理完成")
    print("=" * 80)
    print(f"保留檔案: {stats['kept']}")
    print(f"歸檔檔案: {stats['archived']}")
    print(f"錯誤: {stats['errors']}")

    # 保存歸檔記錄
    with open('archive/ARCHIVE_LOG.txt', 'w', encoding='utf-8') as f:
        f.write(f"專案整理記錄\n")
        f.write(f"整理時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"="  * 60 + "\n\n")
        f.write(f"統計:\n")
        f.write(f"  保留檔案: {stats['kept']}\n")
        f.write(f"  歸檔檔案: {stats['archived']}\n")
        f.write(f"  錯誤: {stats['errors']}\n\n")
        f.write(f"="  * 60 + "\n")
        f.write(f"歸檔檔案清單:\n\n")
        for orig, archived in archived_files:
            f.write(f"{orig}\n  → {archived}\n\n")

    print(f"\n📝 歸檔記錄已保存至: archive/ARCHIVE_LOG.txt")

if __name__ == '__main__':
    organize_project()
