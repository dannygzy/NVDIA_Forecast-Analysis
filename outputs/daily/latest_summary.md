## Headline (flagship model v3, 1,000,000 paths, 17 Nov 2026 close of $155.46)

Previous run: 16 Nov 2026 close of $156.14. Earlier runs are archived in `outputs/archive/` and listed in `outputs/daily/history.csv`.

| Horizon | Median | 90% interval | P(price above $155.46)* | Median in previous run |
|---|---|---|---|---|
| 1 month (17 Dec 2026) | $158 | $109 – $217 | 53% | $158 |
| 6 months (20 May 2027) | $174 | $78 – $321 | 61% | $174 |
| 12 months (18 Nov 2027) | $191 | $62 – $458 | 64% | $192 |

\*Conditional on the drift assumption (33% a year, posterior mean). See the drift-scenario table in the report for how much this matters.

**Earnings:**

* Latest realised earnings reaction: report of 26 Aug 2026, next-day move **+8.7%**.
* Next report modelled: **17 Nov 2026** (mean |move| 8.5%, matched to the options-implied move); chance of a move larger than 10%: 31%.

**12-month path risk:**

* 51% probability of touching $120 (32% for $100);
* median drawdown of 39%;
* 34% probability of at least one black-swan event.

Python and R engines agree to within 0.55% on every reported quantile.

These are research outputs describing a probability distribution under stated assumptions. They are **not investment advice**.

## Run history

| Valuation close | Price | 1-month median | 6-month median | 12-month median | 12-month P(up) | P(touch $120) | Next report modelled |
|---|---|---|---|---|---|---|---|
| 16 Nov 2026 | $156.14 | $158.4 | $174.2 | $192.4 | 64.2% | 51% | 17 Nov 2026 |
| 17 Nov 2026 | $155.46 | $157.7 | $173.7 | $191.4 | 64.1% | 51% | 17 Nov 2026 |
