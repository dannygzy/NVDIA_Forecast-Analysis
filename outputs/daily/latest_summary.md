## Headline (flagship model v3, 1,000,000 paths, 1 Dec 2026 close of $156.67)

Previous run: 30 Nov 2026 close of $152.55. Earlier runs are archived in `outputs/archive/` and listed in `outputs/daily/history.csv`.

| Horizon | Median | 90% interval | P(price above $156.67)* | Median in previous run |
|---|---|---|---|---|
| 1 month (31 Dec 2026) | $158 | $96 – $234 | 52% | $154 |
| 6 months (3 Jun 2027) | $172 | $62 – $352 | 58% | $166 |
| 12 months (2 Dec 2027) | $189 | $51 – $491 | 62% | $182 |

\*Conditional on the drift assumption (33% a year, posterior mean). See the drift-scenario table in the report for how much this matters.

**Earnings:**

* Latest realised earnings reaction: report of 17 Nov 2026, next-day move **-2.9%**.
* Next report modelled: **24 Feb 2027** (mean |move| 6.4%, 12-quarter average reaction; no options quote yet); chance of a move larger than 10%: 20%.

**12-month path risk:**

* 56% probability of touching $120 (39% for $100);
* median drawdown of 43%;
* 34% probability of at least one black-swan event.

Python and R engines agree to within 1.00% on every reported quantile.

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
