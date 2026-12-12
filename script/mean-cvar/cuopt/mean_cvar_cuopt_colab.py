#!/usr/bin/env python3
"""
Mean-CVaR cuOpt sliding window — 在 Google Colab GPU 上一行指令重跑

在 WSL（或 Linux/macOS）的 repo 根目錄執行：
    python3 script/mean-cvar/cuopt/mean_cvar_cuopt_colab.py
    python3 script/mean-cvar/cuopt/mean_cvar_cuopt_colab.py --windows 60 120 --gpu L4
    python3 script/mean-cvar/cuopt/mean_cvar_cuopt_colab.py --variant sliding warmstart --dataset russell3000

做法：
  - 模型直接使用本機的 mean_cvar_cuopt_sliding.py / mean_cvar_cuopt_warmstart.py（原封不動帶上去），不另外複製一份
  - sp500：`colab run` 開一台新 VM，資料從 GitHub 下載
  - russell3000（不在 GitHub 上）或 --upload：`colab new` 開 session、`colab upload` 上傳壓縮後的資料、
    `colab exec` 執行，最後 `colab stop`
  - 兩種方式都會確認 Colab 上的資料與本機檔案相同（換行統一為 LF 後比對 sha1）
  - 每個視窗跑完就把 xlsx 經 stdout 傳回本機（斷線也保留已完成的視窗）

需要：colab CLI（uv tool install google-colab-cli）且已登入一次（colab sessions）。
"""

import argparse
import base64
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# colab run / exec 把整支檔案當成 notebook cell 執行，沒有 __file__（Colab 端也用不到這些本機路徑）
HERE = Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
REPO_ROOT = HERE.parents[2] if len(HERE.parents) > 2 else HERE
# variant → (模型腳本, 結果子資料夾, 結果檔名前綴)；兩支腳本的命令列參數相同
VARIANTS = {
    'sliding': ('mean_cvar_cuopt_sliding.py', 'cuopt', 'mean_cvar_cuopt_'),
    'warmstart': ('mean_cvar_cuopt_warmstart.py', 'cuopt_warmstart', 'mean_cvar_cuopt_warmstart_'),
}
GITHUB_RAW = 'https://raw.githubusercontent.com/dreamaker0224/test-cuopt-portfolio/main/'
DATASETS = {
    'sp500': 'datasets/sp500/sp500_30y_daily_returns.csv',
    'russell3000': 'datasets/russell3000/us_stocks_30y_daily_returns.csv',
}
NOT_ON_GITHUB = {'russell3000'}          # .gitignore 排除（>100MB 級），只能上傳
REMOTE_WORK = '/content/work'
REMOTE_UPLOAD = '/content/dataset_upload.csv.gz'
BEGIN, END = '@@FILE_BEGIN@@', '@@FILE_END@@'


def data_sha1(data: bytes) -> str:
    """換行統一成 LF 後的 sha1：Windows checkout 可能是 CRLF，GitHub raw 是 LF"""
    return hashlib.sha1(data.replace(b'\r\n', b'\n')).hexdigest()


def on_colab() -> bool:
    return 'COLAB_RELEASE_TAG' in os.environ or os.path.isdir('/content/sample_data')


def variant_of(filename: str) -> str:
    """由結果檔名判斷 variant（warmstart 的前綴較長，先比對）"""
    for v in sorted(VARIANTS, key=lambda k: -len(VARIANTS[k][2])):
        if filename.startswith(VARIANTS[v][2]):
            return v
    return 'sliding'


# ───────────────────────────── 本機端 ─────────────────────────────

def colab(*a, **kw):
    return subprocess.run(['colab', *a], **kw)


def stream_and_collect(cmd, out_dir: Path, log_path: Path):
    """執行 colab 指令、即時顯示輸出、把 @@FILE@@ 區塊解碼存檔。回傳 (returncode, 已存檔案)"""
    saved, buf, name = [], None, None
    # stderr 一併收進來：colab 的錯誤與 Colab 端 traceback 都要留在 log
    with open(log_path, 'a', encoding='utf-8', buffering=1) as log, \
         subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1) as p:
        for line in p.stdout:
            if line.startswith(BEGIN):
                name, buf = line.split(maxsplit=1)[1].strip(), []
            elif line.startswith(END) and buf is not None:
                fname = Path(name).name
                target = out_dir / VARIANTS[variant_of(fname)][1] / fname
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(base64.b64decode(''.join(buf)))
                saved.append(target)
                print(f'  ✓ 已存 {target}', flush=True)
                log.write(f'[saved {target}]\n')
                buf = name = None
            elif buf is not None:
                buf.append(line.strip())
            else:
                print(line, end='', flush=True)
                log.write(line)
    return p.returncode, saved


