# NVIDIA (NVDA) Share-Price Forecasting: 1,000,000-Path Monte Carlo in Python & R

A research-grade stochastic forecast of NVDA, 12 months ahead. **Latest run: 16 November 2026 close of $156.14**, on the eve of the 17 Nov earnings report. The original 13 Nov run is archived in `outputs/archive/2026-11-13/`.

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

## Headline (flagship model v3, 1,000,000 paths, run on the 16 Nov 2026 close)

| Horizon | Median | 90% interval | P(price above $156.14)* |
|---|---|---|---|
| 1 month (16 Dec 2026) | $158 | $108 – $220 | 53% |
| 6 months (19 May 2027) | $174 | $77 – $324 | 61% |
| 12 months (17 Nov 2027) | $192 | $61 – $461 | 64% |

\*Conditional on the drift assumption (33% ± 12.4% a year). Under a pure CAPM drift, the 12-month P(up) is 52%; with no shrinkage of the 10-year history, 77%.

**17 Nov earnings (after the close):**

* Options price about a ±8.5% move, and the model is calibrated to match it.
* There is a 31% chance of a move larger than 10% either way.
* Depending on the reaction (−20% to +20%), the 6-month median ranges from $140 to $211.

**12-month path risk:**

* 51% probability of touching $120;
* median drawdown of 39%;
* 35% probability of a black-swan event (23% governance/regulatory, 15% systemic or geopolitical).

These are research outputs describing a probability distribution under stated assumptions. They are **not investment advice**.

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

In VS Code: **Terminal → Run Task → "Run full pipeline"**.

**Publishing the presentation.** On GitHub, open **Settings → Pages**, set *Source* to "Deploy from a branch", pick `main` and `/docs`, and save. The deck will be served at `https://<your-username>.github.io/<repo-name>/`. Its "Research report / log / code" buttons link to `../`, so they work when the deck is opened from a local clone; on Pages, use the repository links instead. To refresh the data, run `python python/fetch_data.py`, then update `valuation_date` and the earnings fields in `config/model_config.json`.

Runtime on a 12-core laptop: Python forecast ≈ 2.5 min, backtest ≈ 1.7 min, R engine ≈ 1.5 min, fable ≈ 1 min. Results are bit-for-bit reproducible from the fixed seed.
