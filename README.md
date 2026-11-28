# NVIDIA (NVDA) Share-Price Forecasting: 1,000,000-Path Monte Carlo in Python & R

A research-grade stochastic forecast of NVDA, 12 months ahead, **re-run automatically every weekday on the latest US close** (`python/daily_update.py`, 07:30 Singapore time Mon–Fri, so Friday's close is picked up on Monday). Every previous run's tables, deck data and config are archived in `outputs/archive/<valuation date>/`, and the run history is in `outputs/daily/history.csv`.

* **Engines:** two independent implementations (Python and R), each simulating 1,000,000 paths.
* **Volatility:** GJR-GARCH-t for clustering and the leverage effect.
* **Events:** scheduled earnings jumps and three explicitly modelled black-swan processes.
* **Drift:** Bayesian, with posterior uncertainty carried into every path.
* **Validation:** a 96-origin walk-forward backtest, unit tests, and cross-checks against the R `fable` forecasting framework and an independent model review.

| Document | What it contains |
|---|---|
| [**docs/index.html**](docs/index.html) | **Interactive presentation**: 14 animated slides, fan chart, probability calculator, earnings-scenario slider (open locally, or via GitHub Pages) |
| [**reports/NVDA_MonteCarlo_Research_Report.md**](reports/NVDA_MonteCarlo_Research_Report.md) | The full research report: method, results, validation, conclusions |
| [**reports/RESEARCH_LOG.md**](reports/RESEARCH_LOG.md) | Chronological log of every step, trial, error and fix |
| `NVDA_analysis_report.Rmd`, `NVDIA_Project.R`, `*.docx` | The original 2025 study this work extends (kept unchanged) |

<!-- DAILY-HEADLINE:START -->
## Headline (flagship model v3, 1,000,000 paths, 24 Nov 2026 close of $155.38)

Previous run: 23 Nov 2026 close of $165.05. Earlier runs are archived in `outputs/archive/` and listed in `outputs/daily/history.csv`.

| Horizon | Median | 90% interval | P(price above $155.38)* | Median in previous run |
|---|---|---|---|---|
| 1 month (24 Dec 2026) | $155 | $84 – $251 | 50% | $164 |
| 6 months (27 May 2027) | $165 | $49 – $373 | 55% | $176 |
| 12 months (26 Nov 2027) | $181 | $41 – $511 | 59% | $192 |

\*Conditional on the drift assumption (33% a year, posterior mean). See the drift-scenario table in the report for how much this matters.

**Earnings:**

* Latest realised earnings reaction: report of 17 Nov 2026, next-day move **-2.9%**.
* Next report modelled: **24 Feb 2027** (mean |move| 6.6%, 12-quarter average reaction; no options quote yet); chance of a move larger than 10%: 21%.

**12-month path risk:**

* 62% probability of touching $120 (45% for $100);
* median drawdown of 47%;
* 34% probability of at least one black-swan event.

Python and R engines agree to within 1.27% on every reported quantile.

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
<!-- DAILY-HEADLINE:END -->

## Repository layout

```
config/model_config.json   single source of truth for both engines (priors, horizon, seed, calendar)
data/                      Yahoo Finance prices (NVDA, SPY, VIX, SMH), earnings calendar, financials
python/nvda_mc/            engine: data.py, calibrate.py, simulate.py
python/run_forecast.py     calibrate -> 5 models x 1M paths -> ablations -> tables -> figures
python/run_backtest.py     walk-forward out-of-sample scoring (PIT, coverage, CRPS, Diebold-Mariano)
python/tests/              unit tests (closed forms, mean preservation, seeding, calendar, CRPS)
R/nvda_mc_engine.R         independent R implementation (rugarch), 1M paths, Python-vs-R comparison
R/fable_crosscheck.R       fable ARIMA / ETS / RW-drift cross-check + walk-forward CRPS
outputs/figures/           all figures
outputs/python, outputs/r  all tables and run logs
.vscode/tasks.json         one-click tasks for VS Code (Terminal -> Run Task)
```

## Reproduce

```bash
python -m pip install -r requirements.txt
```

In R: `install.packages(c("rugarch","fable","fabletools","tsibble","feasts","jsonlite","dplyr","ggplot2"))`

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

Or all of the above in one go, after fetching the latest close (skips if there is no new session):

```bash
python python/daily_update.py
```

In VS Code: **Terminal → Run Task → "Run full pipeline"**.

**Publishing the presentation.** On GitHub, open **Settings → Pages**, set *Source* to "Deploy from a branch", pick `main` and `/docs`, and save. The deck will be served at `https://<your-username>.github.io/<repo-name>/`. Its "Research report / log / code" buttons link to `../`, so they work when the deck is opened from a local clone; on Pages, use the repository links instead. To refresh the data, run `python python/fetch_data.py`, then update `valuation_date` and the earnings fields in `config/model_config.json`.

Runtime on a 12-core laptop: Python forecast ≈ 2.5 min, backtest ≈ 1.7 min, R engine ≈ 1.5 min, fable ≈ 1 min. Results are bit-for-bit reproducible from the fixed seed.