def local_main(args):
    variants = list(dict.fromkeys(args.variant))
    models = {}
    for v in variants:
        f = HERE / VARIANTS[v][0]
        src = f.read_text(encoding='utf-8')
        if "lb=-np.inf, name='zeta'" not in src:
            sys.exit(f'{f} 的 ζ 沒有 lb=-np.inf，停止')
        models[v] = base64.b64encode(src.encode('utf-8')).decode('ascii')

    data_path = REPO_ROOT / DATASETS[args.dataset]
    if not data_path.exists():
        sys.exit(f'本機找不到 {data_path}')
    data = data_path.read_bytes()
    data_sha = data_sha1(data)
    upload = args.upload or (args.dataset in NOT_ON_GITHUB and not args.data_url)

    # 確認已登入：未登入時 colab 會在這裡互動式要求貼授權碼（之後 token 會被保存）
    os.environ['PATH'] = f"{os.environ.get('PATH', '')}{os.pathsep}{Path.home() / '.local/bin'}"  # uv 的安裝位置
    try:
        colab('sessions', check=True)
    except FileNotFoundError:
        sys.exit('找不到 colab 指令：uv tool install google-colab-cli')
    except subprocess.CalledProcessError:
        sys.exit('colab 登入失敗')

    stamp = time.strftime('%Y%m%d_%H%M%S')
    out_dir = Path(args.out or REPO_ROOT / f'results/mean-cvar/rerun_{stamp}_zeta_free_{args.dataset}')
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / f'colab_{stamp}.log'

    remote_args = ['--remote', '--dataset', args.dataset, '--data-sha', data_sha,
                   '--variant', *variants, '--model-b64', *[f'{v}:{models[v]}' for v in variants],
                   '--windows', *map(str, args.windows),
                   '--rebalance-days', str(args.rebalance_days), '--time-limit', str(args.time_limit)]
    if not upload:
        remote_args += ['--data-url', args.data_url or GITHUB_RAW + DATASETS[args.dataset]]

    print(f'▶ {"上傳模式" if upload else "colab run"}  gpu={args.gpu}  variants={variants}  '
          f'dataset={args.dataset}  windows={args.windows}')
    print(f'  結果 → {out_dir}\n', flush=True)
    expected = len(variants) * len(args.windows)

    if not upload:
        rc, saved = stream_and_collect(
            ['colab', 'run', '--gpu', args.gpu, '--timeout', str(args.idle_timeout),
             str(Path(__file__).resolve()), *remote_args], out_dir, log_path)
    else:
        session = f'mcvar-{stamp}'
        tmp = Path(tempfile.mkdtemp())
        try:
            if colab('new', '-s', session, '--gpu', args.gpu).returncode != 0:
                sys.exit(f'無法建立 {args.gpu} session')
            gz = tmp / 'data.csv.gz'
            with gzip.open(gz, 'wb', compresslevel=6) as fh:
                fh.write(data)
            print(f'上傳 {data_path.name}（{len(data) / 1e6:.0f} MB，壓縮後 {gz.stat().st_size / 1e6:.0f} MB）', flush=True)
            if colab('upload', '-s', session, str(gz), REMOTE_UPLOAD).returncode != 0:
                sys.exit('上傳資料失敗')
            # colab exec 不能帶參數：在這支檔案前面加上 sys.argv 再送出
            cell = tmp / 'cell.py'
            cell.write_text(f'import sys\nsys.argv = {["mean_cvar_cuopt_colab.py", *remote_args]!r}\n'
                            + Path(__file__).read_text(encoding='utf-8'), encoding='utf-8')
            rc, saved = stream_and_collect(
                ['colab', 'exec', '-s', session, '--timeout', str(args.idle_timeout), '-f', str(cell)],
                out_dir, log_path)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
            print(f'釋放 Colab session {session}', flush=True)
            colab('stop', '-s', session)

    print(f'\n共取回 {len(saved)}/{expected} 個結果檔；log: {log_path}')
    if rc != 0 or len(saved) != expected:
        sys.exit(rc or 1)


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
    work = Path(REMOTE_WORK)
    data_rel = Path(DATASETS[args.dataset])
    (work / data_rel.parent).mkdir(parents=True, exist_ok=True)
    os.chdir(work)

    run_streamed(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'])
    run_streamed([sys.executable, '-m', 'pip', 'install', '--progress-bar', 'off',
                  '--extra-index-url=https://pypi.nvidia.com', *PIP_PACKAGES])

    if args.data_url:
        import urllib.request
        print(f'下載資料 {args.data_url}', flush=True)
        data = urllib.request.urlopen(args.data_url).read()
    else:
        print(f'讀取上傳的資料 {REMOTE_UPLOAD}', flush=True)
        with gzip.open(REMOTE_UPLOAD, 'rb') as fh:
            data = fh.read()
    if data_sha1(data) != args.data_sha:
        raise RuntimeError('Colab 上的資料與本機檔案內容不同，停止')
    data_rel.write_bytes(data)
    print(f'資料 OK（{len(data) / 1e6:.1f} MB，hash 相符）', flush=True)

    models = dict(item.split(':', 1) for item in args.model_b64)
    # 模型在獨立子程序執行（同原本的命令列用法）：pip 剛換過 numpy 等套件，不在這個 kernel 內 import
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='0', PYTHONUNBUFFERED='1')   # Colab 只有 GPU 0
    run_streamed([sys.executable, '-c', 'import cuopt; print("cuOpt", cuopt.__version__)'], env=env)

    failed = []
    for v in dict.fromkeys(args.variant):
        model_name, result_sub, _ = VARIANTS[v]
        model_path = work / model_name
        model_path.write_bytes(base64.b64decode(models[v]))
        out_dir = work / f'results/mean-cvar/{args.dataset}/{result_sub}'
        for w in args.windows:
            print(f'\n######## {v} {w}d ########', flush=True)
            before = set(out_dir.glob('*.xlsx')) if out_dir.exists() else set()
            try:
                run_streamed([sys.executable, str(model_path), str(w), '--dataset', args.dataset,
                              '--rebalance_days', str(args.rebalance_days), '--time_limit', str(args.time_limit)],
                             env=env, cwd=work)
            except Exception as e:  # 一個視窗失敗不影響其他視窗
                print(f'✗ {v} {w}d 失敗: {e!r}', flush=True)
                failed.append(f'{v}/{w}d')
                continue
            new = sorted(set(out_dir.glob('*.xlsx')) - before, key=os.path.getmtime)
            if not new:
                print(f'✗ {v} {w}d 沒有產生結果檔', flush=True)
                failed.append(f'{v}/{w}d')
                continue
            payload = base64.encodebytes(new[-1].read_bytes()).decode('ascii')
            sys.stdout.write(f'{BEGIN} {new[-1].name}\n{payload}{END}\n')
            sys.stdout.flush()
    if failed:
        raise RuntimeError(f'失敗: {failed}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--variant', choices=list(VARIANTS), nargs='+', default=['sliding'],
                    help='sliding: mean_cvar_cuopt_sliding.py；warmstart: mean_cvar_cuopt_warmstart.py；可同時指定')
    ap.add_argument('--dataset', choices=list(DATASETS), default='sp500')
    ap.add_argument('--windows', type=int, nargs='+', default=[60, 120, 240, 600, 1200])
    ap.add_argument('--rebalance-days', type=int, default=20)
    ap.add_argument('--time-limit', type=int, default=1800, help='每期求解時間上限（秒）')
    ap.add_argument('--gpu', default='T4', choices=['T4', 'L4', 'G4', 'A100', 'H100'])
    ap.add_argument('--idle-timeout', type=int, default=2400,
                    help='Colab 端連續多少秒沒有輸出就判定失敗（需大於 --time-limit）')
    ap.add_argument('--out', help='結果資料夾（預設 results/mean-cvar/rerun_<時間>_zeta_free_<dataset>）')
    ap.add_argument('--upload', action='store_true', help='一律上傳本機資料（不從 GitHub 下載）')
    ap.add_argument('--data-url', help='改從這個網址下載資料')
    # 以下由本機端傳給 Colab 端，不需手動指定
    ap.add_argument('--remote', action='store_true', help=argparse.SUPPRESS)
    ap.add_argument('--data-sha', help=argparse.SUPPRESS)
    ap.add_argument('--model-b64', nargs='+', help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.remote:
        if not on_colab():
            sys.exit('--remote 只能在 Colab 上使用')
        remote_main(args)
    else:
        local_main(args)


if __name__ == '__main__':
    main()
