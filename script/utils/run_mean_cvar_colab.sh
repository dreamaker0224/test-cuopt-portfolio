#!/usr/bin/env bash
# Mean-CVaR cuOpt 在 Google Colab GPU 上重跑（透過官方 Colab CLI）
#
# Colab CLI 只支援 Linux/macOS，Windows 請在 WSL 內執行：
#   wsl -d Ubuntu --cd /mnt/c/NCNU/im/lab/test-cuopt-portfolio bash script/utils/run_mean_cvar_colab.sh [OUT_DIR]
#
# 事前準備（只需一次，在 WSL 內）：
#   uv tool install google-colab-cli      # 沒有 uv：curl -LsSf https://astral.sh/uv/install.sh | sh
#   colab sessions                        # 第一次會跑 OAuth 登入，貼上瀏覽器給的授權碼
#
# 可用環境變數覆寫：
#   GPU=T4                       Colab GPU 類型（T4 / L4 / A100 / H100 / G4）
#   DATASETS="sp500 russell3000" 要跑的資料集；本機沒有該資料檔時自動跳過
#   WINDOWS="60 120 240 600 1200"
#   KEEP=1                       跑完不釋放 runtime（之後要自己 colab stop -s <session>）

set -euo pipefail

GPU="${GPU:-T4}"
DATASETS="${DATASETS:-sp500 russell3000}"
WINDOWS="${WINDOWS:-60 120 240 600 1200}"
KEEP="${KEEP:-0}"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="${1:-results/mean-cvar/rerun_${STAMP}_zeta_free}"
SESSION="mcvar-${STAMP}"
REMOTE=/content/work
SCRIPT_REL=script/mean-cvar/cuopt/mean_cvar_cuopt_sliding.py

declare -A DATA_FILE=(
  [sp500]=datasets/sp500/sp500_30y_daily_returns.csv
  [russell3000]=datasets/russell3000/us_stocks_30y_daily_returns.csv
)

cd "$(dirname "$0")/../.."   # repo 根目錄
# 從 Windows 用 wsl ... bash 呼叫時不會載入 .bashrc，uv 裝的 colab 在 ~/.local/bin
[[ ":$PATH:" == *":$HOME/.local/bin:"* ]] || export PATH="$HOME/.local/bin:$PATH"
command -v colab >/dev/null || { echo "找不到 colab 指令，請先 uv tool install google-colab-cli" >&2; exit 1; }
grep -q "lb=-np.inf, name='zeta'" "$SCRIPT_REL" || { echo "$SCRIPT_REL 的 ζ 還沒有 lb=-np.inf，停止" >&2; exit 1; }

# 只保留本機有資料的資料集
RUN_DATASETS=()
for ds in $DATASETS; do
  if [[ -f "${DATA_FILE[$ds]}" ]]; then RUN_DATASETS+=("$ds")
  else echo "⚠ 本機沒有 ${DATA_FILE[$ds]}，跳過 $ds"; fi
