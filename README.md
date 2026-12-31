<div align="center">

# One million futures for NVIDIA

**A 1,000,000-path Monte Carlo forecast of the NVDA share price: GARCH volatility, earnings jumps and black-swan events, built twice (Python and R), tested out of sample, and re-run every trading day.**

### [▶ Open the interactive presentation](https://dannygzy.github.io/NVDIA_Forecast-Analysis/)

[Research report](https://dannygzy.github.io/NVDIA_Forecast-Analysis/report.html) · [Report (PDF)](https://dannygzy.github.io/NVDIA_Forecast-Analysis/NVDA_MonteCarlo_Research_Report.pdf) · [Research log](https://dannygzy.github.io/NVDIA_Forecast-Analysis/research-log.html) · [How to reproduce](#reproduce)

[![A tour of the interactive presentation](docs/assets/tour.gif)](https://dannygzy.github.io/NVDIA_Forecast-Analysis/)

<sub>14 animated slides: fan chart, probability calculator, earnings-scenario slider, drift and black-swan explorers. Click the preview to open it. Use the arrow keys or swipe to move between slides, and press T for dark mode.</sub>

</div>

---

## Inside the presentation

<table>
<tr>
<td width="50%"><a href="https://dannygzy.github.io/NVDIA_Forecast-Analysis/#4"><img src="docs/assets/slide-04.png" alt="Fan chart of one million simulated price paths"></a><br><b>The fan of possible futures.</b> Where 50%, 90% and 98% of the paths lie on each day, with the earnings jump and sample paths.</td>
<td width="50%"><a href="https://dannygzy.github.io/NVDIA_Forecast-Analysis/#7"><img src="docs/assets/slide-07.png" alt="Probability calculator"></a><br><b>Ask the simulation.</b> Pick a price and a horizon and read the probability straight from the 1,000,000 paths.</td>
</tr>
<tr>
<td><a href="https://dannygzy.github.io/NVDIA_Forecast-Analysis/#8"><img src="docs/assets/slide-08.png" alt="Earnings reaction distribution and scenario slider"></a><br><b>What the next report could do.</b> The model's reaction-day distribution, and how each reaction would shift the 1-, 6- and 12-month outlook.</td>
<td><a href="https://dannygzy.github.io/NVDIA_Forecast-Analysis/#10"><img src="docs/assets/slide-10.png" alt="Drift scenarios"></a><br><b>The assumption that matters most.</b> How far the centre of the forecast moves under each drift belief, while the tail barely moves.</td>
</tr>
<tr>
<td><a href="https://dannygzy.github.io/NVDIA_Forecast-Analysis/#12"><img src="docs/assets/slide-12.png" alt="Out-of-sample validation"></a><br><b>Does it work?</b> 96 walk-forward forecasts (2018–2026), interval coverage with bootstrap confidence intervals, and the Python, R and fable cross-checks.</td>
<td><a href="https://dannygzy.github.io/NVDIA_Forecast-Analysis/"><img src="docs/assets/slide-01.png" alt="Title slide"></a><br><b>Updated every trading day.</b> A scheduled job fetches the latest close and re-runs all of it in Python and R. It then rebuilds the slides, report and screenshots.</td>
</tr>
</table>

<!-- DAILY-HEADLINE:START -->
## Headline (flagship model v3, 1,000,000 paths, 30 Dec 2026 close of $136.67)

Previous run: 28 Dec 2026 close of $141.85. Earlier runs are archived in `outputs/archive/` and listed in `outputs/daily/history.csv`.

| Horizon | Median | 90% interval | P(price above $136.67)* | Median in previous run |
|---|---|---|---|---|
| 1 month (1 Feb 2027) | $140 | $102 – $179 | 56% | $145 |
| 6 months (2 Jul 2027) | $154 | $70 – $274 | 62% | $159 |
| 12 months (31 Dec 2027) | $169 | $55 – $391 | 65% | $175 |

\*Conditional on the drift assumption (32% a year, posterior mean). See the drift-scenario table in the report for how much this matters.

**Earnings:**

* Latest realised earnings reaction: report of 17 Nov 2026, next-day move **-2.9%**.
* Next report modelled: **24 Feb 2027** (mean |move| 6.2%, 12-quarter average reaction; no options quote yet); chance of a move larger than 10%: 18%.

**12-month path risk:**

* 67% probability of touching $120 (42% for $100);
* median drawdown of 38%;
* 34% probability of at least one black-swan event.

Python and R engines agree to within 0.50% on every reported quantile.

These are research outputs describing a probability distribution under stated assumptions. They are **not investment advice**.

### Daily re-runs

| Valuation close | Price | 1-month median | 6-month median | 12-month median | 12-month P(up) | P(touch $120) | Next report modelled |
|---|---|---|---|---|---|---|---|
| 16 Nov 2026 | $156.14 | $158.4 | $174.2 | $192.4 | 64.2% | 51% | 17 Nov 2026 |
| 17 Nov 2026 | $155.46 | $157.7 | $173.7 | $191.4 | 64.1% | 51% | 17 Nov 2026 |
| 19 Nov 2026 | $145.98 | $149.4 | $164.3 | $180.9 | 64.9% | 57% | 24 Feb 2027 |
| 20 Nov 2026 | $125.53 | $126.6 | $136.7 | $149.2 | 60.6% | 87% | 24 Feb 2027 |
| 23 Nov 2026 | $165.05 | $164.2 | $175.9 | $192.4 | 58.7% | 57% | 24 Feb 2027 |
| 24 Nov 2026 | $155.38 | $154.9 | $165.2 | $181.0 | 58.7% | 62% | 24 Feb 2027 |
| 27 Nov 2026 | $150.49 | $151.1 | $162.2 | $178.1 | 60.0% | 64% | 24 Feb 2027 |
| 30 Nov 2026 | $152.55 | $153.7 | $165.8 | $182.4 | 60.8% | 61% | 24 Feb 2027 |
| 1 Dec 2026 | $156.67 | $158.3 | $171.6 | $189.0 | 61.6% | 56% | 24 Feb 2027 |
| 14 Dec 2026 | $123.62 | $125.8 | $136.8 | $150.3 | 62.8% | 88% | 24 Feb 2027 |
| 15 Dec 2026 | $119.22 | $121.4 | $131.8 | $144.6 | 62.7% | 100% | 24 Feb 2027 |
| 16 Dec 2026 | $123.28 | $125.7 | $136.7 | $150.2 | 63.2% | 89% | 24 Feb 2027 |
| 18 Dec 2026 | $141.22 | $144.0 | $157.2 | $173.1 | 63.5% | 65% | 24 Feb 2027 |
| 22 Dec 2026 | $134.93 | $137.8 | $150.2 | $165.2 | 63.6% | 72% | 24 Feb 2027 |
| 23 Dec 2026 | $140.81 | $143.9 | $157.2 | $172.9 | 63.9% | 65% | 24 Feb 2027 |
| 24 Dec 2026 | $141.83 | $145.1 | $158.7 | $174.9 | 64.3% | 63% | 24 Feb 2027 |
| 28 Dec 2026 | $141.85 | $145.3 | $159.1 | $175.5 | 64.7% | 62% | 24 Feb 2027 |
| 30 Dec 2026 | $136.67 | $140.1 | $153.5 | $169.2 | 64.9% | 67% | 24 Feb 2027 |
<!-- DAILY-HEADLINE:END -->

## How the model works

| Ingredient | What it does | Calibrated from |
|---|---|---|
| **Volatility:** GJR-GARCH(1,1), Student-t | Volatility clusters, and bad news raises it more than good news | 10 years of daily returns, earnings days removed |
| **Earnings jumps:** Student-t(4) | A fat-tailed jump on the day after each report | Options-implied move when quoted, else the 12-quarter average reaction |
| **Black swans:** 3 compound-Poisson processes | Systemic crash, geopolitical/supply shock, governance/regulatory shock, each with a decaying volatility after-shock | Documented priors, ablated in the report |
| **Drift:** Bayesian mixture | The 10-year return, shrunk towards a CAPM prior; uncertainty carried into every path | NVDA and SPY returns |
| **Parameter uncertainty** | Each path draws its own GARCH parameters | The MLE covariance matrix |

**Validation:**

* 96-origin walk-forward backtest (PIT, interval coverage, CRPS, Diebold-Mariano with HLN correction);
* an independent re-implementation in R;
* a cross-check against R's `fable` ARIMA/ETS models;
* unit tests;
* an independent model review.

The [research log](reports/RESEARCH_LOG.md) records every step, error and fix.

## Repository layout

| Path | What it contains |
|---|---|
| [`docs/`](docs/) | The website: `index.html` (the deck), `data.js`, the report, log and PDF, and screenshots |
| [`reports/`](reports/) | Research report and research log (Markdown sources and rendered HTML) |
| [`deliverables/`](deliverables/) | Single-file copies that open with a double-click: deck, report (HTML and PDF), log |
| [`python/`](python/) | Engine (`nvda_mc/`), forecast, backtest, earnings scenarios, daily driver, tests |
| [`R/`](R/) | Independent R engine (rugarch) and fable cross-check |
| [`config/model_config.json`](config/model_config.json) | Single source of truth for both engines (priors, horizon, seed, calendar) |
| [`outputs/`](outputs/) | Tables, figures, run logs, daily history and archived runs |
| `NVDA_analysis_report.Rmd`, `NVDIA_Project.R`, `*.docx` | The original 2025 study this work extends, kept unchanged |

## Reproduce

<details>
<summary>Install and run (Python 3.13, R 4.5)</summary>

```bash
python -m pip install -r requirements.txt
```

In R: `install.packages(c("rugarch","fable","fabletools","tsibble","feasts","jsonlite","dplyr","ggplot2"))`

Everything in one go (fetch the latest close, run tests, Python and R engines, backtest, scenarios, deck, reports, screenshots):

```bash
python python/daily_update.py
```

Or step by step:

```bash
python -m pytest python/tests -q
```

```bash
python python/run_forecast.py
```

```bash
python python/run_backtest.py
```

```bash
Rscript R/nvda_mc_engine.R
```

```bash
Rscript R/fable_crosscheck.R
```

```bash
python python/earnings_scenarios.py
```

```bash
python python/build_presentation_data.py
```

```bash
python python/build_standalone.py
```

```bash
python python/capture_screenshots.py
```

In VS Code: **Terminal → Run Task → "Run full pipeline"**.

Runtime on a 12-core laptop: Python forecast ≈ 2.5 min, backtest ≈ 1.7 min, R engine ≈ 1.5 min, fable ≈ 1 min. Results are reproducible from the fixed seed.

</details>

---

<sub>Research output describing a probability distribution under stated assumptions. It is not investment advice, and the author is not a licensed financial adviser. Market data comes from Yahoo Finance via `yfinance`.</sub>
