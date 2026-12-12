#!/usr/bin/env python3
"""
Mean-CVaR cuOpt sliding window — 在 Google Colab GPU 上一行指令重跑

在 WSL（或 Linux/macOS）的 repo 根目錄執行：
    python3 script/mean-cvar/cuopt/mean_cvar_cuopt_colab.py
    python3 script/mean-cvar/cuopt/mean_cvar_cuopt_colab.py --windows 60 120 --gpu L4
    python3 script/mean-cvar/cuopt/mean_cvar_cuopt_colab.py --variant warmstart

本機模式會呼叫 `colab run` 把這支檔案送上一台新的 Colab GPU VM：
  - 模型直接使用本機的 mean_cvar_cuopt_sliding.py 或 mean_cvar_cuopt_warmstart.py（原封不動帶上去），不另外複製一份
  - 資料從 GitHub 下載，並確認內容與本機檔案相同（換行統一為 LF 後比對 sha1）
  - 每個視窗跑完就把 xlsx 經 stdout 傳回，存到 --out（斷線也保留已完成的視窗）
  - 結束後 colab run 會自動釋放 VM

需要：colab CLI（uv tool install google-colab-cli）且已登入一次（colab sessions）。
"""

import argparse
import base64
import hashlib
import io
import os
import subprocess
import sys
import time
from pathlib import Path

# colab run 把整支檔案當成 notebook cell 執行，沒有 __file__（Colab 端也用不到這些本機路徑）
HERE = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
REPO_ROOT = HERE.parents[2] if len(HERE.parents) > 2 else HERE
# variant → (模型腳本, 該腳本寫入的結果子資料夾)；兩支腳本的命令列參數相同
VARIANTS = {
    'sliding': ('mean_cvar_cuopt_sliding.py', 'cuopt'),
    'warmstart': ('mean_cvar_cuopt_warmstart.py', 'cuopt_warmstart'),
}
GITHUB_RAW = 'https://raw.githubusercontent.com/dreamaker0224/test-cuopt-portfolio/main/'
DATASETS = {
    'sp500': 'datasets/sp500/sp500_30y_daily_returns.csv',
    'russell3000': 'datasets/russell3000/us_stocks_30y_daily_returns.csv',
}
BEGIN, END = '@@FILE_BEGIN@@', '@@FILE_END@@'


def data_sha1(data: bytes) -> str:
    """換行統一成 LF 後的 sha1：Windows checkout 可能是 CRLF，GitHub raw 是 LF"""
    return hashlib.sha1(data.replace(b'\r\n', b'\n')).hexdigest()


def on_colab() -> bool:
    return 'COLAB_RELEASE_TAG' in os.environ or os.path.isdir('/content/sample_data')


# ───────────────────────────── 本機端 ─────────────────────────────

def local_main(args):
    model_file = HERE / VARIANTS[args.variant][0]
    src = model_file.read_text(encoding='utf-8')
    if "lb=-np.inf, name='zeta'" not in src:
        sys.exit(f'{model_file} 的 ζ 沒有 lb=-np.inf，停止')

    data_path = REPO_ROOT / DATASETS[args.dataset]
    if not data_path.exists():
        sys.exit(f'本機找不到 {data_path}，無法確認資料版本')
    data_url = args.data_url or GITHUB_RAW + DATASETS[args.dataset]
    data_sha = data_sha1(data_path.read_bytes())

    # 確認已登入：未登入時 colab 會在這裡互動式要求貼授權碼（之後 token 會被保存）
    os.environ['PATH'] = f"{os.environ.get('PATH', '')}{os.pathsep}{Path.home() / '.local/bin'}"  # uv 的安裝位置
    try:
        subprocess.run(['colab', 'sessions'], check=True)
    except FileNotFoundError:
        sys.exit('找不到 colab 指令：uv tool install google-colab-cli')
    except subprocess.CalledProcessError:
        sys.exit('colab 登入失敗')

    stamp = time.strftime('%Y%m%d_%H%M%S')
    suffix = '' if args.variant == 'sliding' else f'_{args.variant}'
    out_dir = Path(args.out or REPO_ROOT / f'results/mean-cvar/rerun_{stamp}_zeta_free{suffix}') / args.dataset
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / f'colab_{stamp}.log'

    cmd = ['colab', 'run', '--gpu', args.gpu, '--timeout', str(args.idle_timeout),
           str(Path(__file__).resolve()), '--remote',
           '--variant', args.variant, '--dataset', args.dataset, '--data-url', data_url, '--data-sha', data_sha,
           '--model-b64', base64.b64encode(src.encode('utf-8')).decode('ascii'),
           '--windows', *map(str, args.windows),
           '--rebalance-days', str(args.rebalance_days), '--time-limit', str(args.time_limit)]
    print(f'▶ colab run --gpu {args.gpu}  model={model_file.name}  dataset={args.dataset}  windows={args.windows}')
    print(f'  結果 → {out_dir}\n')

    saved, buf, name = [], None, None
    # stderr 一併收進來：colab 的錯誤與 Colab 端 traceback 都要留在 log
    with open(log_path, 'w', encoding='utf-8', buffering=1) as log, \
         subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1) as p:
        for line in p.stdout:
            if line.startswith(BEGIN):
                name, buf = line.split(maxsplit=1)[1].strip(), []
            elif line.startswith(END) and buf is not None:
                target = out_dir / Path(name).name
                target.write_bytes(base64.b64decode(''.join(buf)))
                saved.append(target)
                print(f'  ✓ 已存 {target}')
                log.write(f'[saved {target}]\n')
                buf = name = None
            elif buf is not None:
                buf.append(line.strip())
            else:
                print(line, end='', flush=True)
                log.write(line)
    print(f'\n共取回 {len(saved)}/{len(args.windows)} 個結果檔；log: {log_path}')
    if p.returncode != 0 or len(saved) != len(args.windows):
        sys.exit(p.returncode or 1)


