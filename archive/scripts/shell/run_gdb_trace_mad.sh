#!/bin/bash
# Run MAD cuOpt test under gdb to trace segfault

echo "========================================="
echo "GDB Trace - MAD cuOpt Segfault Analysis"
echo "========================================="
echo ""
echo "開始時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# Make sure script is executable
chmod +x test_mad_cuopt_gdb.py

# Output file
OUTPUT_FILE="gdb_trace_mad_output.txt"

echo "運行 gdb trace，輸出將保存到: $OUTPUT_FILE"
echo ""

# Run with gdb
# -x: execute commands from file
# -batch: batch mode (exit after commands)
# --args: pass arguments to program
gdb -x gdb_trace_mad.gdb --args python3 test_mad_cuopt_gdb.py 2>&1 | tee "$OUTPUT_FILE"

echo ""
echo "========================================="
echo "GDB Trace 完成"
echo "結束時間: $(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================="
echo ""
echo "檢查輸出檔案: $OUTPUT_FILE"
