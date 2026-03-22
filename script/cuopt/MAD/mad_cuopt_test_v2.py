import time
import pandas as pd
import numpy as np
import os
from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings

DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns_clean.csv'

def run_russell_debug_v4():
    if not os.path.exists(DATA_FILE): return

    # 1. 數據載入
    df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True).tail(100)
    df = df.dropna(axis=1, how='all').fillna(0)
    
    returns_window = df.tail(60)
    stock_names = returns_window.columns.tolist()
    
    # 縮放 1000 倍
    SCALE = 1000 
    returns_array = returns_window.values * SCALE
    avg_returns = returns_window.mean(axis=0).values * SCALE
    
    T, N = returns_array.shape
    print(f"✅ 數據就緒 (已縮放 {SCALE}x): {N} 支股票 | {T} 天")

    # 2. 參數
    K_MAX = 50
    L_MIN = 0.01
    U_MAX = 0.10
    REQUIRED_RETURN = 0.0005 * SCALE 

    # 3. 建立模型
    problem = Problem("MAD_Linear_Test")

    # 逐一添加變數 (修正之前的錯誤)
    print("💎 正在定義變數...")
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=U_MAX, name=f'w_{i}') for i in range(N)]
    # 將 z 改為 CONTINUOUS 來測試是否能跑通 LP
    z = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=1, name=f'z_{i}') for i in range(N)]
    d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]

    # 目標函數
    problem.setObjective(sum(d) / T, sense=MINIMIZE)

    # 4. 添加限制條件
    print("⚖️ 正在添加限制條件...")
    problem.addConstraint(sum(w) == 1, name='budget')
    problem.addConstraint(sum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN, name='ret')
    problem.addConstraint(sum(z) <= K_MAX, name='card')

    for i in range(N):
        problem.addConstraint(w[i] - (L_MIN * z[i]) >= 0, name=f'l_{i}')
        problem.addConstraint(w[i] - (U_MAX * z[i]) <= 0, name=f'u_{i}')

    # 預先計算差異矩陣減少迴圈負荷
    diff_matrix = returns_array - avg_returns
    for t in range(T):
        portfolio_dev = sum(diff_matrix[t, i] * w[i] for i in range(N))
        problem.addConstraint(d[t] - portfolio_dev >= 0, name=f'dp_{t}')
        problem.addConstraint(d[t] + portfolio_dev >= 0, name=f'dn_{t}')

    # 5. 求解設定
    print(f"🚀 cuOpt 求解中 (全連續線性規劃測試)...")
    settings = SolverSettings()
    settings.set_parameter("time_limit", 120)
    
    # 注意：某些 cuOpt 版本可能不支持手動設 threads 參數，
    # 如果下行報錯請將其註釋掉
    # settings.set_parameter("threads", 1) 

    try:
        problem.solve(settings)
        print(f"🏁 狀態: {problem.Status.name}")
        if "Optimal" in problem.Status.name or "Feasible" in problem.Status.name:
            print(f"最優值: {problem.ObjValue / SCALE:.6f}")
    except Exception as e:
        print(f"❌ 求解過程發生錯誤: {e}")

if __name__ == "__main__":
    run_russell_debug_v4()