# ───────────────────────────── Colab 端 ─────────────────────────────

# cuOpt 26.02 連結的是 libcudss.so.0；pip 預設會裝到 cuDSS 1.0（只有 libcudss.so.1），必須鎖在 1.0 以下
PIP_PACKAGES = ['cuopt-cu13==26.2.*', 'nvidia-cudss-cu13<1', 'openpyxl']


def run_streamed(cmd, **kw):
    """在 Colab kernel 內執行子程序並把輸出印出來（kernel 不會轉送子程序直接寫到 fd 的輸出）"""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **kw)
    for line in p.stdout:
        print(line, end='', flush=True)
    if p.wait() != 0:
        raise RuntimeError(f'指令失敗 (exit {p.returncode}): {" ".join(cmd[:6])}')


def remote_main(args):
    try:
        _remote_main(args)
    except BaseException:
        import traceback
        print('\n===== Colab 端錯誤 =====\n' + traceback.format_exc(), flush=True)
        raise


def _remote_main(args):
    import urllib.request

    work = Path('/content/work')
    (work / Path(DATASETS[args.dataset]).parent).mkdir(parents=True, exist_ok=True)
    os.chdir(work)

    run_streamed(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'])
    run_streamed([sys.executable, '-m', 'pip', 'install', '--progress-bar', 'off',
                  '--extra-index-url=https://pypi.nvidia.com', *PIP_PACKAGES])

    print(f'下載資料 {args.data_url}', flush=True)
    data = urllib.request.urlopen(args.data_url).read()
    if data_sha1(data) != args.data_sha:
        raise RuntimeError('下載的資料與本機檔案內容不同，停止')
    Path(DATASETS[args.dataset]).write_bytes(data)
    print(f'資料 OK（{len(data) / 1e6:.1f} MB，hash 相符）', flush=True)

    model_name, result_sub = VARIANTS[args.variant]
    model_path = work / model_name
    model_path.write_bytes(base64.b64decode(args.model_b64))
    # 模型在獨立子程序執行（同原本的命令列用法）：pip 剛換過 numpy 等套件，不在這個 kernel 內 import
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='0', PYTHONUNBUFFERED='1')   # Colab 只有 GPU 0
    run_streamed([sys.executable, '-c', 'import cuopt; print("cuOpt", cuopt.__version__)'], env=env)

    out_dir = work / f'results/mean-cvar/{args.dataset}/{result_sub}'
    failed = []
    for w in args.windows:
        before = set(out_dir.glob('*.xlsx')) if out_dir.exists() else set()
        try:
            run_streamed([sys.executable, str(model_path), str(w), '--dataset', args.dataset,
                          '--rebalance_days', str(args.rebalance_days), '--time_limit', str(args.time_limit)],
                         env=env, cwd=work)
        except Exception as e:  # 一個視窗失敗不影響其他視窗
            print(f'✗ {w}d 失敗: {e!r}', flush=True)
            failed.append(w)
            continue
        new = sorted(set(out_dir.glob('*.xlsx')) - before, key=os.path.getmtime)
        if not new:
            print(f'✗ {w}d 沒有產生結果檔', flush=True)
            failed.append(w)
            continue
        payload = base64.encodebytes(new[-1].read_bytes()).decode('ascii')
        sys.stdout.write(f'{BEGIN} {new[-1].name}\n{payload}{END}\n')
        sys.stdout.flush()
    if failed:
        raise RuntimeError(f'失敗的視窗: {failed}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--variant', choices=list(VARIANTS), default='sliding',
                    help='sliding: mean_cvar_cuopt_sliding.py；warmstart: mean_cvar_cuopt_warmstart.py')
    ap.add_argument('--dataset', choices=list(DATASETS), default='sp500')
    ap.add_argument('--windows', type=int, nargs='+', default=[60, 120, 240, 600, 1200])
    ap.add_argument('--rebalance-days', type=int, default=20)
    ap.add_argument('--time-limit', type=int, default=1800, help='每期求解時間上限（秒）')
    ap.add_argument('--gpu', default='T4', choices=['T4', 'L4', 'G4', 'A100', 'H100'])
    ap.add_argument('--idle-timeout', type=int, default=2400,
                    help='Colab 端連續多少秒沒有輸出就判定失敗（需大於 --time-limit）')
    ap.add_argument('--out', help='結果資料夾（預設 results/mean-cvar/rerun_<時間>_zeta_free[_warmstart]）')
    ap.add_argument('--data-url', help='資料下載網址（russell3000 不在 GitHub 上，需自行提供）')
    # 以下由本機端傳給 Colab 端，不需手動指定
    ap.add_argument('--remote', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--data-sha', help=argparse.SUPPRESS)
    ap.add_argument('--model-b64', help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.remote:
        if not on_colab():
            sys.exit('--remote 只能在 Colab 上使用')
        remote_main(args)
    else:
        local_main(args)


if __name__ == '__main__':
    main()
