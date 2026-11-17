# Stochastic Forecasting of NVIDIA (NVDA) Under Leadership and Regulatory Stress: A 1,000,000-Path Monte Carlo Study with GARCH Volatility, Scheduled Earnings Jumps and Black-Swan Processes

**Author:** G Dhanesh Sabaratnam, research scientist role · **Engineering:** Python 3.13 / R 4.5 · **Model version:** v3 (after independent review) · **Valuation date:** 13 November 2026 (close **$162.85**) · **Report date:** 15 November 2026

> **Disclaimer.** This is a quantitative research study of a probability distribution under explicit assumptions. It is not personalised investment advice, and the author is not acting as a licensed financial adviser.

---

## Latest update: re-run on the 16 November 2026 close (earnings eve)

The full pipeline (Python 1M paths, backtest, R engine, fable, earnings scenarios) was re-run on 17 Nov 2026, before the US open, with two inputs changed and **no model changes**:

* **Valuation:** the 16 Nov close of **$156.14**, down 4.1% on the day and 35% from the $239.24 high.
* **Options-implied earnings move:** cut from 9.6% to **8.5%**, the middle of the report-specific estimates on 16–17 Nov ([Cboe via Invezz](https://invezz.com/news/2026/11/17/nvidia-stock-faces-a-300-billion-earnings-gamble-as-options-signal-8-swing/) ~8%, [BigGo](https://finance.biggo.com/news/e3955735-3864-4d91-9410-1bb343753cb8) 8.27%, [TipRanks](https://www.tipranks.com/news/article/nvidia-reports-q3-earnings-tomorrow-options-traders-brace-for-an-8-83-move-in-nvda-stock) 8.83%).

The report is still pending (after the close on 17 Nov), so its reaction now lands on **step 2** (18 Nov).

**Flagship forecast (1,000,000 paths), compared with the 13 Nov run:**

| Horizon | Median (13 Nov run) | **Median (16 Nov run)** | 90% interval | P(above $156.14) |
|---|---|---|---|---|
| 1 month (16 Dec 2026) | $164.9 | **$158.4** | $107.9 – $219.7 | 52.9% |
| 3 months (18 Feb 2027) | $172.1 | **$165.0** | $90.0 – $263.1 | 57.4% |
| 6 months (19 May 2027) | $181.8 | **$174.2** | $76.6 – $324.4 | 60.6% |
| 12 months (17 Nov 2027) | $201.6 | **$192.4** | $61.4 – $460.8 | 64.2% |

**What changed:**

* **Medians moved down about 4%,** in line with the lower starting price. Relative to the new price, the distribution is essentially unchanged, because the drift (32.9% ± 12.4%) and the volatility state (conditional vol 69%; 96% probability of the stress regime) barely moved.
* **Path risk rose,** because the stock starts closer to the thresholds:
  * P(touch $120 within 12 months): 46% → **51%**;
  * P(touch $100): 29% → 33%;
  * median drawdown 39%;
  * P(any black-swan event): 35%.
* **The earnings event:**
  * the model's mean absolute move is **8.5%**, matching the implied move;
  * median move 6.5%;
  * P(\|move\| > 10%) = 31%;
  * 5–95% range −17% to +19%.
* **Conditional on the earnings reaction (6-month median, P(up in 12m)):**

| −20% | −12% | −6% | 0% | +6% | +12% | +20% |
|---|---|---|---|---|---|---|
| $140, 50% | $154, 56% | $165, 61% | $175, 65% | $186, 68% | $196, 72% | $211, 75% |

* **Drift scenarios (12-month median, P(up)):**
  * 0% drift: $139, 41%;
  * CAPM: $161, 52%;
  * 30%: $188, 63%;
  * no shrinkage: $240, 77%.
* **Validation:** unchanged.
  * Backtest: 1-month 90% coverage 90.6%; 6-month coverage 79%; HLN-DM p = 0.006 vs the calibrated GBM.
  * Python vs R: within 0.26%.
  * fable 6-month medians: ETS $144, combination $175, ARIMA $194, vs MC $174.

![Fan chart, 16 Nov run](../outputs/figures/fig03_fan_chart.png)

![Earnings scenarios, 16 Nov run](../outputs/figures/fig11_earnings_scenarios.png)

**Next step:** after the reaction on 18 Nov, set `valuation_date` to 2026-11-18 and remove the 17 Nov report from `earnings.report_dates`. Then run the "Run full pipeline" task. The remaining sections below document the original 13 Nov study, with figures from `outputs/archive/2026-11-13/`.

---

## Abstract

We forecast the 1-, 3-, 6- and 12-month distribution of NVIDIA's share price immediately after a 32% drawdown. The drawdown was triggered by an AI-capex scare and by the resignation of the company's founding CEO amid a board probe, and it comes two trading days before the first earnings report under interim leadership.

The flagship model has five parts, simulated over 1,000,000 paths in two independent implementations (Python and R):

* a GJR-GARCH(1,1) diffusion with Student-t innovations, fitted on earnings-neutralised returns, with **per-path parameter uncertainty**;
* scheduled fat-tailed earnings jumps, the next one calibrated to the options-implied move;
* three mean-compensated compound-Poisson black-swan processes (systemic crash, geopolitical/supply shock, governance/regulatory shock), each followed by a decaying volatility after-shock;
* a shrinkage drift that pulls the hindsight-inflated 10-year mean towards CAPM;
* the drift's posterior uncertainty, propagated path by path.

**Results.** Under the central drift assumption (33% ± 12.5% a year):

* **6-month median ≈ $182** (90% interval $80–$340);
* **12-month median ≈ $202** (90% interval $65–$482);
* **P(above today in 12 months) ≈ 64%.** This last figure is **conditional on the drift**: across defensible drift scenarios it ranges from 52% (CAPM) to 77% (no shrinkage).

Path risk is first-order and largely drift-independent:

* 46% probability of touching $120 within the year;
* a median peak-to-trough drawdown of 39%;
* a 35% probability of at least one black-swan event (23% governance/regulatory; 15% systemic or geopolitical).

**Tomorrow's report (17 Nov, after the close) is the largest single event in the forecast** (§4.5). The model reproduces the options-implied ±9.6% move and gives a 37% chance of a move larger than 10% either way. Conditional on the reaction, the 6-month median ranges from $147 (−20% reaction) to $220 (+20%).

**Validation.**

* The engines agree to within **0.2%** on every flagship quantile.
* In a 96-origin walk-forward test, the flagship has the lowest 1-month CRPS of the models tested, with nominal 1-month coverage (90.6%).
* It beats a calibrated GBM at 6 months (Harvey–Leybourne–Newbold-corrected Diebold-Mariano p = 0.007).
* **Limitation:** at 6 months it is under-dispersed on both sides (90% interval covers 79%, bootstrap CI 70–90%), a shortfall shared by the fable ARIMA/ETS benchmarks.

An independent referee review by a separate AI model (Claude Fable) verified the numerics and led to the v3 corrections documented in §3.6.

---

## 1. Introduction and research questions

The 2025 study (`NVDA_analysis_report.Rmd`) used ANOVA, linear regression, Prophet and a GBM Monte Carlo with hand-set μ = 40% and σ = 60%. It explicitly assumed **no black-swan events** (Assumption 8) and **macro and regulatory stability** (Assumptions 3 and 5). By November 2026 both assumptions have visibly failed.

* **RQ1.** What is the forecast distribution of NVDA over 1–12 months, given the current volatility state, the imminent earnings event and the elevated tail risk?
* **RQ2.** Which assumptions and components drive which part of the distribution?
* **RQ3.** Are the forecasts calibrated out of sample, and do they improve on the 2025 model?
* **RQ4.** Is the result robust to implementation (Python vs R) and to model class (Monte Carlo vs fable)?

## 2. Data

| Series | Source | Span | Use |
|---|---|---|---|
| NVDA adjusted daily OHLCV | Yahoo Finance | 2015-01-02 → 2026-11-13 (2,985 obs.) | All models |
| SPY, VIX, SMH | Yahoo Finance | same | CAPM β, context |
| Earnings calendar: EPS estimate, actual, surprise | Yahoo Finance | 2014-08 → 2026-11 (47 reported quarters) | Earnings jumps, event study |
| Options-implied earnings move, news | Benzinga, Equibles, EarningsWatcher, CNBC, Bloomberg (research log, E2) | Nov 2026 | Next-report jump, governance hazard |

The 2025 Investing.com file ended on 15 July 2025 and was superseded. The 2025 earnings file was missing, so it was rebuilt. The code audit (research log, E1) found three problems in the 2025 script:

* the earnings-surprise regression was run on **synthetic random-walk prices** (`NVDIA_Project.R` lines 247–251), so that result is withdrawn (replacement in §4.4);
* the "1M-path" block simulated 1.45 years instead of 1 (`n_days = 365` with `dt = 1/252`);
* the start price was a Prophet forecast, not an observed price.

![Price history](../outputs/archive/2026-11-13/figures/fig01_price_history.png)

*Figure 1. NVDA adjusted price (log scale) and drawdowns. The current −32% drawdown is the deepest since the 2022 bear market.*

## 3. Methodology

### 3.1 Model hierarchy

| ID | Specification | Role |
|---|---|---|
| M0 | GBM, μ = 40%, σ = 60% | 2025 legacy benchmark |
| M1 | GBM, shrinkage drift, σ = 1-year realised vol (38.7%) | Minimal baseline |
| M2 | Merton jump-diffusion: σ = 44.4%, λ = 3.39/yr, J ~ N(−1.8%, 12.1%) | Static fat tails |
| M3 | 2-state Markov-switching vol (2.1% / 4.3% daily; P(stress today) = 0.93) + earnings jumps | Regime dynamics |
| **M4** | **GJR-GARCH-t with parameter uncertainty + earnings jumps + 3 black-swan processes + drift uncertainty** | **Flagship** |

### 3.2 Flagship dynamics

For path *i* on trading day *t*, the daily log return is the sum of a drift term, a GARCH diffusion term, an earnings jump and black-swan jumps:

$$
r_{i,t} = \frac{\mu_i}{252} - \tfrac12 h^{\text{eff}}_{i,t} + \sqrt{h^{\text{eff}}_{i,t}}\,z_{i,t} + \mathbb{1}[t\in\mathcal{E}]\,(J^{E}_{i,t}-c^E_t) + \sum_{k=1}^{3}\left(N_{k,i,t}Y_{k,i,t} - c_{k,t}\right)
$$

The components are:

* **Innovations:** $z \sim t_{\nu_i}$ rescaled to unit variance.
* **GARCH variance:** $h_{t+1} = \omega_i + (\alpha_i + \gamma_i\,\mathbb{1}[z_t<0])\,h_t z_t^2 + \beta_i h_t$, with $(\omega_i,\alpha_i,\gamma_i,\beta_i,\nu_i)$ drawn per path from the MLE sampling distribution.
* **Effective variance:** $h^{\text{eff}} = h(1+\sum_k e_k)$. After a type-*k* event, $e_k = m_k^2 - 1$ (volatility × $m_k$), decaying with half-life $\tau_k$.
* **Earnings jumps:** $J^E = s\,t_4$ on the earnings set $\mathcal{E}$, clipped at ±45%.
* **Black swans:** $N_k \sim$ Bernoulli$(\lambda_k(t)/252)$ and $Y_k \sim N(m_k, s_k)$.
* **Compensators:** $c$ terms equal to $\log E[e^{J}]$, so every jump component is mean-neutral.

| Component | Estimate | Source |
|---|---|---|
| GJR-GARCH-t | α = 0.040, γ = 0.078, β = 0.887, ν = 6.35, persistence 0.966, long-run vol 46%, **current vol 68%** | MLE on 10 years of earnings-neutralised returns (`arch`; reproduced by `rugarch` to 3 decimal places) |
| GARCH parameter uncertainty | per-path MVN draw from the MLE covariance (invalid sets redrawn) | v3, after review |
| Earnings steps | 18 Nov 2026 (step 3), 25 Feb, 27 May, 26 Aug 2027 | Report dates (after close), NYSE calendar |
| Earnings jump scale | **9.0%** for the next report: solved so that E\|jump + one day of diffusion\| equals the 9.6% implied move. 5.5% thereafter (12-quarter mean \|reaction\|) | Options market; history |
| Black swan: systemic | λ = 0.12/yr, Y ~ N(−20%, 8%), vol ×2.5, half-life 30d | Prior; about one crash per 8 years |
| Black swan: geopolitical/supply | λ = 0.04/yr, Y ~ N(−45%, 15%), vol ×3, half-life 60d | Prior; Taiwan / TSMC / total-ban scenario |
| Black swan: governance/regulatory | λ = **0.60/yr for 63 days**, then 0.15; Y ~ N(−10%, 7%), vol ×1.5, half-life 15d | Prior; open probe, export-control exposure |

### 3.3 Assumption: mean-compensated jumps

Under semi-strong market efficiency (Assumption 1 of the 2025 study), today's price already discounts known risks. Jumps are therefore compensated, so they reshape the distribution without changing its expected value.

This is an **explicit assumption with a quantifiable effect**:

* on paths with no events, compensation adds about +5–7% per year of drift (the rest of the distribution pays for the tail);
* dropping it (ablation A3, the view that the market is under-pricing tail risk) lowers the 12-month median from $202 to $190 and P(up) from 64% to 61%.

### 3.4 Drift: the dominant assumption

The 10-year arithmetic mean return is **55.5% ± 15.6%** per year. It is statistically weak and **hindsight-selected**: NVDA is studied because it was the decade's best-performing mega-cap. It is shrunk towards a CAPM prior of **14.6%** (4% + β 2.12 × 5%).

Sample and prior are about four prior-SDs apart, so the shrinkage is not robust to the choice of prior SD. We use an **equal-weight mixture** of the posteriors under prior SD 0.10 and 0.20: μ ~ ½N(26.5%, 8.4%) + ½N(40.0%, 12.3%), with mean **33.3%** and SD **12.5%**. A fresh μᵢ is drawn per path.

The move from SD 0.10 (v1) to this mixture was informed by the same backtest used for validation (research log, E8). That is a form of data snooping, disclosed here. **Because the drift cannot be estimated reliably, results are presented first as scenarios (§4.1).**

### 3.5 Numerical design and verification

* **Streaming:** paths are simulated in 50k-path chunks with independent PCG64 streams spawned from one `SeedSequence` (about 50 MB of memory for 10⁶ × 252 steps).
* **Monte Carlo error:** batch-means MCSE is $0.11 (6-month median) and $0.17 (12-month median), negligible next to model uncertainty. Headlines are rounded accordingly.
* **Unit tests (10/10 pass):**
  * GBM closed forms;
  * mean preservation for Merton, earnings and the flagship;
  * excess kurtosis;
  * seed reproducibility;
  * chunk invariance;
  * NYSE calendar and earnings-day indexing;
  * the CRPS identity;
  * after-shock semantics (vol vs variance);
  * validity of GARCH parameter draws.

### 3.6 Independent review and v3 corrections

A separate Claude Fable agent refereed the complete code and outputs. It **verified** mean preservation, all compensators, the GARCH recursion, t-scaling, earnings-day alignment, RNG streams, the MCSE, the absence of backtest leakage, and every headline number. Its findings that led to changes:

1. **Specification bug.** The black-swan "vol multiplier" had been applied to variance: ×2.5 meant volatility ×1.58. Both engines shared the bug, so the Python↔R check could not catch it. Fixed, with a regression test.
2. **Reporting error.** An earlier draft said the 6-month misses were "on the upside". For v2 they were two-sided (13 above, 8 below), i.e. under-dispersion. Corrected.
3. **Tail double counting.** GARCH-t already generates the −20% days of 2020 and 2025, so the systemic jump was cut from −30% to −20%.
4. **Symmetric widening.** Per-path GARCH parameter uncertainty was added instead of an upside jump, which would have been hindsight fitting.
5. **Inference.** HLN-corrected DM tests, common random numbers, block-bootstrap coverage intervals.
6. **Reporting.** A drift-scenario table, black-swan probability by type, the label "equal-weight mixture" (not BMA), and a numerical solve for the implied-move jump scale.

The full table is in the research log, E13.

## 4. Results

### 4.1 Drift scenarios (read this first)

Everything except the drift is held at the flagship specification; 250k paths per scenario.

| Annual drift scenario | 6m median | 12m median | 12m 5% | 12m 95% | **12m P(up)** | 12m P(fall > 30%) |
|---|---|---|---|---|---|---|
| 0% (no expected return) | $154 | $145 | $47 | $336 | 41% | 34% |
| 14.6% (CAPM prior) | $166 | $168 | $54 | $389 | 52% | 25% |
| 30% | $179 | $196 | $64 | $455 | 63% | 18% |
| **33% ± 12.5% (flagship mixture)** | **$182** | **$202** | **$65** | **$482** | **64%** | **18%** |
| 55.5% (10-year sample, no shrinkage) | $203 | $252 | $82 | $586 | 77% | 10% |

**Reading:** the left tail barely moves across scenarios (the 12-month 5% quantile ranges from $47 to $82). The centre moves a lot. Each additional 15 points of annual drift adds roughly $12–13 to the 6-month median.

### 4.2 Flagship forecast distribution (1,000,000 paths)

| Horizon | Date | Mean | 5% | 25% | **Median** | 75% | 95% | P(up) | P(fall > 30%) | ES 95% (loss) |
|---|---|---|---|---|---|---|---|---|---|---|
| 21d | 15 Dec 2026 | 167.4 | 111.4 | 142.9 | **164.9** | 188.9 | 231.6 | 52.5% | 5.9% | $66 |
| 63d | 17 Feb 2027 | 177.0 | 93.8 | 139.1 | **172.1** | 208.9 | 276.0 | 57.2% | 11.3% | $89 |
| 126d | 18 May 2027 | 192.7 | 80.2 | 136.6 | **181.8** | 235.8 | 340.0 | 60.7% | 14.7% | $105 |
| 252d | 16 Nov 2027 | 229.0 | 64.7 | 135.0 | **201.6** | 290.7 | 481.9 | 64.4% | 17.6% | $120 |

![Fan chart](../outputs/archive/2026-11-13/figures/fig03_fan_chart.png)

*Figure 2. Flagship fan chart: 1–99%, 5–95% and 25–75% bands, with 25 sample paths. Dotted lines mark earnings dates. Note the immediate widening at the 18 Nov earnings reaction and the long left tail from black-swan paths.*

**Path-dependent risk (flagship, 12 months):**

| Metric | Value |
|---|---|
| P(price touches < $120 at any time) | **46.0%** |
| P(touches < $100) / P(touches < $80) | 29.2% / 16.6% |
| Max drawdown along the path, peaks measured from S₀ onward: median · 95th percentile | 39.1% · 75.4% |
| P(max drawdown > 50%) | 28.9% |
| P(≥ 1 black-swan event) | **34.6%** |
| … governance/regulatory · systemic crash · geopolitical/supply | 23.1% · 11.4% · 3.9% |
| … systemic or geopolitical (market-wide / existential) | 14.8% |
| Median 12-month price, no event vs ≥ 1 event | $216 vs $172 |
| P(above the $239 all-time high at 12 months) | 37.8% |
| Median absolute move on 18 Nov (earnings reaction) | 7.4% |
| P(up at 12 months), if the earnings reaction is positive vs negative | 70.7% vs 58.6% |

![Tail risk](../outputs/archive/2026-11-13/figures/fig07_tail_risk.png)

*Figure 3. Left: maximum drawdown within 12 months. Right: 12-month price, conditional on a black-swan event occurring or not.*

### 4.3 Model comparison (1M paths each)

| Model | 1m 5% | 6m median | 6m 90% interval | 12m median | 12m 90% interval |
|---|---|---|---|---|---|
| M0 legacy GBM | 124.8 | 181.7 | 90.5 – 365.0 | 203.0 | 75.7 – 543.4 |
| M1 calibrated GBM | 138.4 | 185.2 | 118.1 – 290.6 | 210.7 | 111.5 – 398.6 |
| M2 Merton | 130.8 | 181.1 | 101.1 – 321.8 | 201.1 | 88.2 – 453.4 |
| M3 Regime-switching | 116.1 | 179.4 | 95.1 – 332.4 | 199.4 | 84.6 – 462.0 |
| **M4 Flagship** | **111.4** | **181.8** | **80.2 – 340.0** | **201.6** | **64.7 – 481.9** |

![Terminal distributions](../outputs/archive/2026-11-13/figures/fig04_terminal_6m.png)

*Figure 4. 6-month terminal distributions. M1–M4 share the same mean (≈ $192.6) by construction and differ in shape.*

The legacy model's median lands close to the flagship's, but for the wrong reasons. Its higher drift (40%) and higher **constant** volatility (60%) give too fat an upside and too thin a short-horizon downside: its 1-month 5% quantile is $124.8 vs the flagship's $111.4, at a moment when conditional volatility is 68%.

### 4.4 Earnings

![Earnings](../outputs/archive/2026-11-13/figures/fig06_earnings.png)

*Figure 5. Left: next-day reactions to all 47 reports. Right: event-study regression of the reaction on EPS surprise.*

* **Slope:** +0.27 pp per 1 pp of surprise (p = 0.006, R² = 0.16, n = 47). This corrected design supports the 2025 hypothesis that surprises move the price, but a typical beat is largely priced in.
* **Recent quarters:** in each of the last six, NVDA beat by 3–6%, yet four of those six reactions were negative.
* **Next report:** the options market prices an unusually large move (about 9.6%). The model's median absolute reaction is 7.4%.

### 4.5 The 17 November report: event analysis (added 16 Nov 2026)

**What is expected.** This is fiscal Q3-27, the first report under interim CEO Colette Kress.

* **Guidance:** $108B ± 2% revenue and about 74% gross margin, with **no China data-centre compute revenue assumed**.
* **Consensus:** about $109B revenue and $2.47 EPS.
* **The swing factor:** previews ([StoneX](https://www.stonex.com/en-gb/news-and-analysis/nvidia-earnings-preview-nvda-s-first-test-of-the-post-jenson-huang-era/), [OANDA](https://www.oanda.com/uk-en/skills-and-insights/education/trading-asset-classes/shares/nvidia-q3-earnings-preview-nov-2026/), [Invezz](https://invezz.com/pk/news/2026/11/13/nvidia-earnings-preview-what-to-expect-as-kress-faces-first-test-without-huang/)) treat forward guidance and leadership credibility as more important than the quarter itself. Revenue merely within guidance ($106–108B) could disappoint.
* **Options:** they price a move of about **±9.6%**, versus the 5.4–6.5% priced for the February, May and August 2026 reports ([ORATS](https://orats.com/blog/nvidia-earnings-volatility-preview-orats-data)).

**The model's view of the reaction** (1,000,000 paths, close of 17 Nov → close of 18 Nov):

| Statistic | Value |
|---|---|
| Mean absolute move (options-implied: 9.6%) | **9.6%**, matched by construction |
| Median absolute move | 7.3% |
| P(\|move\| > 10%) | 37% (up > 10%: 18%; down > 10%: 19%) |
| P(stock up on the day) | 47% (the median is slightly negative because the fat-tailed jump is mean-compensated) |
| 5% – 95% range of the move | −19% to +22% |

**Conditional forecasts.** The flagship model was re-run with the 18 Nov reaction fixed at each scenario value, everything else unchanged (200k paths per scenario). "Probability" is the model's chance of a reaction near each value:

| 18 Nov reaction | Price | Probability | 1-month median | 6-month median [90%] | 12-month median | P(above $162.85 in 12m) | P(touch $120) |
|---|---|---|---|---|---|---|---|
| −20% (severe miss / guide-down) | $130 | 8% | $133 | $147 [66–265] | $162 | 50% | 76% |
| −12% (guide below consensus) | $143 | 13% | $146 | $162 [72–292] | $179 | 57% | 60% |
| −6% (in-line, cautious guide) | $153 | 20% | $156 | $173 [77–312] | $191 | 61% | 51% |
| 0% (in line) | $163 | 22% | $167 | $184 [83–332] | $203 | 65% | 44% |
| +6% (clean beat) | $173 | 17% | $177 | $195 [88–352] | $216 | 69% | 37% |
| +12% (beat-and-raise) | $182 | 11% | $186 | $205 [92–371] | $227 | 72% | 33% |
| +20% (blow-out, relief rally) | $195 | 9% | $200 | $220 [98–399] | $244 | 76% | 27% |

![Earnings scenarios](../outputs/archive/2026-11-13/figures/fig11_earnings_scenarios.png)

*Figure 5b. Left: the model's distribution of the 18 Nov move. Right: conditional medians and the 6-month 5–95% band for each assumed reaction.*

**Interpretation.**

1. **Tomorrow is the largest single event in the 12-month forecast.** A ±12% reaction moves the 6-month median between $162 and $205, which is wider than the entire spread between the drift scenarios at that horizon.
2. **Even the bad outcomes are not the end of the distribution.** After a −20% reaction, the median path recovers towards $162 within 12 months, because the model keeps the drift unchanged after the event (semi-strong EMH). Post-earnings-announcement drift suggests partial continuation in practice, so the conditional medians are probably a little compressed towards each other.
3. **The governance hazard compounds with a bad print.** The elevated 0.6/yr governance process stays active for three months regardless of the reaction. A weak report plus an escalation of the probe is the main path to the 76% touch-$120 probability in the −20% scenario.
4. **Practical implication: re-run after the event.** Once the 18 Nov close is known, the uncertainty of the biggest single jump in the forecast disappears. Update `valuation_date` and the earnings calendar in `config/model_config.json`, then run the pipeline again.

### 4.6 Ablation study (250k paths each, 6-month horizon)

| Variant | Median | 5% | 95% | ES 95% | Interpretation |
|---|---|---|---|---|---|
| Flagship | 181.8 | 80.2 | 340.0 | $105 | n/a |
| A1 no black swans | 182.0 | 88.5 | 331.6 | $94 | Black swans: −$8 on the 5% quantile, +$10 expected shortfall |
| A2 no drift uncertainty | 182.0 | 80.2 | 337.0 | $104 | Mostly widens the upper tail |
| A3 uncompensated black swans | 175.4 | 77.3 | 328.3 | $107 | "Market under-prices tails" view: −$6 on the median |
| A4 governance hazard ×2 | 181.4 | 78.1 | 342.9 | $107 | Robust to the governance prior |
| A5 no earnings jumps | 184.1 | 83.7 | 327.8 | $102 | Earnings add two-sided dispersion |
| A7 prior SD 0.10 only (v1 drift) | 176.1 | 77.8 | 327.7 | $107 | Conservative drift |
| A7 prior SD 0.20 only | 188.1 | 83.1 | 351.0 | $103 | Backtest-preferred drift |
| A8 no GARCH parameter uncertainty | 181.9 | 81.1 | 338.5 | $103 | Parameter uncertainty adds modest symmetric width |

**Answer to RQ2.** The current volatility state and the black swans shape the **tails**; the drift sets the **centre**. The governance prior and GARCH parameter uncertainty are second-order. The estimation precision of 10 years of daily data is high, so the dispersion shortfall in §5.1 is not an estimation-noise problem: it reflects volatility regimes beyond the GARCH sample.

## 5. Validation

### 5.1 Walk-forward out-of-sample test (96 origins, Jun 2018 → May 2026, common random numbers)

All parameters are re-estimated at each origin using only data available then. The live-only features are **not** back-tested: the implied-move earnings scale, the elevated 0.60 governance hazard and today's 68% starting volatility.

| Model | h | cov50 | cov90 [block-bootstrap 90% CI] | below 5% / above 95% | CRPS | mean PIT |
|---|---|---|---|---|---|---|
| M0 legacy* | 21d | 59% | 92.7% [88.5, 96.9] | 4.2% / 3.1% | 0.0837 | 0.537 |
| M1 calibrated GBM | 21d | 49% | 86.5% [80.2, 91.7] | 7.3% / 6.3% | 0.0837 | 0.542 |
| **M4 flagship** | 21d | 43% | **90.6% [85.4, 94.8]** | 3.1% / 6.3% | **0.0821** | 0.537 |
| M0 legacy* | 126d | 52% | 93.8% [88.5, 97.9] | 2.1% / 4.2% | 0.2294 | 0.584 |
| M1 calibrated GBM | 126d | 42% | 81.3% [72.9, 91.7] | 9.4% / 9.4% | 0.2419 | 0.589 |
| **M4 flagship** | 126d | 41% | **79.2% [69.8, 89.6]** | 6.3% / 14.6% | 0.2337 | 0.588 |

\*M0's μ and σ were chosen in 2025 from 2020–2025 data, so it has look-ahead in this test.

Diebold-Mariano tests on CRPS, with HLN small-sample correction:

* M4 vs M1 at 126 days: **p = 0.007**. At 21 days: p = 0.057.
* M4 vs M0: not significant (p = 0.17 at 21 days, p = 0.33 at 126 days).

![PIT](../outputs/archive/2026-11-13/figures/fig08_backtest_pit.png)

*Figure 6. PIT histograms. At 21 days the flagship is close to uniform. At 6 months the 90% band is too narrow on both sides (6.3% / 14.6% outside vs 5% / 5% expected), with an upside tilt from the 2023–24 AI re-rating. With about 16 independent 6-month windows, the 79% coverage has a bootstrap CI of 70–90%, so the shortfall is borderline.*

### 5.2 Cross-implementation (Python ↔ R)

The R engine (`R/nvda_mc_engine.R`) re-estimates everything natively: rugarch, its own data parsing and calendar, base-R RNG and MASS MVN draws. It simulates 1,000,000 flagship paths and 1,000,000 legacy paths.

* **Flagship, all horizons and quantiles:** maximum relative difference **0.21%** (6-month median $181.8 Python vs $181.7 R).
* **Legacy GBM:** within 0.4%.
* **Caveat (from the review):** the R engine mirrors the Python design, so it validates the arithmetic, not the modelling choices. The fable comparison and the backtest address the modelling choices.

### 5.3 fable cross-check (R tidyverts)

| 6-month | ETS(A,Ad,N) | **MC flagship** | fable combination | ARIMA(2,1,0)+drift | RW+drift |
|---|---|---|---|---|---|
| Median | $161 | **$182** | $188 | $203 | $203 |
| 90% interval | $90–286 | **$80–340** | $106–333 | $116–352 | $113–365 |
| Walk-forward CRPS (6m) | 0.263 | **0.234** | 0.235 | 0.230 | 0.229 |
| Walk-forward 90% coverage | 80% | 79% | 80% | 80% | 82% |

![fable](../outputs/archive/2026-11-13/figures/fig10_fable_crosscheck.png)

*Figure 7. Medians and 90% intervals: MC flagship vs fable models.*

* **Centre:** the Monte Carlo median lies within the fable range, close to the combination forecast.
* **Not independent on drift:** ARIMA and RW carry the unshrunk 10-year drift, so their higher medians are not independent evidence about drift.
* **Accuracy:** the MC's out-of-sample CRPS is on par with the best fable models.
* **Shared limitation:** all model classes under-cover at 6 months.

## 6. Discussion

1. **Centre vs path.** Under the central drift assumption the median path recovers to about $182 by May 2027 and about $202 by November 2027, back to the September 2026 trading range. Even so, there is roughly a 1-in-2 chance of trading below $120 at some point, and a ~40% drawdown should be considered normal over the coming year. These path risks hold in every drift scenario.
2. **The next week matters disproportionately.** The median reaction to the 17 Nov report is about 7%. Its sign shifts the 12-month probability of a gain from 59% to 71%. The first report under an interim CEO adds guidance and credibility risk on top of numbers risk.
3. **Valuation vs momentum.** A forward P/E of 10.3 (a decade-plus low) and a mean analyst target of $278 imply substantial upside if the earnings path holds. Six straight weekly declines and an open probe argue the other way. The model does not take a valuation view; it encodes this disagreement as wide drift uncertainty and shows its consequences in §4.1.
4. **Black swans in context.** About two-thirds of the 35% event probability is the moderate (−10%) governance/regulatory process tied to the current probe. The genuinely catastrophic paths (systemic or geopolitical) have about 15% probability over 12 months.

## 7. Limitations

* **6-month under-dispersion (two-sided)** in the walk-forward test. GARCH parameter uncertainty helps only marginally. Candidate fixes, all of which should be validated on a panel of stocks rather than tuned on NVDA:
  * long-memory or component GARCH;
  * stochastic volatility-of-volatility;
  * a heavier-tailed multi-day crash regime.
* **Drift is assumed, not estimated.** The switch to the prior mixture was informed by the same backtest (data snooping). The scenario table is the honest summary.
* **Black-swan intensities and sizes are priors.** They are ablated and transparent, but subjective. Their live settings are not back-tested.
* **Technical approximations:**
  * the Student-t Itô term uses the Gaussian −½h correction;
  * future earnings dates are estimates;
  * the implied move may span more than one day to expiry.
* **Single-asset model.** There is no joint simulation with the market or with semiconductor peers.

## 8. Conclusion

The v3 flagship model is reproducible, independently re-implemented, unit-tested, ablated, peer-reviewed and scored out of sample. It forecasts:

* a **6-month median of about $182** (90% interval $80–$340);
* a **12-month median of about $202** (90% interval $65–$482);
* a 12-month probability of a gain of about **64%**, conditional on a 33% ± 12.5% drift. That figure falls to 52% under a pure CAPM drift and rises to 77% if the hindsight-inflated history is taken at face value.

Path risks are large and robust across assumptions: a 46% chance of touching $120 and a 39% median drawdown. The 1-month forecasts are well calibrated. The 6-month intervals are somewhat too narrow, a shortcoming shared by the fable benchmarks, and should be read as a lower bound on uncertainty.

**Operating recommendation:** re-run the pipeline after the 17 Nov report, using the VS Code task "Run full pipeline" with refreshed data and implied volatility.

## Appendix A. Reproducibility

Seed 20261115 · config `config/model_config.json` · tables in `outputs/python/` and `outputs/r/` · earlier versions archived in `outputs/python/v1_priorsd010/` and `outputs/python/v2_mixture/` · run logs `outputs/*/run_*_log.txt` · tests `python/tests/`. Commands are in the [README](../README.md).

## Appendix B. Sources for market context

[CNBC, 13 Nov 2026](https://www.cnbc.com/2026/11/13/nvidia-stock-jensen-affair-ai.html) · [Bloomberg, 9 Nov 2026](https://www.bloomberg.com/news/articles/2026-11-09/nvidia-shares-dip-on-robinhood-as-huang-affair-spurs-board-probe) · [Motley Fool, 10 Nov 2026](https://www.fool.com/investing/2026/11/10/why-nvidia-stock-just-fell-again/) · [Trefis, 6 Nov 2026](https://www.trefis.com/stock/nvda/articles/623357/what-sent-nvidia-stock-lower/2026-11-06) · [Benzinga, implied move](https://www.benzinga.com/opinion/26/11/63240720/options-traders-expect-nvidia-biggest-earnings-move-since-2024) · [Equibles](https://equibles.com/research/nvidia-nvda-earnings-implied-move-options-price-about-6-to-7-for-the-report-itself) · [EarningsWatcher](https://earnings-watcher.com/wiki/nvda-earnings-november-2026) · [Investing.com](https://in.investing.com/news/stock-market-news/nvidia-stock-may-move-67-on-nov-17-earnings-report-93CH-5694426)
