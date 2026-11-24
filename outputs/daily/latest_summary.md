## Headline (flagship model v3, 1,000,000 paths, 23 Nov 2026 close of $165.05)

Previous run: 20 Nov 2026 close of $125.53. Earlier runs are archived in `outputs/archive/` and listed in `outputs/daily/history.csv`.

| Horizon | Median | 90% interval | P(price above $165.05)* | Median in previous run |
|---|---|---|---|---|
| 1 month (23 Dec 2026) | $164 | $88 – $269 | 49% | $127 |
| 6 months (26 May 2027) | $176 | $52 – $397 | 55% | $137 |
| 12 months (24 Nov 2027) | $192 | $43 – $548 | 59% | $149 |

\*Conditional on the drift assumption (33% a year, posterior mean). See the drift-scenario table in the report for how much this matters.

**Earnings:**

* Latest realised earnings reaction: report of 17 Nov 2026, next-day move **-2.9%**.
* Next report modelled: **24 Feb 2027** (mean |move| 6.6%, 12-quarter average reaction; no options quote yet); chance of a move larger than 10%: 21%.

**12-month path risk:**

* 57% probability of touching $120 (41% for $100);
* median drawdown of 47%;
* 34% probability of at least one black-swan event.

Python and R engines agree to within 0.73% on every reported quantile.

These are research outputs describing a probability distribution under stated assumptions. They are **not investment advice**.

## Run history

| Valuation close | Price | 1-month median | 6-month median | 12-month median | 12-month P(up) | P(touch $120) | Next report modelled |
|---|---|---|---|---|---|---|---|
| 16 Nov 2026 | $156.14 | $158.4 | $174.2 | $192.4 | 64.2% | 51% | 17 Nov 2026 |
| 17 Nov 2026 | $155.46 | $157.7 | $173.7 | $191.4 | 64.1% | 51% | 17 Nov 2026 |
| 19 Nov 2026 | $145.98 | $149.4 | $164.3 | $180.9 | 64.9% | 57% | 24 Feb 2027 |
| 20 Nov 2026 | $125.53 | $126.6 | $136.7 | $149.2 | 60.6% | 87% | 24 Feb 2027 |
| 23 Nov 2026 | $165.05 | $164.2 | $175.9 | $192.4 | 58.7% | 57% | 24 Feb 2027 |
