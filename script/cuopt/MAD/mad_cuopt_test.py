import time
import pandas as pd
import numpy as np
import os
from cuopt.linear_programming.problem import Problem, INTEGER, CONTINUOUS, MINIMIZE
from cuopt.linear_programming.solver_settings import SolverSettings

# 檔案路徑
DATA_FILE = 'datasets/russell3000/us_stocks_30y_daily_returns.csv'

def run_russell_60d_test():
    if not os.path.exists(DATA_FILE):
        print(f"❌ 找不到檔案: {DATA_FILE}")
        return

    # --- 1. 快速載入數據 ---
    print(f"📂 讀取數據中...")
    # 只讀取最後 100 筆來節省 IO 時間，再從中取 60 筆
    df = pd.read_csv(DATA_FILE, index_col=0, parse_dates=True).tail(100)
    df = df.dropna(axis=1, how='all').fillna(0)
    
    # 設定 60 天視窗
    test_window = 60
    returns_window = df.tail(test_window)
    
    stock_names = returns_window.columns.tolist()
    returns_array = returns_window.values
    avg_returns = returns_window.mean(axis=0).values
    
    T, N = returns_array.shape
    print(f"✅ 數據就緒: {N} 支股票 | 視窗長度: {T} 天")

    # --- 2. 優化參數 ---
    K_MAX = 50              # 限制選股 50 檔
    L_MIN = 0.01            # 最低持倉 1%
    U_MAX = 0.10            # 最高持倉 10%
    REQUIRED_RETURN = 0.0005 # 目標日回報

    # --- 3. 建立 cuOpt 模型 ---
    print(f"🏗️ 構建 MAD 模型 (N={N}, T={T})...")
    problem = Problem("MAD_Russell_60d")

    # 定義變數
    w = [problem.addVariable(vtype=CONTINUOUS, lb=0, ub=U_MAX, name=f'w_{i}') for i in range(N)]
    z = [problem.addVariable(vtype=INTEGER, lb=0, ub=1, name=f'z_{i}') for i in range(N)]
    d = [problem.addVariable(vtype=CONTINUOUS, lb=0, name=f'd_{t}') for t in range(T)]

    # 目標函數
    problem.setObjective(sum(d) / T, sense=MINIMIZE)

    # --- 4. 約束條件 ---
    problem.addConstraint(sum(w) == 1, name='budget')
    problem.addConstraint(sum(avg_returns[i] * w[i] for i in range(N)) >= REQUIRED_RETURN, name='return')
    problem.addConstraint(sum(z) <= K_MAX, name='cardinality')

    for i in range(N):
        problem.addConstraint(w[i] >= L_MIN * z[i], name=f'l_{i}')
        problem.addConstraint(w[i] <= U_MAX * z[i], name=f'u_{i}')

    # 絕對值線性化約束
    # 使用矩陣運算加速係數準備
    diff_matrix = returns_array - avg_returns
    for t in range(T):
        # d_t >= Σ (r_it - μ_i) * w_i
        portfolio_dev = sum(diff_matrix[t, i] * w[i] for i in range(N))
        problem.addConstraint(d[t] >= portfolio_dev, name=f'dp_{t}')
        problem.addConstraint(d[t] + portfolio_dev >= 0, name=f'dn_{t}')

    # --- 5. 求解 ---
    print(f"🚀 cuOpt GPU 求解中...")
    start_time = time.time()
    
    settings = SolverSettings()
    settings.set_parameter("time_limit", 180) # 縮短至 3 分鐘測試
    problem.solve(settings)
    
    solve_time = time.time() - start_time

    # --- 6. 結果 ---
    print("\n" + "="*40)
    print(f"🏁 測試完成 | 狀態: {problem.Status.name}")
    print(f"⏱️ 求解耗時: {solve_time:.2f} 秒")

    if "Optimal" in problem.Status.name or "Feasible" in problem.Status.name:
        weights = [w[i].getValue() for i in range(N)]
        selected = [(stock_names[i], weights[i]) for i in range(N) if weights[i] > 1e-4]
        print(f"📈 預期 MAD: {problem.ObjValue:.6f}")
        print(f"選中股票數: {len(selected)}")
        print("前 5 大持倉:")
        for name, weight in sorted(selected, key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {name}: {weight:.2%}")
    else:
        print("❌ 未找到可行解 (可能 REQUIRED_RETURN 設定過高)")
    print("="*40)

if __name__ == "__main__":
    run_russell_60d_test()