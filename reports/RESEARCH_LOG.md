# Research Log: NVDA 1,000,000-Path Monte Carlo Study

**Investigator:** G Dhanesh Sabaratnam (with Claude as research engineer, acting in the role of a PhD research scientist)
**Valuation date:** Friday 13 November 2026 (close $162.85) · **Log opened:** 15 November 2026
**Purpose:** a chronological, unedited-in-spirit record of every step, decision, trial, error and fix. The companion document [`NVDA_MonteCarlo_Research_Report.md`](NVDA_MonteCarlo_Research_Report.md) presents the results; this log explains how they were reached, including the dead ends.

Conventions: **[DECISION]** a modelling choice, with its rationale · **[ERROR]** something that failed · **[FIX]** what was changed · **[FINDING]** an empirical result · **[REVISION]** a change to the model after evidence.

---

## E0 · Scope and success criteria (set before any modelling)

1. Simulate **1,000,000 paths** of NVDA price, 252 trading days ahead, in both **Python and R**.
2. Use **current** data (prices, earnings, market state) and model **black-swan events** explicitly.
3. "Integrity" means: (a) every parameter estimated from data or written down as a documented prior; (b) independent re-implementation agrees; (c) the forecast distribution is **scored out-of-sample**, not just plotted; (d) Monte Carlo error is quantified; (e) results are reproducible from a fixed seed.
4. Cross-check the final output with **fable** forecasting models and with an independent review by the **Claude Fable** model.

## E1 · Environment and data audit

| Item | Finding | Action |
|---|---|---|
| Python | 3.13.5 with numpy 2.3, scipy 1.16, pandas 2.3. `arch`, `yfinance`, `statsmodels` missing | Installed via pip |
| R | 4.5.0 installed but **not on PATH** (`Rscript: command not found`) | Called by full path `C:/Program Files/R/R-4.5.0/bin/Rscript.exe`; VS Code tasks do the same |
| R packages | `fable`, `fabletools`, `tsibble`, `feasts`, `rugarch` missing | Installed from CRAN |
| GitHub CLI | `gh` not installed; GitHub Desktop present | Git repo initialised locally; publishing step in E13 |
| Price data | `NVIDIA_Stock_Price_VolumeNumeric.csv` (Investing.com) **ends 15 Jul 2025**, 16 months stale | Refreshed adjusted daily prices 2015-01-02 → 2026-11-13 from Yahoo Finance (`python/fetch_data.py`). Also SPY, VIX, SMH |
| Earnings data | `NVIDIA_Earnings_2020_2025_Updated.csv` referenced by the Rmd is **not in the folder** | Rebuilt the full earnings calendar (2014-08 → 2026-11, 47 reported quarters with EPS estimate/actual/surprise) from Yahoo |

**[FINDING] Audit of the 2025 code (`NVDIA_Project.R`).** These three issues change conclusions, so they are recorded here:

1. **Lines 247–251:** the earnings-surprise regression was run on *synthetic* prices, `stock_prices$Price <- 150 + cumsum(rnorm(...))`, not on NVDA data. The reported "strong positive relationship (p < 2e-16, R² ≈ 3.9%)" therefore cannot be evidence about NVIDIA. The level-on-level design (price on carried-forward surprise) is also a spurious regression between non-stationary series. It is replaced here by an event study (E5).
2. **Lines 285–297:** the "1,000,000-path" block uses `n_days <- 365` with `dt <- 1/252`, which simulates **1.45 years**, not one year.
3. **Start price $152.07** was a Prophet forecast, not an observed price. μ = 40% and σ = 60% were set by hand, and the earnings adjustment of ±5% drift was ad hoc. The 10M × 126 matrix plus `apply()` needs about 10 GB of RAM, which is why that block was impractical.

The ANOVA and level regressions in the Rmd also treat autocorrelated, non-stationary daily prices as independent observations, so their p-values are not valid. They are out of scope here; noted for completeness.

## E2 · Market state on the valuation date (research)

