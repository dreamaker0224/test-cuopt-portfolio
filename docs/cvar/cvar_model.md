# Mean-CVaR Portfolio Optimization Model

## 4.1 模型目標

Mean-CVaR 投資組合優化模型採用 Rockafellar and Uryasev (2000) 提出的線性化方法，在最大化預期報酬的同時控制投資組合的尾部風險。

## 4.2 數學模型

### 符號定義

- $i \in \{1, \ldots, N\}$: 資產索引
- $t \in \{1, \ldots, T\}$: 歷史情境索引
- $r_{it}$: 資產 $i$ 在情境 $t$ 的報酬率
- $\mu_i = \frac{1}{T}\sum_{t=1}^{T} r_{it}$: 資產 $i$ 的預期報酬
- $w_i$: 資產 $i$ 的投資權重（決策變數）
- $\zeta$: VaR 門檻值（決策變數）
- $u_t$: 超額損失輔助變數（決策變數）
- $\alpha$: CVaR 信賴水準（本研究設定為 0.95）
- $\lambda$: 風險趨避係數

### 目標函數

$$\min_{w, \zeta, u} \quad -\sum_{i=1}^{N} \mu_i w_i + \lambda \left( \zeta + \frac{1}{(1-\alpha)T} \sum_{t=1}^{T} u_t \right)$$

**說明**: 第一項為預期報酬（取負號），第二項為 CVaR 風險懲罰項。

### 約束條件

**CVaR 輔助約束**:

$$u_t + \sum_{i=1}^{N} r_{it} w_i + \zeta \geq 0, \quad \forall t$$

$$u_t \geq 0, \quad \forall t$$

**預算約束**:

$$\sum_{i=1}^{N} w_i = 1$$

**部位限制**:

$$0 \leq w_i \leq 0.4, \quad \forall i$$

**最低報酬約束（選用）**:

$$\sum_{i=1}^{N} \mu_i w_i \geq r_{\min}$$

## 4.3 參數設定

| 參數 | 數值 | 說明 |
|------|------|------|
| $\alpha$ | 0.95 | CVaR 信賴水準 |
| $\lambda$ | 1.0 | 風險趨避係數 |
| $w_{\max}$ | 0.4 | 單一資產最大權重 |
| $r_{\min}$ | 0.0001 | 最低要求報酬率 |
| $T$ | 60, 120, 240, 600, 1200 | 訓練窗口（交易日） |
| $N$ | 2,009 | 資產數量（Russell 3000） |

## 4.4 模型特性

- **問題類型**: 線性規劃（LP）
- **變數數量**: $N + T + 1$ (權重 + 輔助變數 + VaR)
- **約束數量**: $2T + 3$
- **優勢**: 捕捉尾部風險、線性規劃易於求解、無需分配假設

## 4.5 問題規模

| 窗口 | 約束數量 | 變數數量 | 非零元素（估計） |
|------|---------|---------|----------------|
| 60d | 62 | 2,070 | ~124,000 |
| 120d | 122 | 2,130 | ~245,000 |
| 240d | 242 | 2,250 | ~485,000 |
| 600d | 602 | 2,610 | ~1,210,000 |
| 1200d | 1,202 | 3,210 | ~2,420,000 |

## 參考文獻

- Rockafellar, R. T., & Uryasev, S. (2000). Optimization of conditional value-at-risk. *Journal of Risk*, 2, 21-42.
- Rockafellar, R. T., & Uryasev, S. (2002). Conditional value-at-risk for general loss distributions. *Journal of Banking & Finance*, 26(7), 1443-1471.
