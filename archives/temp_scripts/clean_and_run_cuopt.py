#!/usr/bin/env python3
"""
清理 GPU 資源後重啟執行
"""
import os
import gc
import sys

print("=" * 80)
print("  清理 GPU 資源")
print("=" * 80)

# Force garbage collection
gc.collect()
print("✅ Python garbage collection 完成")

# Try to clear CUDA cache if available
try:
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        print("✅ PyTorch CUDA cache 清理完成")
except ImportError:
    print("⚠️  PyTorch 未安裝，跳過")

# Set CUDA device
os.environ['CUDA_VISIBLE_DEVICES'] = '1'
print(f"✅ 設定使用 GPU: {os.environ['CUDA_VISIBLE_DEVICES']}")

# Wait a bit
import time
time.sleep(2)

print("=" * 80)
print()

# Now run the actual script
if len(sys.argv) < 3:
    print("Usage: python3 clean_and_run.py START_PERIOD NUM_PERIODS")
    sys.exit(1)

start_period = sys.argv[1]
num_periods = sys.argv[2]

print(f"啟動執行: Period {start_period}, 數量: {num_periods}")
print()

import subprocess
cmd = f"python3 script/cuopt/omega_cuopt_resume_from_crash.py {start_period} {num_periods}"
subprocess.run(cmd, shell=True)