* NVDA fell **32%** from its all-time high of $239.24 (6 Oct 2026) to $162.85, in six straight down weeks. Volume on 12 Nov 2026 was 748M shares, about 5× normal.
* Drivers ([CNBC](https://www.cnbc.com/2026/11/13/nvidia-stock-jensen-affair-ai.html), [Bloomberg](https://www.bloomberg.com/news/articles/2026-11-09/nvidia-shares-dip-on-robinhood-as-huang-affair-spurs-board-probe), [Motley Fool](https://www.fool.com/investing/2026/11/10/why-nvidia-stock-just-fell-again/), [Trefis](https://www.trefis.com/stock/nvda/articles/623357/what-sent-nvidia-stock-lower/2026-11-06)):
  * a post-election **AI data-centre capex scare**: −9.3% on 5 Nov while the S&P 500 fell 4.4%;
  * a board probe into the CEO, followed by **Jensen Huang's resignation (12 Nov)**, with unverified reports linking the matter to chip diversion to China;
  * that link creates an ongoing **regulatory / export-control tail risk**.
* **Fundamentals:** quarterly revenue $96.2B and diluted EPS $2.46 (FQ2-27). Trailing P/E 20.6, forward P/E 10.3 (a decade-plus low). 53 analysts, mean target $278.
* **Next report: 17 Nov 2026 after the close**, the first under an interim CEO. Consensus EPS is $2.47. Implied-move estimates conflict: 4.5% to 11.3% across [Benzinga](https://www.benzinga.com/opinion/26/11/63240720/options-traders-expect-nvidia-biggest-earnings-move-since-2024), [Equibles](https://equibles.com/research/nvidia-nvda-earnings-implied-move-options-price-about-6-to-7-for-the-report-itself), [EarningsWatcher](https://earnings-watcher.com/wiki/nvda-earnings-november-2026) and [Investing.com](https://in.investing.com/news/stock-market-news/nvidia-stock-may-move-67-on-nov-17-earnings-report-93CH-5694426).

**[DECISION]** The implied move is set to **9.6%** (Benzinga, Thursday-close straddle; the median of the more recent sources). One normal day of diffusion is stripped out (√(0.096² − h₀)), leaving a **pure earnings jump of 8.6%**. The 4.5% Tradestie figure is excluded as an outlier.

## E3 · Model design

**[DECISION] Five models, from naïve to flagship**, so that every added component can be shown to earn its place:

| ID | Model | Purpose |
|---|---|---|
| M0 | Legacy GBM, μ = 40%, σ = 60% | Reproduce the 2025 report |
| M1 | GBM with calibrated drift and 1-year realised vol | Simplest defensible baseline |
| M2 | Merton jump-diffusion (threshold-detected jumps, \|z\| > 4 on MAD-standardised returns) | Fat tails via jumps |
| M3 | 2-state Markov regime switching (Hamilton filter) + earnings jumps | Calm/stress volatility regimes |
| **M4** | **GJR-GARCH(1,1)-t + scheduled earnings jumps + 3 black-swan processes + Bayesian drift** | **Flagship** |

Key design choices for M4:

* **Volatility clustering and leverage:** GJR-GARCH with Student-t innovations, fitted on 10 years of returns. **Earnings-reaction days are replaced by the median return before fitting**, because earnings are modelled as separate jumps and would otherwise be counted twice.
* **Drift:** the 10-year sample mean (55.5% ± 15.6% per year) is far too noisy and hindsight-selected to project forward. It is shrunk towards a CAPM prior: r_f 4% + β 2.12 × ERP 5% = 14.6%. The posterior uncertainty is propagated by drawing one drift per path.
* **Earnings:** jumps on the actual report dates (reaction lands the next trading day), with fat-tailed t(4) shocks. For t(4), scale = E|J|. The next report uses the implied move; later reports use the mean absolute reaction of the last 12 quarters (5.5%).
* **Black swans:** three compound-Poisson processes, documented **priors** because a 10-year sample cannot estimate events that happen once a decade. Each event also triggers a volatility after-shock that decays with a half-life:

| Process | λ / year | Log-jump size | Vol after-shock | Rationale |
|---|---|---|---|---|
| Systemic market crash | 0.12 | N(−0.30, 0.10) | ×2.5, half-life 30d | 2008, 2018Q4, 2020, 2022-type events (about one per 8 years), scaled by NVDA β ≈ 2 |
| Geopolitical / supply (Taiwan, TSMC, total China ban) | 0.04 | N(−0.45, 0.15) | ×3.0, half-life 60d | Low probability, existential for supply |
| Governance / regulatory (CEO probe, export-control penalties) | **0.60 for the first 63 days**, then 0.15 | N(−0.10, 0.07) | ×1.5, half-life 15d | Elevated **now** because of the open probe and resignation |

* **Compensation:** every jump is mean-compensated (log E[e^J] is subtracted). Under semi-strong EMH the current price already discounts known risks, so jumps reshape the distribution (fatter left tail, lower median) without changing the expected return. An uncompensated variant is reported as ablation A3.
* **Engineering:** paths are streamed in 50,000-path chunks with independent PCG64 streams (`SeedSequence.spawn`), so 1M paths × 252 days needs about 50 MB instead of about 2 GB. Path-dependent statistics (running minimum, maximum drawdown, event counts) are accumulated on the fly.

## E4 · [ERROR] statsmodels regime model

`MarkovRegression(100*r.values, …)` returned `params` as an unnamed ndarray, so `res.params["const[0]"]` raised `IndexError`.
**[FIX]** Pass a `pd.Series` and map parameters by `mod.param_names` (`python/nvda_mc/calibrate.py`, `fit_regimes`).

## E5 · Calibration results (valuation date 13 Nov 2026)

* **GJR-GARCH-t:** α = 0.040, γ = 0.078 (leverage effect present), β = 0.887, ν = 6.35, persistence 0.966 (volatility half-life about 20 days). Long-run vol is 46%. **Current conditional vol is 68%**, elevated by the selloff.
* **CAPM β vs SPY** (3 years of weekly data) = **2.12**.
* **Regime model:** calm σ = 2.1%/day vs stress σ = 4.3%/day. The filtered probability of being in the stress regime today is **92.6%**. Expected durations are 63 days (calm) and 27 days (stress).
* **Merton:** 33 jumps in 10 years (λ = 3.4/yr), mean −1.8%, sd 12.1%; diffusive σ = 44%.
* **[FINDING] Earnings event study** (replaces the invalid 2025 regression): next-day log reaction on EPS surprise %, n = 47 quarters. Slope = **+0.27 pp per 1 pp of surprise (p = 0.006), R² = 0.16**. The 2025 hypothesis that surprises move the price survives, on correct data and a correct design. The relationship is weak, though: in each of the last 6 quarters NVDA beat by 3–6%, yet four of those reactions were negative. Beats are priced in.

## E6 · Smoke test (100k paths)

Ran end-to-end in about 20 seconds.
**[FINDING] Integrity check passed:** all calibrated models (M1–M4) have the same 12-month mean, S₀·e^μ ≈ $212 at that stage. This confirms that the jump compensation and Itô corrections are right: the models differ in shape, not in expected value.

## E7 · [ERROR] → [FINDING] Unit test "failure" that was not a bug

`test_chunking_invariance_of_distribution` (two-sample KS test, chunked vs unchunked GBM) failed with **p = 0.0008**.

* **Hypothesis:** a seeding or chunk-boundary bug.
* **Investigation:** 40 seeds × 2 chunk sizes, each KS-tested against the exact lognormal law. The p-values were uniform (KS-of-p-values p = 0.86 and p = 0.43) and the standardised mean errors were N(0, 1)-like (mean −0.05, sd 0.86–0.94).
* **Conclusion:** a chance event of about 1 in 1,000, **not a bug**.

**[FIX]** The test now checks the distribution of p-values across 10 seeds against theory. That is the statistically correct design; a single KS draw is flaky by construction. **All 8 unit tests pass**: closed-form GBM moments, Merton and earnings mean preservation, flagship mean preservation plus excess kurtosis, seed reproducibility, chunk invariance, trading calendar and earnings-day indexing, and the CRPS identity.

## E8 · Walk-forward backtest v1, and the drift revision

Setup: 96 origins (every 21 trading days, Jun 2018 → May 2026). All parameters are re-estimated at each origin using only data available then. 20k paths per origin, horizons of 21 and 126 days. Scoring uses PIT, 50%/90% coverage, CRPS on log price, and Diebold-Mariano tests with Newey-West errors (overlapping windows).

**v1 (drift prior SD = 0.10), flagship at 126 days:** 90% coverage **78%**, mean PIT 0.62, median bias −12.6%.

**[FINDING]** The misses split as **5.2% below the 5% quantile** (the downside is well calibrated) and **16.7% above the 95% quantile**. The model was systematically too bearish over 2018–2026: the drift was over-shrunk for an extraordinary bull market.

**Trials, flagship at 126 days:**

| Variant | Drift prior SD | 90% coverage | CRPS | Mean PIT | Median bias |
|---|---|---|---|---|---|
| v1 | 0.10 | 78.1% | 0.2407 | 0.618 | −12.6% |
| trial | 0.20 | 80.2% | **0.2296** | 0.556 | −4.4% |
| trial | ∞ (no shrinkage) | 85.4% | 0.2322 | 0.472 | +6.8% |
| legacy M0 (μ 40%, σ 60%) | n/a | 93.8% | 0.2294 | 0.584 | −11.0% |

* **[FINDING]** Diebold-Mariano test, SD 0.20 vs SD 0.10: CRPS difference −0.011, **p = 0.31, not significant**. The empirical-Bayes marginal likelihood keeps rising with prior SD (it would pick no shrinkage), which is exactly the hindsight-bias trap. NVDA is studied *because* it went up.
* **Caveat on M0:** M0's strong score is **not a fair out-of-sample comparison**. Its μ = 40% and σ = 60% were chosen in 2025 by looking at the 2020–2025 data the backtest scores it on.

**[REVISION] v2:** a **Bayesian model average over prior SD ∈ {0.10, 0.20}** with equal weights, since the data cannot separate them. Posterior drift is 33.3% ± 12.5% per year (a mixture of N(26.5%, 8.4%) and N(40.0%, 12.3%)), drawn per path. I chose this rather than picking the backtest winner, which would have tuned the model to a single realised path. v1 outputs are archived in `outputs/python/v1_priorsd010/`.

**v2 backtest (final):**

| Model | 21d cov90 | 21d CRPS | 126d cov90 | 126d CRPS | 126d mean PIT |
|---|---|---|---|---|---|
| M0 legacy | 92.7% | 0.0837 | 93.8% | 0.2294 | 0.584 |
| M1 calibrated GBM | 86.5% | 0.0835 | 81.3% | 0.2419 | 0.589 |
| **M4 flagship** | **90.6%** | **0.0819** | 78.1% | 0.2339 | 0.587 |

* **M4 beats M1** with significance at 126 days (DM p = 0.004) and narrowly misses at 21 days (p = 0.054).
* **M4 vs M0:** not significantly different at either horizon (p = 0.12 and p = 0.30).
* At 21 days M4 has the best CRPS and near-nominal coverage (90.6%), so the short-horizon conditional-volatility machinery works.
* At 126 days, **upside under-coverage remains** and is reported as a limitation. **[CORRECTED in E13]** This was wrong for v2: its misses were 8 below and 13 above, i.e. two-sided under-dispersion. The upside-only pattern held for v1 only. Caught by the Fable referee and verified by recount. With overlapping windows the effective sample is about 16 independent 6-month periods, so 78% vs 90% is about 1.6 standard errors.

## E9 · Full 1,000,000-path runs (Python)

| Model | Runtime (1M × 252 days) |
|---|---|
| M0 | 4 s |
| M1 | 4 s |
| M2 | 11 s |
| M3 | 9 s |
| M4 | 31 s |

* Ablations use 250k paths each.
* Batch-means Monte Carlo standard errors: **MCSE of the 6-month median is $0.10**, and of the 12-month mean $0.15. Simulation noise is negligible next to model uncertainty.
* Convergence plot: `fig05_convergence.png`.

## E10 · [ERROR] figure defects

`fig04` drew per-dollar densities on a log axis, which visually distorted the shapes, and showed no price tick labels.
**[FIX]** Densities are now computed on log price with explicit $ ticks.

## E11 · [ERROR] shell redirect into a non-existent folder

`Rscript … > outputs/r/run_r_engine_log.txt` failed because `outputs/r/` did not exist yet; R creates it only once it runs.
**[FIX]** The folder is created before launching. The R scripts also call `dir.create()` themselves.

## E12 · Cross-checks

**fable (R, tidyverts).** ARIMA picked ARIMA(2,1,0) with drift; ETS(A,Ad,N); RW with drift; and an equal-weight combination. All fitted on 10 years of daily log prices.

* **6-month medians:** ETS $161 < **MC flagship $182** < fable combination $188 < ARIMA/RW $203. The MC sits inside the fable range, near the combination; ARIMA/RW use the unshrunk 55% historical drift.
* **Lower tail:** the MC lower tail is much fatter (6-month 5% quantile **$84** vs $106–117 for fable). That is expected: fable assumes constant, unconditional vol (~47%) and no jumps, while the MC conditions on today's 68% vol, the earnings event in 3 days and the black-swan hazards.
* **Walk-forward CRPS** at 6 months (month-end origins, 96 folds): ARIMA 0.230, RW-drift 0.229, combination 0.235, ETS 0.263. The **MC flagship is 0.234**, comparable to the best fable models.
* **Coverage:** fable's 90% intervals also cover only **80–82%**. **[FINDING]** The upside under-coverage is a property of the 2018–2026 sample (an unprecedented re-rating), common to every model class, not a defect specific to the MC.

**Python ↔ R.** See E13 and `outputs/r/python_vs_r.csv`.

**Python ↔ R (v2).** rugarch reproduced the `arch` GJR-GARCH estimates to 3–4 decimal places (α 0.0405, γ 0.0780, β 0.8867, ν 6.35). CAPM β was identical at 2.12. Across 1M paths, every flagship quantile at every horizon agreed within **0.08%**, and the legacy GBM within 0.5%.

## E13 · Independent review by the Claude Fable model

The full code base and all outputs were given to a separate **Claude Fable 5.2** agent acting as a read-only referee. "Fable 2.0", as requested, is not a released model name, so Fable 5.2 was used; the R `fable` package cross-check in E12 covers the other reading of the request.

**Verified correct by the referee** (code reading plus independent numerical checks):

* mean preservation (flagship 12-month mean 228.85 ± 0.15 vs theoretical 228.93);
* all jump compensators;
* t-scaling, the GARCH recursion and earnings-day alignment (mean |r| on reaction days 6.8% vs 1.7% on report days);
* RNG streams, drawdown and the batch-means MCSE;
* no material look-ahead in the backtest;
* all headline numbers reproduce.

**Findings, and what was done:**

| # | Referee finding | Verdict | Action (v3) |
|---|---|---|---|
| A1 | `vol_multiplier` was applied to **variance**, so "×2.5" meant vol ×1.58. Shared by both engines, so the Python↔R check could not catch it | **Accepted, a specification bug** | Variance overlay is now vm² − 1 in both engines; new regression test `test_black_swan_vol_multiplier_scales_volatility_not_variance` |
| A2 | My E8 claim that the misses are "on the upside" is **wrong for v2**: 13 outcomes above the 95% quantile and 8 below the 5% quantile, so under-dispersion is two-sided (cov50 only 41%). The v1 split (5/16) did not carry over | **Accepted, a reporting error** | Corrected in the report; the backtest now outputs both tails and a block-bootstrap CI on coverage |
| B1 | The drift drives the headline, so P(up) is conditional on it | Accepted | The report now leads with a drift-scenario table (0% / CAPM / mixture / 30% / no shrinkage) |
| B2 | The prior-SD switch was informed by the same backtest (data snooping) | Accepted | Stated explicitly. The v2/v3 backtest numbers for M4 are not purely out-of-sample. Panel validation (e.g. SMH constituents) listed as future work |
| B3 | "BMA" is a fixed 50/50 mixture, not marginal-likelihood weighted | Accepted | Renamed "equal-weight prior mixture" |
| B4 | Do not add an upside "re-rating" jump (hindsight fitting). Widen symmetrically, e.g. with GARCH parameter uncertainty | Accepted | **Per-path draws of (ω, α, γ, β, ν) from the MLE covariance**, with invalid draws rejected; ablation A8 |
| B5 | Tail double counting: GARCH-t already reproduces the −20% days (2020-03-16, 2025-01-27), and no ≤ −25% day exists in 11.8 years | Accepted | Systemic crash jump changed from N(−30%, 10%) to **N(−20%, 8%)**; the (now stronger) after-shock carries the multi-day crash |
| B6 | Compensation adds about +6.9%/yr of drift on no-event paths | Accepted | Stated as an explicit assumption; A3 gives the uncompensated alternative |
| B7 | "35% black swan" is mostly the governance process | Accepted | P(event) now reported by type |
| B8 | Live-only features (implied-move earnings scale, 0.60 governance hazard, today's 68% vol) are not backtested | Accepted | Stated in the limitations |
| B9 | Bartlett-HAC DM at T = 96 over-rejects | Accepted | Harvey–Leybourne–Newbold correction; **common random numbers** across models in the backtest |
| C | Implied-move strip mixed E\|X\|² with a variance; M3 started from the filtered rather than the predicted state; R misaligned non-trading-day reports; `min_train_days` unused; drawdown definition unlabelled | Accepted | Numerical solve for the jump scale; one-step propagation p₀·P; R alignment fixed; `min_train_days` enforced; drawdown labelled "from S₀ onward" |
| C | The fable RW/ARIMA cross-check carries the unshrunk 10-year drift, so it is not independent evidence on drift | Accepted | Noted in the report |
| C | The t-distribution Itô term −½h is the Gaussian correction (E[e^{σt}] is formally infinite) | Noted | Harmless empirically: means are preserved to within MCSE (unit tests) |

## E14 · [ERROR] shell heredoc quoting

Applying the v3 patch through a long inline heredoc failed: `unexpected EOF while looking for matching '`.
**[FIX]** Patches are written as standalone Python scripts and every replacement is asserted, so a silent no-op is impossible.

## E15 · [ERROR] rugarch `vcov()` has no dimnames

v3's R engine failed with `vcov(fit)[pn, pn]: no 'dimnames' attribute`.
**[FIX]** Assign `names(coef(fit))` as dimnames before subsetting.

## E16 · v3 results (final)

**Verification.** 10/10 unit tests pass, including the two new v3 regression tests.

**Calibration changes.** The earnings jump scale for 18 Nov is now solved numerically: **9.0%** (v2: 8.6%). The model's median absolute reaction-day move is 7.4%.

**Flagship (1M paths):**

| Horizon | Median | 90% interval | P(up) |
|---|---|---|---|
| 6 months | **$181.8** | $80.2–$340.0 | 60.7% |
| 12 months | **$201.6** | $64.7–$481.9 | 64.4% |

**Changes vs v2:**

* **Medians are essentially unchanged.** The centre is driven by the drift, which v3 does not change.
* **Lower tails are fatter despite the smaller systemic jump.** The 6-month 5% quantile moved from 83.7 to 80.2 and the 12-month one from 70.7 to 64.7: the corrected (stronger) volatility after-shocks outweigh the smaller jump.
* **P(touch < $120)** is 46.0% (v2: 45.0%).
* **Black-swan probability by type:** governance 23.1%, systemic 11.4%, geopolitical 3.9%; any of them 34.6%.

**Python ↔ R (v3).** Maximum relative difference on flagship quantiles is 0.21%; legacy GBM is within 0.4%.

**Backtest (v3, with common random numbers):**

| Flagship | 90% coverage | Block-bootstrap 90% CI | Below 5% / above 95% | CRPS |
|---|---|---|---|---|
| 21 days | 90.6% | [85.4, 94.8] | 3.1% / 6.3% | 0.0821 (best of all models) |
| 126 days | 79.2% | [69.8, 89.6] | 6.3% / 14.6% | 0.2337 |

* **DM with HLN correction, M4 vs M1 at 126 days: p = 0.007.** The result is unchanged in substance.
* **GARCH parameter uncertainty is a small effect** (ablation A8: the 6-month 5% quantile moves from 81.1 to 80.2). The 6-month under-dispersion therefore cannot be blamed on estimation noise. It reflects volatility regimes beyond a 10-year GARCH sample.
* Further widening was **deliberately not tuned** on this single-stock backtest; doing so would repeat the data-snooping problem in B2. Panel validation is recorded as future work.

**Drift scenarios.** The 12-month P(up) is 41% at 0% drift, 52% under CAPM, 64% under the flagship mixture and 77% with no shrinkage. The report now leads with this table.

**Reports.** Rewritten for v3 and rendered to self-contained HTML (`reports/render_html.sh`).

## E18 · 16 Nov 2026: earnings-eve analysis and the interactive presentation

**Context check.** No 16 Nov price is available yet (pre-market), so the valuation stays at the 13 Nov close of $162.85.

* **Previews:** guidance is $108B ± 2% with no China data-centre revenue, consensus about $109B / EPS $2.47, and Colette Kress is interim CEO.
* **Options:** the implied move (about 9.6%) is far above recent quarters (5.4–6.5%).

**[FINDING] Calibration check.** The model's own reaction distribution has a mean absolute move of **9.58%** against the 9.6% options-implied move. This confirms the v3 numerical solve for the jump scale; the v2 √(implied² − h) approximation would have given about 9.2%.

**New analysis.** `python/earnings_scenarios.py` re-runs the flagship model with the 18 Nov reaction fixed at −20 / −12 / −6 / 0 / +6 / +12 / +20%. Results are in report §4.5. The 6-month median ranges from $147 to $220: the earnings outcome matters more than the drift assumption at that horizon.

**Presentation.** `docs/index.html` is an interactive 14-slide deck (GitHub-Pages ready), with data from `python/build_presentation_data.py`.

* **Exact numbers:** the builder re-simulates with the same seeds. `SeedSequence` children depend only on the chunk index, so the first 100k paths are bit-identical to the 1M run and every number matches the report. Verified: the 6-month median is $181.83 in both.
* **Bugs found and fixed while checking in the browser:**
  * the price-history y-domain clipped early-2024 prices;
  * the fan-chart sample paths spilled outside the plot (now clipped);
  * a CSS fade-in animation overrode SVG `opacity`, rendering the 16% area fill fully opaque (now `fill-opacity`);
  * hash links did not navigate (added a `hashchange` handler);
  * port 8765 was already taken by an unrelated local server, so testing moved to port 8799.
* **Verified:** desktop light and dark themes, 375 px phone width (no horizontal overflow), the scenario slider, and the probability calculator (touch-$120 = 46%, matching the report).

## E19 · 17 Nov 2026: re-run on the 16 Nov close

**Data.** Refreshed through 16 Nov (NVDA close $156.14, −4.1%). The run happened before the US open on 17 Nov, so no partial 17 Nov bar was used.

**Inputs changed.**

* `valuation_date`: 2026-11-13 → 2026-11-16.
* `next_report_implied_abs_move`: 0.096 → 0.085. Report-specific estimates on 16–17 Nov were Cboe ~8%, BigGo 8.27% and TipRanks 8.83%. A 10.3% Nov-20-expiry straddle was excluded because it spans extra trading days.
* The 13 Nov outputs were archived to `outputs/archive/2026-11-13/`.

**[ERROR] → [FIX]** `run_forecast.py` hard-coded the earnings reaction as day 3 (`d[:, 2] - d[:, 1]`), which was correct only for the 13 Nov valuation. With the reaction on day 2, the median earnings-day move came out as 2.5% and the conditional P(up) figures were misaligned. It now reads the step from the calibrated earnings calendar, giving a median move of 6.5% and P(up in 12m) of 70% after a positive reaction vs 59% after a negative one. No other output was affected: the simulation itself always used the calibrated steps.

**Presentation.** Hard-coded 13 Nov numbers in the slide text (−32%, $162.85, ±9.6%, the conclusion figures) were replaced with values read from `docs/data.js`, so future re-runs update the deck automatically. Verified: no empty fields and no console errors.

**Results.** See the "Latest update" section at the top of the report.

* Medians fell about 4%, in proportion to the price.
* P(touch $120) rose from 46% to 51%.
* The earnings mean absolute move of 8.5% matches the new implied move.
* Python vs R: within 0.26%.
* All 10 unit tests pass.

## E20 · 18 Nov 2026: daily re-runs for earnings week (automation)

**Goal.** Re-run the full pipeline after every US close from 17 to 20 Nov, so that the forecast moves from "earnings eve" to "post-earnings" without hand edits.

**Changes.**

* **[FIX] Partial sessions.** During US trading hours Yahoo returns the live price as the last daily row. On 17 Nov (Singapore evening) this produced a "17 Nov close" of $153.44 that was really an intraday print. `fetch_data.py` now drops today's row until 16:30 ET.
* **[FIX] The implied move is tied to one report.** `next_report_implied_abs_move` used to apply to whichever report came next. Once the 17 Nov reaction is in the price, the next report is February 2027, and the November straddle must not be used for it. The config now names the report (`implied_move_report_date`). Python and R both fall back to the 12-quarter average reaction for a report with no quote. New unit test: `test_implied_move_switches_off_after_its_report`.
* **[FIX] Unsorted checkpoints.** `earnings_scenarios.py` passed `[step, 21, 126, 252]` to the simulator, which needs ascending checkpoints. With the February report (step about 66), the 21-day checkpoint would never have been recorded. The script now sorts the checkpoints and maps them by day.
* **Deck.** The hero line, earnings pill, earnings slide, fan-chart marker, earnings-history label and "This week" card now read the next and last report from `data.js`. After the reaction they switch automatically to post-earnings wording.
* **`python/daily_update.py`.** Each run does the following:
  1. fetches data and exits if there is no new completed session;
  2. archives the previous run to `outputs/archive/<date>/` and rolls `valuation_date`;
  3. runs tests, the Python 1M-path forecast, the backtest, the R engine, fable, the earnings scenarios and the deck build;
  4. appends `outputs/daily/history.csv`;
  5. regenerates the marked blocks in README.md and in this report, then re-renders the HTML.

  Narrative text and commits stay manual (a scheduled task does them each morning, Singapore time).

  **Update (18 Nov):** the schedule was extended from earnings week to every weekday (07:30 SGT, Mon–Fri). Because the runs are now open-ended, the per-run archive keeps tables, logs, deck data and the exact config but not the figures (about 0.5 MB instead of 1.7 MB a day). Figures are reproducible from the archived config and the fixed seed.

**Check.** I ran a scratch copy with the valuation date set to 18 Nov and 100k paths. In both Python and R the next jump moved to step 66 (25 Feb 2027) with the historical scale of 5.46%. I inspected the deck in the post-earnings state in a browser, and there were no console errors.

## E21 · 18 Nov 2026: daily re-run on the 17 Nov close, and two bugs found by the first automated run

**What happened.** The first scheduled run (09:26 SGT) archived the 16 Nov run and rolled the valuation date. It then crashed in `run_forecast.py` with "Axis limits cannot be NaN". It pushed nothing but left a half-updated working tree.

* **[ERROR → FIX] Blank-price rows.** Yahoo had published a 17 Nov row with volume but empty OHLC. The 16:30 ET partial-session guard did not catch it, because the row was dated correctly. `fetch_data.py`, `data.load_prices` and both R loaders now drop rows with a missing close.
* **[ERROR → FIX] Reaction on step 1.** With valuation on the report day (17 Nov), the reaction is step 1. `earnings_scenarios.py` asked the simulator for checkpoint 0, which never exists, so the earnings-day distribution came out NaN (mean |move| NaN, P(>10%) 0). It now uses S0 as the base when the step is 1, and it asserts that every move is finite. `run_forecast.py` already handled step 1 correctly (E19 fix).
* **[FIX] Generated README table header** was missing a column separator.
* **New: `python/build_standalone.py`.** The user reported that the files would not open. The deck (`docs/index.html`) loads `docs/data.js` and links to Markdown, so opened alone (download, attachment, GitHub view) it is blank. GitHub Pages is not available for this private repository on a free plan. The new script writes `deliverables/` with the following:
  * a one-file deck with the data inlined;
  * the self-contained report and log HTML;
  * a PDF of the report.

  `daily_update.py` now runs it every day.

**Re-run (manual, 14:32 SGT).** The valuation date is 17 Nov 2026 (close $155.46) and the next report is 17 Nov (implied 8.5%, step 1). Flagship medians are $157.7, $173.7 and $191.4 at 1, 6 and 12 months, with P(up at 12 months) of 64.1%. Python vs R max relative difference: 0.55%. The scheduled task had appended an estimated 2027-11-17 report date (task step 2a); I kept it.

## E22 · 20 Nov 2026: daily re-run on the 19 Nov close

* **Inputs.** Close $145.98 on 19 Nov 2026 (previous run: 17 Nov, $155.46). The pipeline set the valuation date to 19 Nov. Next report modelled: 24 Feb 2027 (estimate; not confirmed by NVIDIA). Calendar check: four future report dates present; NYSE holiday list runs past Dec 2027; no options-implied move (next report more than five trading days away).
* **Config changes.** None.
* **Headline.** Flagship medians $149.4 / $164.3 / $180.9 at 1, 6 and 12 months (previous run $157.7 / $173.7 / $191.4). P(up) at 12 months 64.9% (64.1%). P(touch $120) 57% (51%). P(at least one black swan) 34%.
* **Python vs R.** Max relative difference 0.24% (pipeline gate below 1%). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-11-19.
* **Pipeline.** Exit code 0 with no errors or retries.
* **Trial and error.** Market-context searches returned mixed November 2025 (fiscal Q3 2026) coverage and inconsistent dates. Those items were excluded. The sources do not explain the 17–19 Nov decline, and the write-up says so.
* **Open item.** The report header (line 3) still shows the 13 Nov valuation date from the original write-up. It is outside the generated and narrative blocks, so it was left unchanged.

## E23 · 23 Nov 2026: daily re-run on the 20 Nov close

* **Inputs.** Close $125.53 on 20 Nov 2026 (previous run: 19 Nov, $145.98). The pipeline set the valuation date to 20 Nov. Next report modelled: 24 Feb 2027 (estimate; not confirmed by NVIDIA). Calendar check: four future report dates present; NYSE holiday list runs past Dec 2027; no options-implied move (next report more than five trading days away). Config changes: none.
* **Headline.** Flagship medians $126.6 / $136.7 / $149.2 at 1, 6 and 12 months (previous run $149.4 / $164.3 / $180.9). P(up) at 12 months 60.6% (64.9%). P(touch $120) 87% (57%). P(at least one black swan) 34%.
* **Python vs R.** Max relative difference 0.27% (pipeline gate below 1%). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-11-20.
* **Pipeline.** Exit code 0 with no errors or retries.
* **Market context gap.** Searches found coverage of 17–19 Nov but nothing on the 20 Nov session. The close is corroborated by the price files only: NVDA volume about twice the prior day, SMH about −10.6%, SPY about −3.6%, VIX 35.9. Cause not established; the report says so.
* **Trial and error.** Two extended searches and three standard searches returned mostly November 2025 items; those were excluded.

## E24 · 24 Nov 2026: daily re-run on the 23 Nov close (blank Yahoo close, filled from a second source)

* **Problem.** The 07:30 SGT scheduled run exited 3 ("no new close"). Yahoo's 23 Nov daily rows for NVDA, SPY and SMH had open, high and volume but a blank close, so `fetch_data.py` dropped them. ^VIX already had 23 Nov. This is the same failure mode as 17 Nov (E21).
* **[FIX] `fetch_data.py` fallback.** When the latest completed session's daily close is blank, the script now fills it from Yahoo's regular-market quote (`get_history_metadata`). It does so only if the quote is stamped at or after 16:00 ET on that date and agrees with the last 5-minute bar to within 0.5%. Missing open, high and low values are filled from the intraday bars. Each fill is printed to `outputs/daily/logs/fetch_data.txt`; otherwise the row is still dropped.
* **First attempt failed.** `regularMarketTime` comes back as a tz-aware datetime, not epoch seconds (yfinance 1.8.0). The script now handles both.
* **Filled values.** All three quotes were stamped 16:00 ET. NVDA $165.05 (last 5m bar $165.18), SPY $722.29 ($722.39), SMH $460.18 ($460.16). The NVDA close (+31.5%) is corroborated by news: the board reinstated Jensen Huang as CEO and the stock closed up about 31% (Fortune, CNN, Yahoo Finance).
* **Inputs.** Close $165.05 on 23 Nov 2026 (previous run: 20 Nov, $125.53). Valuation date 23 Nov. Next report modelled: 24 Feb 2027 (estimate). Calendar check: four future report dates present; holidays run to 24 Dec 2027; no options-implied move. Config changes: valuation_date only.
* **Headline.** Flagship medians $164.3 / $175.9 / $192.4 at 1, 6 and 12 months (previous $126.6 / $136.7 / $149.2). P(up) at 12 months 58.7% (60.6%). P(touch $120) 57% (87%). Median drawdown 47%. Current volatility 132% annualised (103%).
* **Python vs R.** Max relative difference 0.73% (gate below 1%; the widest of the daily runs so far, in line with higher volatility). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-11-23.
* **Pipeline.** `daily_update.py` (re-fetching through the patched code) exited 0.
* **Watch item.** The fallback trusts a single vendor's two endpoints. If Yahoo later publishes a different official close for 23 Nov, the next fetch overwrites the filled row with that value.

## E25 · 28 Nov 2026: daily re-run on the 24 Nov close (Python-vs-R gate breached)

* **Run.** The scheduled run on 25 Nov completed `daily_update.py` (exit 0) on the 24 Nov close, but its narrative, research-log entry and commit were never written. The 28 Nov scheduled run found the uncommitted outputs and stopped. On the user's instruction, the 25 Nov outputs were kept unchanged and the write-up was completed on 28 Nov. Closes for 25 and 27 Nov are not yet analysed.
* **Inputs.** Close $155.38 on 24 Nov 2026 (previous run: 23 Nov, $165.05, −5.9%). Valuation date 24 Nov. Next report modelled: 24 Feb 2027 (estimate); no options-implied move. Config changes: valuation_date only.
* **Market context.** This was the session after Huang's reinstatement (NVIDIA 8-K, 23 Nov). Reports describe an intraday low near $150.58 before a statement from Huang briefly lifted the stock (FourWeekMBA). No source found here explains the full-day fall.
* **Headline.** Flagship medians $154.9 / $165.2 / $181.0 at 1, 6 and 12 months (previous $164.3 / $175.9 / $192.4). P(up) at 12 months 58.7% (58.7%). P(touch $120) 62% (57%). Median drawdown 47%. Current volatility 129% annualised (132%).
* **Python vs R: gate breached.** Max relative difference 1.28% (gate: below 1%). The breach is the flagship 6-month q05: R $50.09 vs Python $49.46. The 12-month q05 differs by 0.65% and the 3-month q05 by 0.45%. Medians and q95 agree to within 0.2%.
* **Trend.** The gap has widened over the last three runs (0.27% → 0.73% → 1.28%) as volatility rose. The Python q05 Monte Carlo standard error is only about 0.2%, so this looks like a small difference between the engines in the left tail (the GARCH or black-swan interaction under very high current volatility), not sampling noise. To investigate before relying on lower-tail quantiles.
* **Other checks.** q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-11-24.

## E26 · 28 Nov 2026: public showcase (GitHub Pages)

* **Goal.** Make the repository public with the interactive deck, not the code, as its front page.
* **Pages.** The site is served from `main:/docs`. `docs/index.html` is the deck. `build_standalone.py` now also copies the report (`report.html`), the log (`research-log.html`) and the PDF into `docs/`, and adds `.nojekyll`. The deck's buttons point there, plus a link to the repository. Previously they linked to `../reports/*.md`, which Pages cannot serve. Open Graph and Twitter-card tags plus a favicon were added for link previews.
* **[FIX] Fan chart after the volatility spike.** The y-axis was fixed at $25–$760. With current GARCH volatility near 130%, the 1% path ends at $11, so its label fell outside the card and the bands spilled past the plot. The axis now adapts to the data, the bands are clipped to the plot, and the end labels are clamped inside it and kept at least 13 px apart.
* **Stale deck text.** The title slide now mentions the CEO's reinstatement. The price-history chart marks the 20 Nov sell-off (−14%) and the 23 Nov reinstatement (+31%). The cross-check note shows the computed Python-vs-R gap (it said "within 0.2%"), and the "This week" card names the valuation date.
* **Screenshots.** Headless Chrome with `--virtual-time-budget` captured slides mid-animation (faded title, missing bands). `python/capture_screenshots.py` instead drives Chrome through the DevTools protocol in real time and waits 4.5 s per slide. It writes `docs/assets/` (six slides, a 1200×630 preview and a tour GIF, 1.7 MB) and runs at the end of `daily_update.py` on a best-effort basis.
* **README** now leads with the deck: an "Open" link, the tour GIF and a six-slide gallery, with each image linking to its slide. The code and reproduction steps sit below.
* **Reproducibility note.** Rebuilding `data.js` with the same seed changed only the last digit of a few regime-switching histogram bins. The statsmodels Markov fit is not bit-exact across runs, so that statement in the README was softened.
* **Pushed with it:** the 24 Nov re-run (E25), which a scheduled run had held back because Python vs R breached the 1% gate (1.28%, in the far left tail). It is published as documented; the investigation is still open.

## E27 · 30 Nov 2026: daily re-run on the 27 Nov close

* **Inputs.** Close $150.49 on 27 Nov 2026, a shortened post-Thanksgiving session (previous run: 24 Nov, $155.38, −3.1%). Valuation date 27 Nov. The 25 Nov close ($149.30) was never run on its own; it enters only as history. No blank closes; no fallback fills.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announcement yet of the Q4 FY2027 date (last year's was announced on 28 Jan). Holidays run to 24 Dec 2027, which covers 13 months. No options-implied move (next report is outside 5 trading days). Config changes: valuation_date only.
* **Market context.** NVDA underperformed on both sessions: −3.9% on 25 Nov (SPY −0.3%, SMH −1.0%) and +0.8% on 27 Nov (SPY +1.6%, SMH +4.2%). No mainstream source found explaining either move. Open items in the news: the reported SEC investigation and Huang's 1 Dec appearance (Star-Advertiser, citing the WSJ).
* **Headline.** Flagship medians $151.1 / $162.3 / $178.1 at 1, 6 and 12 months (previous $154.9 / $165.2 / $181.0). P(up) at 12 months 60.0% (58.7%). P(touch $120) 64% (62%). Median drawdown 45% (47%). Current volatility 116% annualised (129%).
* **Python vs R.** Max relative difference 0.88%, back under the 1% gate (1.28% on 24 Nov). This fits the E25 reading that the left-tail gap scales with current volatility. The investigation stays open because the gap is still wider than the 0.2–0.3% seen at normal volatility. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-11-27.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 10 minutes.

## E28 · 1 Dec 2026: daily re-run on the 30 Nov close

* **Inputs.** Close $152.55 on 30 Nov 2026 (previous run: 27 Nov, $150.49, +1.4%). Valuation date 30 Nov. No blank closes; no fallback fills. The full-history Yahoo re-download again changed old adjusted prices only in the last floating-point digits.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). The weekly date search was not repeated (done 30 Nov; the next report is more than 30 days away). Holidays run to 24 Dec 2027, and no NYSE holiday falls between then and 1 Jan 2028 (13 months out; New Year's Day 2028 is a Saturday and is not observed). 2028 holidays should be appended before mid-December, when MLK Day (17 Jan 2028) enters the 13-month window. No options-implied move. Config changes: valuation_date only.
* **Market context.** NVDA +1.4%, again behind SMH (+2.1%), with SPY +0.6% and the VIX down from 23.8 to 22.0 (project price files). Volume was about 280m shares. No mainstream source explaining the session was found. The SEC disclosure investigation remains the main open item.
* **Headline.** Flagship medians $153.7 / $165.7 / $182.4 at 1, 6 and 12 months (previous $151.1 / $162.3 / $178.1). P(up) at 12 months 60.8% (60.0%). P(touch $120) 61% (64%). Median drawdown 44% (45%). Current volatility 109% annualised (116%).
* **Python vs R.** Max relative difference 0.33% (0.88% previously; 1.28% on 24 Nov), close to the 0.2–0.3% seen at normal volatility. This is further support for the volatility-scaling explanation in E25/E27. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-11-30.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 10 minutes.

## E29 · 2 Dec 2026: daily re-run on the 1 Dec close

* **Inputs.** Close $156.67 on 1 Dec 2026 (previous run: 30 Nov, $152.55, +2.7%). Valuation date 1 Dec. No blank closes; no fallback fills.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). The weekly date search was not repeated (done 30 Nov; next report more than 30 days away). Holidays run to 24 Dec 2027; no NYSE holiday falls between then and 2 Jan 2028 (13 months out). 2028 holidays still need appending before mid-December (MLK Day, 17 Jan 2028). No options-implied move. Config changes: valuation_date only.
* **Market context.** NVDA +2.7%, behind SMH (+4.0%), with SPY +0.8% and the VIX down from 22.0 to 19.3 (project price files). Volume about 232m shares. The company-specific event was Jensen Huang's scheduled closed-door House committee interviews on 1 Dec (Axios, Al Jazeera, Newsquawk); no report of their outcome was found.
* **Headline.** Flagship medians $158.3 / $171.6 / $189.0 at 1, 6 and 12 months (previous $153.7 / $165.7 / $182.4). P(up) at 12 months 61.6% (60.8%). P(touch $120) 56% (61%). Median drawdown 43% (44%). Current volatility 103% annualised (109%).
* **Python vs R.** Max relative difference 0.995%, only just inside the 1% gate (0.33% on 30 Nov). The gap is confined to the flagship 12-month q05 (R $51.16 vs Python $50.66, about 3.5 Python MCSEs); all other flagship quantiles agree within 0.22% and the GBM benchmark within 0.20%. Because current volatility fell, this does not fit the E25/E27 volatility-scaling explanation; a likely cause is the two engines' different random streams interacting with the black-swan/drawdown left tail, but that is not verified. Worth watching: if the next run breaches 1%, investigate the q05 tail directly rather than re-running. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-01.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 9 minutes.

## E30 · 15 Dec 2026: daily re-run on the 14 Dec close

* **Gap.** The 3 Dec run (for the 2 Dec close) was cut off during the Python forecast step. It left uncommitted data, config (valuation_date 2026-12-02), partial outputs and `outputs/archive/2026-12-01/`. Each scheduled run from 4 to 14 Dec stopped at the pre-check on those files, so no closes from 2 to 11 Dec were analysed. On 15 Dec, with the owner's approval, the partial run was set aside with `git stash -u` (kept as `stash@{0}`, "partial 2 Dec run"). OneDrive locked the empty archive folders, so the stash saved everything but did not clean the tree. The tracked files were restored with `git checkout` and the empty folders removed by hand; otherwise `archive()` would have skipped archiving the 1 Dec run.
* **Inputs.** Close $123.62 on 14 Dec 2026 (previous run: 1 Dec, $156.67, −21.1%; −21.0% adjusted). Valuation date 14 Dec. The Yahoo re-download rescaled pre-2 Dec prices by about 0.998 for the $0.25 dividend that went ex on 2 Dec. No blank closes; no fallback fills.
* **Calendar.** Appended the nine 2028 NYSE holidays (17 Jan, 21 Feb, 14 Apr, 29 May, 19 Jun, 4 Jul, 4 Sep, 23 Nov, 25 Dec; no New Year holiday, since 1 Jan 2028 is a Saturday). Source: the NYSE Group 2026–2028 holiday calendar ([Business Wire, 23 Dec 2025](https://www.businesswire.com/news/home/20251223981478/en/NYSE-Group-Announces-2026-2027-and-2028-Holiday-and-Early-Closings-Calendar)). Weekly date search: NVIDIA has not announced its Q4 FY2027 date, so 24 Feb 2027 stays an estimate; four future report dates are present. No options-implied move. Config changes: the holidays above and valuation_date.
* **Market context.** NVDA −21% over nine sessions vs SMH −11.2%, SPY −5.6%; VIX 19.3 → 24.6. Delayed 10-Q filed 9 Dec with material control weaknesses and possibly material export-control fines (SCMP, Newsquawk, Finimize); −5.5% on 10 Dec. The 14 Dec close is the 2026 low.
* **Headline.** Flagship medians $125.8 / $136.7 / $150.3 at 1, 6 and 12 months (previous $158.3 / $171.6 / $189.0). P(up) at 12 months 62.8% (61.6%). P(touch $120) 88% (56%; mechanical, $120 is 2.9% below the close). Median drawdown 41% (43%). Current volatility 84% annualised (103%); drift posterior mean 31.9% (33.4%).
* **Python vs R.** Max relative difference 0.45% (legacy-GBM 12-month q95); the flagship 12-month q05 that sat at 0.99% in E29 now agrees to 0.24%. That supports reading E29 as a random-stream tail fluctuation, not a systematic gap. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-14.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 8.5 minutes.

## E31 · 16 Dec 2026: daily re-run on the 15 Dec close

* **Inputs.** Close $119.22 on 15 Dec 2026 (previous run: 14 Dec, $123.62, −3.6%). Valuation date 15 Dec. No blank closes; no fallback fills.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). The weekly date search was not repeated (done 15 Dec; the next report is more than 30 days away). Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only.
* **Market context.** NVDA −3.6% vs SMH −1.3% and SPY −1.3%; VIX 24.6 → 25.4 (project price files). Hot November core PPI (+0.4% vs 0.2% expected), fears of 2027 Fed rate rises and AI-financing worries (CNBC); scrutiny since Huang's reinstatement and concern about chips reaching China (Yahoo Finance). Bank of America cut its target from $280 to $180 on 14 Dec (IBTimes), which E30 had not found. Lowest close since May 2025.
* **Headline.** Flagship medians $121.4 / $131.8 / $144.6 at 1, 6 and 12 months (previous $125.8 / $136.7 / $150.3). P(up) at 12 months 62.7% (62.8%). P(touch $100) 64% (59%). Median drawdown 41% (41%). Current volatility 82% annualised (84%); drift posterior mean 31.7% (31.9%).
* **Touch level now degenerate.** The close is below $120, so P(touch $120) is 100% by construction. The generated README and report blocks, the history table and the deck still show it as a headline risk. The fixed levels ($120, $100, $80) were left alone because changing them is a design decision; levels set relative to the close would avoid the problem.
* **Python vs R.** Max relative difference 0.50% (legacy-GBM 12-month q95); largest flagship gap 0.48% (12-month q05). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-15.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 8.5 minutes.

## E32 · 17 Dec 2026: daily re-run on the 16 Dec close

* **Inputs.** Close $123.28 on 16 Dec 2026 (previous run: 15 Dec, $119.22, +3.4%). Valuation date 16 Dec. No blank closes; no fallback fills. Yahoo revised the 15 Dec NVDA volume from 296m to 304m shares; the 15 Dec close did not change.
* **Late start.** The 07:30 task ran at 22:55 Singapore time (09:55 New York), while the 17 Dec session was open. `fetch_data.py` discards unfinished sessions, and all four price files end on 16 Dec, so no live price entered the run.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announced Q4 FY2027 date. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only.
* **Market context.** NVDA +3.4% vs SMH +5.5% and SPY +1.1%; VIX 25.4 → 23.8 (project price files). Chip-led rebound: Apple–Micron $8.5bn memory deal (CNBC), and China's readout that the US is willing to export more chips (Gotrade). Intraday 52-week low of $118.25. No company-specific cause found.
* **Source problem.** One search summary dated a Fed rate rise to 16 Dec. The articles behind it are from 9 Dec, so it was not used. Session coverage came from reading the recap pages directly.
* **Headline.** Flagship medians $125.7 / $136.7 / $150.2 at 1, 6 and 12 months (previous $121.4 / $131.8 / $144.6). P(up) at 12 months 63.2% (62.7%). P(touch $100) 59% (64%). Median drawdown 40% (41%). Current volatility 78% annualised (82%); drift posterior mean 31.8% (31.7%).
* **Touch level.** P(touch $120) is 89%, down from 100% by construction in E31, because the close is back above $120. It remains mostly a proximity effect; the fixed-level issue raised in E31 is still open.
* **Python vs R.** Max relative difference 0.46% (legacy-GBM 12-month q95); largest flagship gap 0.29% (12-month q95). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-16.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 8 minutes.

## E33 · 19 Dec 2026: daily re-run on the 18 Dec close

* **Inputs.** Close $141.22 on 18 Dec 2026 (previous run: 16 Dec, $123.28, +14.6%). Valuation date 18 Dec. The 17 Dec close ($137.77, +11.8%) has no run of its own: the task scheduled for 07:30 on 18 Dec fired at 09:26 on 19 Dec, after the 18 Dec close was in.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announced Q4 FY2027 date. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only (set by the pipeline).
* **Market context.** 17 Dec was a broad rally: SMH +8.3%, SPY +3.3%, VIX 23.8 → 20.4. On 18 Dec: SMH +0.5%, SPY +1.1%, VIX 17.4 (project price files). Lutnick's Senate Banking session on NVIDIA's China exports was scheduled for 17 Dec (CBS). Several searches found no article that explains the 17 Dec rally; many results were 2025 pages with matching dates and were not used.
* **Headline.** Flagship medians $144.0 / $157.1 / $173.1 at 1, 6 and 12 months (previous $125.7 / $136.7 / $150.2). P(up) at 12 months 63.5% (63.2%). P(touch $120) 65% (89%); P(touch $100) 43% (59%). Median drawdown 40%. P(regain ATH in 12 months) 28% (20%). Volatility 77.6% (78.2%); drift posterior mean 32.4% (31.8%).
* **Python vs R.** Max relative difference 0.47% (0.46% previously). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-18.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 10 minutes.
* **Data note.** The 18 Dec row in `nvda_daily_yf.csv` has a round close (141.22) and a non-round volume (375,444,553). This may be a provisional Yahoo figure; the next fetch should confirm it.

## E34 · 23 Dec 2026: daily re-run on the 22 Dec close

* **Gap.** The 22 Dec run (for the 21 Dec close, $141.44) stopped just after the R engine started. Its session had ended its turn while the pipeline was still running in the background, which probably killed the job. It left uncommitted data, config and partial outputs, so the scheduled 23 Dec run stopped at the pre-check. With the owner's approval the files were set aside with `git stash -u` ("partial 21 Dec run", now `stash@{0}`; the "partial 2 Dec run" stash from E30 is now `stash@{1}`). The 21 Dec close has no run of its own.
* **Stash problem, as in E30.** Git could not remove the empty `outputs/archive/2026-12-18/` folders (permission denied), so it saved everything but did not reset the tracked files. The stash was checked to be identical to the working tree, the files were restored with `git restore`, and the empty folders were removed; otherwise `archive()` would have skipped the 18 Dec run.
* **Inputs.** Close $134.93 on 22 Dec 2026 (previous run: 18 Dec, $141.22, −4.5%). Valuation date 22 Dec. Yahoo's daily bars had no 22 Dec close for NVDA, SPY and SMH, so `fetch_data.py` filled them from the 16:00 ET regular-market quotes; the last NVDA 5-minute bar was $134.91. The re-download confirmed the 18 Dec close queried in E33 ($141.22) and revised its volume from 375m to 381m shares.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). The 22 Dec session's search found no announced Q4 FY2027 date; it was not repeated. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only (set by the pipeline).
* **Market context.** NVDA −4.6% on 22 Dec vs SMH −4.7% and SPY −0.4%; VIX 17.0 → 17.4 (project price files). Congress sent a chip export-control bill to the President (AP; House vote after the 21 Dec close), and S&P cut NVIDIA's credit rating from AA to AA−, outlook negative (CNBC, Reuters). Standard searches returned 2025 pages with matching dates; extended searches found the right session.
* **Headline.** Flagship medians $137.8 / $150.2 / $165.2 at 1, 6 and 12 months (previous $144.0 / $157.1 / $173.1). P(up) at 12 months 63.7% (63.5%). P(touch $120) 72% (65%); P(touch $100) 47% (43%). Median drawdown 40% (40%). P(regain ATH in 12 months) 25% (28%). Volatility 74.5% (77.6%); drift posterior mean 31.9% (32.4%).
* **Python vs R.** Max relative difference 0.43% (legacy-GBM 12-month q95; 0.47% previously); largest flagship gap 0.42% (12-month q05). q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-22.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt after the clean-up, in about 8.5 minutes.

## E35 · 24 Dec 2026: daily re-run on the 23 Dec close

* **Inputs.** Close $140.81 on 23 Dec 2026 (previous run: 22 Dec, $134.93, +4.4%). Valuation date 23 Dec. All four price files end on 23 Dec. The re-download confirmed the 22 Dec closes that E34 filled from the 16:00 ET quotes (NVDA $134.93, SPY $728.70, SMH $443.85) and revised the 22 Dec NVDA volume from 203m to 207m shares.
* **Late start.** The 07:30 task ran at 14:41 Singapore time (01:41 New York), before the 24 Dec session, so no unfinished session was involved.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announced Q4 FY2027 date. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only (set by the pipeline).
* **Market context.** NVDA +4.4% vs SMH +1.8% and SPY +0.8%; VIX 17.4 → 15.7 (project price files). Trump's reservations about signing the chip export bill (ABC News, The Company Chronicle) and reports of a $250bn SpaceX chip order (Motley Fool; no company confirmation found). The US–China truce extension was announced after the close, so it is not treated as a driver, although one search summary listed it as one.
* **Headline.** Flagship medians $143.9 / $157.2 / $173.0 at 1, 6 and 12 months (previous $137.8 / $150.2 / $165.2). P(up) at 12 months 63.9% (63.7%). P(touch $120) 65% (72%); P(touch $100) 42% (47%). Median drawdown 39% (40%). P(regain ATH in 12 months) 28% (25%). Volatility 71.5% (74.5%); drift posterior mean 32.0% (31.9%).
* **Python vs R.** Max relative difference 0.56% (flagship 12-month q05: $54.30 vs $54.61), up from 0.43% but below the 1% limit; every flagship median agrees to within 0.12%. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-23.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 9 minutes; 11 unit tests passed.

## E36 · 28 Dec 2026: daily re-run on the 24 Dec close

* **Inputs.** Close $141.83 on 24 Dec 2026, an early-close session (previous run: 23 Dec, $140.81, +0.7%). Valuation date 24 Dec; the market was shut on 25 Dec. No blank closes; no fallback fills. The re-download confirmed the 23 Dec close and revised its volume from 198m to 200m shares.
* **Late start.** The 07:30 task ran at 22:49 Singapore time (09:49 New York), while the 28 Dec session was open. `fetch_data.py` discards unfinished sessions, and all four price files end on 24 Dec, so no live price entered the run.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announced Q4 FY2027 date. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only (set by the pipeline).
* **Market context.** NVDA +0.7% vs SMH −0.7% and SPY +0.8%; VIX 15.7 → 14.8 (project price files). Truce extension to 10 July 2027 and large technology stocks lifted the market (Anadolu); Trump said he will sign the chip export bill (AFP, StockAnalysis). No signature found as of this run. Journal Arta credits the unconfirmed SpaceX order for the NVDA gain, but the gain was no larger than the market's, so the report treats it as one outlet's view.
* **Headline.** Flagship medians $145.1 / $158.7 / $174.9 at 1, 6 and 12 months (previous $143.9 / $157.2 / $173.0). P(up) at 12 months 64.3% (63.9%). P(touch $120) 63% (65%); P(touch $100) 40% (42%). Median drawdown 39% (39%). P(regain ATH in 12 months) 28% (28%). Volatility 67.5% (71.5%); drift posterior mean 32.0% (32.0%).
* **Python vs R.** Max relative difference 0.40% (flagship 6-month q05), down from 0.56%; every flagship median agrees to within 0.10%. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-24.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 9 minutes; 11 unit tests passed.
* **Git warning.** One `git log` during the pre-check reported a loose object (the `outputs/figures` tree of the 22 Dec commit) as unreadable, "Permission denied". It read normally moments later, so this looks like a temporary file lock rather than corruption.

## E37 · 29 Dec 2026: daily re-run on the 28 Dec close

* **Inputs.** Close $141.85 on 28 Dec 2026 (previous run: 24 Dec, $141.83, +0.01%). Valuation date 28 Dec. Yahoo's daily bars had no 28 Dec close for NVDA, SPY and SMH, so `fetch_data.py` filled them from the 16:00 ET regular-market quotes; the last NVDA 5-minute bar was $141.87. The next fetch should confirm them, and the NVDA volume (140m shares) may be revised. The re-download left the 24 Dec NVDA close unchanged.
* **Timing.** The 07:30 task ran at 09:20 Singapore time (20:20 New York), after the 28 Dec close.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announced Q4 FY2027 date. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only (set by the pipeline).
* **Market context.** NVDA flat vs SMH +0.7% and SPY −0.2%; VIX 14.8 → 15.4 (project price files). Trump said on 27 Dec that he will let the chip export bill become law unsigned (CNBC), reversing his 24 Dec statement; NVDA was down 2.5% before the open (GuruFocus) and recovered by the close (The Company Chronicle). No source read explains the rebound.
* **Search notes.** Standard searches lagged the session; extended searches found it. The AP recap page refused the fetch. CNBC's live blog also lists a 2.97% NVDA fall in "extended trading"; it could not be confirmed as an after-close move, so the report leaves it out.
* **Headline.** Flagship medians $145.3 / $159.1 / $175.5 at 1, 6 and 12 months (previous $145.1 / $158.7 / $174.9). P(up) at 12 months 64.7% (64.3%). P(touch $120) 62% (63%); P(touch $100) 39% (40%). Median drawdown 39% (39%). P(regain ATH in 12 months) 28% (28%). Volatility 64.4% (67.5%); drift posterior mean 32.0% (32.0%).
* **Python vs R.** Max relative difference 0.32% (flagship 6-month q05), down from 0.40%; every flagship median agrees to within 0.21%. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-28.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 9 minutes; 11 unit tests passed.

## E38 · 31 Dec 2026: daily re-run on the 30 Dec close

* **Inputs.** Close $136.67 on 30 Dec 2026 (previous run: 28 Dec, $141.85, −3.7%). Valuation date 30 Dec. All four price files end on 30 Dec. The re-download confirmed the 28 Dec closes that E37 filled from the 16:00 ET quotes (NVDA $141.85, SPY $738.58; SMH moved from $451.88 to $451.71, which matches the adjustment for its $0.17 dividend on 29 Dec) and revised the 28 Dec NVDA volume from 140m to 142m shares.
* **Gap.** There was no run between 29 and 31 Dec, so the 29 Dec close ($140.11, −1.2%) has no run or archive of its own. It is in the price data and in the GARCH fit.
* **Late start.** The 07:30 task ran at 19:10 Singapore time (06:10 New York), before the 31 Dec session, so no unfinished session was involved.
* **Calendar check.** Four future report dates present (24 Feb, 26 May, 25 Aug, 17 Nov 2027, all estimates). A search found no announced Q4 FY2027 date; last year's was announced on 28 Jan. Holidays run to 25 Dec 2028. No options-implied move. Config changes: valuation_date only (set by the pipeline).
* **Market context.** On 30 Dec NVDA −2.5% vs SMH −1.6% and SPY −0.9%; VIX 15.6 → 16.8 (project price files). Fed minutes and technology weakness (CNBC), AI-spending doubts (FX Leaders), a Reuters report on Google's 2027 chip volumes (via The Next Web and TrendForce), and the export bill due to become law on 1 Jan (BigGo). No source establishes a single cause.
* **Search notes.** One search result gave a 30 Dec close of $138.75; the price file and two articles give $136.67. Reports of order cancellations at NVIDIA distributors were found only second-hand, and BigGo's Oracle–Broadcom chip story in one outlet only, so the report omits both.
* **Headline.** Flagship medians $140.1 / $153.5 / $169.2 at 1, 6 and 12 months (previous $145.3 / $159.1 / $175.5). P(up) at 12 months 64.9% (64.7%). P(touch $120) 67% (62%); P(touch $100) 42% (39%). Median drawdown 38% (39%). P(regain ATH in 12 months) 26% (28%). Volatility 60.6% (64.4%); drift posterior mean about 32% (32.0%).
* **Python vs R.** Max relative difference 0.50% (flagship 6-month q05: $69.97 vs $70.32), up from 0.32% but below the 1% limit; every flagship median agrees to within 0.07%. q05 < median < q95 at all horizons. `docs/data.js` carries valuation_date 2026-12-30.
* **Pipeline.** `daily_update.py` exited 0 on the first attempt, in about 9 minutes; 11 unit tests passed.

## E17 · What I would do next

1. **Panel validation** of the drift prior and the dispersion: the same pipeline on the 30 largest SMH constituents. This avoids tuning on one realised winner.
2. **Component-GARCH or stochastic volatility** to address the 6-month under-dispersion, judged on the panel.
3. **A post-earnings update on 18 Nov 2026:** set `valuation_date`, drop the first report date, refresh the implied move, and re-run the VS Code task "Run full pipeline".
4. **Joint simulation with SPY and SMH**, for portfolio-level risk.
