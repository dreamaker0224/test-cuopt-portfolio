# GDB commands for tracing MAD cuOpt segfault
# 捕捉 SIGSEGV 並顯示詳細資訊

# Set catchpoint for segmentation fault
catch signal SIGSEGV

# When segfault occurs, print backtrace and info
commands
  echo \n========== SEGFAULT CAUGHT ==========\n
  echo Backtrace:\n
  backtrace
  echo \n
  echo Thread info:\n
  info threads
  echo \n
  echo Registers:\n
  info registers
  echo \n
  echo Shared libraries:\n
  info sharedlibrary
  echo \n
  echo Python frame:\n
  py-bt
  echo \n========================================\n
end

# Continue to let Python's faulthandler also print info
continue

# Run the program
run test_mad_cuopt_gdb.py
