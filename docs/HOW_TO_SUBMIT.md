# cuOpt Bug 提交指南

## ✅ 準備完成

所有材料已準備就緒，可以立即提交！

## 📁 文件結構

```
lingo-to-cuopt-parser/
├── ISSUE_BRIEF.md                    # 📋 精簡版 issue（用於 Forum）
├── cuopt-bug-repo/                   # 📦 完整 GitHub Repository
│   ├── README.md                     # Repo 主頁（漂亮的格式）
│   ├── reproduce_bug.py              # Bug 重現腳本（60秒）
│   ├── generate_synthetic_data.py    # 合成數據生成器
│   ├── DETAILED_ANALYSIS.md          # 完整技術分析
│   ├── logs/                         # 範例日誌
│   │   ├── cuopt_26.2.0_infeasible.log
│   │   └── gurobi_feasible.log
│   ├── comparison/                   # 詳細對比
│   │   └── cuopt_vs_gurobi.md
│   └── push_to_github.sh             # GitHub 推送輔助腳本
└── HOW_TO_SUBMIT.md                  # 本文件
```

## 🚀 提交步驟（推薦方式）

### Step 1: 推送到 GitHub（5 分鐘）

```bash
cd cuopt-bug-repo

# 運行輔助腳本
./push_to_github.sh

# 按照提示操作：
# 1. 在 GitHub 創建 public repo: cuopt-pdlp-infeasibility-bug
# 2. 輸入你的 GitHub username
# 3. 確認推送
```

**或手動推送**：

```bash
cd cuopt-bug-repo

# 在 GitHub 創建 repo 後執行
git remote add origin https://github.com/<your-username>/cuopt-pdlp-infeasibility-bug.git
git branch -M main
git push -u origin main
```

### Step 2: 提交到 NVIDIA Developer Forum（3 分鐘）

1. **前往** https://forums.developer.nvidia.com/
2. **登入**你的 NVIDIA 帳號
3. **選擇類別**: `Acceleration` → `cuOpt`
4. **創建新主題**

#### 標題：
```
[Bug Report] cuOpt PDLP Reports False "MIP Infeasible" on Portfolio Optimization
```

#### 內容：

**方法 A**：複製 `ISSUE_BRIEF.md` 的內容
- 將 `[username]` 替換為你的 GitHub username

**方法 B**：使用以下精簡版：

```markdown
## Bug Summary

cuOpt 26.2.0 PDLP incorrectly reports "MIP Infeasible" for a portfolio
optimization problem that Gurobi solves successfully (verified on identical
problem instance).

## Evidence

**cuOpt**: ❌ Status: Infeasible, Solve Time: 63s
**Gurobi**: ✅ Status: Feasible, Objective: -0.00051630, MIP Gap: 1.21%

## Root Cause

Numerical instability due to wide coefficient range [1e-08, 1e+00].
cuOpt warning: "input problem contains a large range of coefficients"

## Minimal Reproducible Example

Complete MRE with synthetic data:
**GitHub**: https://github.com/<your-username>/cuopt-pdlp-infeasibility-bug

Quick reproduction (takes ~60 seconds):
```bash
pip install --extra-index-url=https://pypi.nvidia.com 'cuopt-cu13==26.2.*'
git clone https://github.com/<your-username>/cuopt-pdlp-infeasibility-bug.git
cd cuopt-pdlp-infeasibility-bug
python generate_synthetic_data.py
python reproduce_bug.py
```

## Questions

1. Is this a known PDLP numerical stability issue?
2. Recommended workaround (settings or reformulation)?
3. Should we avoid PDLP for portfolio optimization?
4. Fix timeline?

## Impact

Blocks cuOpt usage for large-scale financial optimization (1200+ periods).

---

**Full Details**: See GitHub repo for logs, comparison, and technical analysis.
**Environment**: cuOpt 26.2.0, CUDA 13.0, RTX 5060 Ti
```

5. **發布**主題

## 📊 你已經準備的證據

### 主要證據：
- ✅ **Bug 重現**：合成數據 + 真實數據
- ✅ **Gurobi 對比**：證明問題確實可行
- ✅ **版本測試**：26.2.0 + 25.10.1 都有問題
- ✅ **根本原因**：數值不穩定（係數範圍過大）
- ✅ **次要問題**：Root LP 失敗後浪費 86% 時間

### 文檔完整性：
- ✅ 精簡版 issue（Forum 友好）
- ✅ 完整技術分析（專家級別）
- ✅ MRE（完全可重現）
- ✅ 範例日誌（cuOpt + Gurobi）
- ✅ 詳細對比（並排分析）

## 🎯 預期結果

### NVIDIA 可能的回應：

#### 回應 1: 確認 Bug（最好）
```
感謝報告！這確實是 PDLP 的已知數值穩定性問題。
我們正在開發修復版本，預計在 26.4.0 發布。

暫時的 workaround：
1. 將數據縮放到 [1e-04, 1e+00] 範圍
2. 或使用其他求解器方法
```

#### 回應 2: 要求更多資訊
```
感謝報告。能否提供：
1. 完整的模型 MPS 檔案
2. 更多的求解器日誌
3. 其他測試案例
```

**你的準備**：已經有完整的日誌和 MRE，可以立即提供。

#### 回應 3: 提供 Workaround
```
這是數值精度問題。建議：
1. 重新縮放約束矩陣
2. 使用 PDLPSolverMode.Stable1
3. 調整容差參數
```

**你的行動**：測試建議的設定並回報結果。

## ⏱️ 時間估計

- **GitHub 推送**: 5 分鐘
- **Forum 發布**: 3 分鐘
- **NVIDIA 回應**: 2-5 個工作天
- **總時間**: < 10 分鐘（你的部分）

## 📋 發布前檢查清單

- [ ] GitHub repo 已創建並設為 public
- [ ] 所有文件已推送到 GitHub
- [ ] GitHub repo 可以正常訪問（試著在無痕視窗開啟）
- [ ] ISSUE_BRIEF.md 中的 `[username]` 已替換
- [ ] Forum 帳號已登入
- [ ] 準備好回答可能的後續問題

## 🆘 常見問題

**Q: 需要提供真實財務數據嗎？**
A: 不需要。合成數據已經完美重現問題。

**Q: GitHub repo 一定要 public 嗎？**
A: 是的。讓 NVIDIA 工程師可以直接存取。

**Q: 如果 NVIDIA 說這不是 bug 怎麼辦？**
A: 你有 Gurobi 的證據證明問題可行，可以堅持這是 cuOpt 的問題。

**Q: 需要多久才會有回應？**
A: 通常 2-5 個工作天。如果 1 週沒回應，可以禮貌地 bump 主題。

## ✅ 準備提交了嗎？

執行：
```bash
cd cuopt-bug-repo
./push_to_github.sh
```

然後前往 https://forums.developer.nvidia.com/ 發布！

---

**祝你順利！🚀**

如有問題，可以參考：
- `ISSUE_BRIEF.md` - 精簡版 issue
- `cuopt-bug-repo/README.md` - GitHub 主頁
- `cuopt-bug-repo/DETAILED_ANALYSIS.md` - 完整技術分析
