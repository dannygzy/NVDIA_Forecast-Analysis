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

## Run history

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