done
[[ ${#RUN_DATASETS[@]} -gt 0 ]] || { echo "沒有可跑的資料集" >&2; exit 1; }

# colab exec 若支援 --timeout，關掉閒置逾時（求解期間可能一段時間沒有輸出）
EXEC_OPTS=()
colab exec --help 2>/dev/null | grep -q -- '--timeout' && EXEC_OPTS+=(--timeout 0)

TMP="$(mktemp -d)"
mkdir -p "$OUT_DIR/logs"
LOG="$OUT_DIR/logs/colab_${STAMP}.log"
echo "session=$SESSION gpu=$GPU datasets=${RUN_DATASETS[*]} windows=$WINDOWS out=$OUT_DIR" | tee "$LOG"

cleanup() {
  rm -rf "$TMP"
  if [[ "$KEEP" == "1" ]]; then
    echo "KEEP=1：runtime 保留中，用完請執行 colab stop -s $SESSION（閒置也會消耗運算單元）"
  else
    echo "釋放 Colab runtime $SESSION"; colab stop -s "$SESSION" || true
  fi
}

# ---- 1. 建立 GPU runtime ----
colab new -s "$SESSION" --gpu "$GPU" 2>&1 | tee -a "$LOG"
trap cleanup EXIT

# ---- 2. 安裝 cuOpt、建立目錄 ----
cat > "$TMP/setup.py" <<PY
import os, subprocess, sys
for d in ['$REMOTE/script/mean-cvar/cuopt', '$REMOTE/datasets/sp500', '$REMOTE/datasets/russell3000']:
    os.makedirs(d, exist_ok=True)
subprocess.run(['nvidia-smi'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '--progress-bar', 'off',
                '--extra-index-url=https://pypi.nvidia.com', 'cuopt-cu12==26.2.*', 'openpyxl'], check=True)
out = subprocess.run([sys.executable, '-c',
    'import cuopt; from cuopt.linear_programming.problem import Problem; print("cuOpt", cuopt.__version__, "OK")'],
    capture_output=True, text=True)
print(out.stdout, out.stderr)
if out.returncode != 0:
    raise RuntimeError('cuOpt import 失敗')
PY
colab exec -s "$SESSION" "${EXEC_OPTS[@]}" -f "$TMP/setup.py" 2>&1 | tee -a "$LOG"

# ---- 3. 上傳程式與資料 ----
colab upload -s "$SESSION" "$SCRIPT_REL" "$REMOTE/$SCRIPT_REL" 2>&1 | tee -a "$LOG"
for ds in "${RUN_DATASETS[@]}"; do
  echo "上傳 ${DATA_FILE[$ds]} ($(du -h "${DATA_FILE[$ds]}" | cut -f1))" | tee -a "$LOG"
  colab upload -s "$SESSION" "${DATA_FILE[$ds]}" "$REMOTE/${DATA_FILE[$ds]}" 2>&1 | tee -a "$LOG"
done

# ---- 4. 逐一跑每個資料集 × 視窗，跑完立刻下載結果 ----
FAILED=()
for ds in "${RUN_DATASETS[@]}"; do
  mkdir -p "$OUT_DIR/$ds"
  for w in $WINDOWS; do
    echo -e "\n▶ $ds ${w}d" | tee -a "$LOG"
    cat > "$TMP/run.py" <<PY
import glob, os, subprocess, sys
env = dict(os.environ, CUDA_VISIBLE_DEVICES='0', PYTHONUNBUFFERED='1')
p = subprocess.Popen([sys.executable, '$SCRIPT_REL', '$w', '--dataset', '$ds'], cwd='$REMOTE', env=env,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for line in p.stdout:
    print(line, end='', flush=True)
p.wait()
files = sorted(glob.glob('$REMOTE/results/mean-cvar/$ds/cuopt/mean_cvar_cuopt_${w}d_*.xlsx'), key=os.path.getmtime)
if p.returncode != 0 or not files:
    raise RuntimeError(f'$ds ${w}d 失敗 (exit {p.returncode})')
print('@@RESULT@@', files[-1])
PY
    WLOG="$OUT_DIR/logs/mean_cvar_cuopt_${ds}_${w}d.log"
    if colab exec -s "$SESSION" "${EXEC_OPTS[@]}" -f "$TMP/run.py" 2>&1 | tr -d '\r' | tee "$WLOG" | tee -a "$LOG" \
       && RES="$(grep -o '@@RESULT@@ .*' "$WLOG" | tail -1 | cut -d' ' -f2)" && [[ -n "$RES" ]]; then
      if colab download -s "$SESSION" "$RES" "$OUT_DIR/$ds/$(basename "$RES")" 2>&1 | tee -a "$LOG" \
         && [[ -s "$OUT_DIR/$ds/$(basename "$RES")" ]]; then
        echo "✓ $OUT_DIR/$ds/$(basename "$RES")" | tee -a "$LOG"
      else
        echo "✗ $ds ${w}d 已跑完但下載失敗：$RES（可用 KEEP=1 重跑後手動 colab download）" | tee -a "$LOG"
        FAILED+=("$ds/${w}d(download)")
      fi
    else
      echo "✗ $ds ${w}d 失敗，見 $WLOG" | tee -a "$LOG"; FAILED+=("$ds/${w}d")
    fi
  done
done

echo -e "\n完成。結果：$OUT_DIR" | tee -a "$LOG"
if [[ ${#FAILED[@]} -gt 0 ]]; then
  echo "失敗：${FAILED[*]}" | tee -a "$LOG"; exit 1
fi
