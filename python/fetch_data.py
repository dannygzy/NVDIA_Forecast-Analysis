"""Refresh market data from Yahoo Finance (adjusted prices, earnings calendar, financials).

After fetching, update `valuation_date` (and, if needed, `report_dates`,
`next_report_implied_abs_move`, `nyse_holidays`) in config/model_config.json.
"""
from pathlib import Path

import yfinance as yf

DATA = Path(__file__).resolve().parents[1] / "data"
DATA.mkdir(exist_ok=True)

for sym, fn in [("NVDA", "nvda_daily_yf.csv"), ("SPY", "SPY_daily_yf.csv"), ("^VIX", "VIX_daily_yf.csv"), ("SMH", "SMH_daily_yf.csv")]:
    h = yf.Ticker(sym).history(start="2015-01-01", auto_adjust=True)
    h.to_csv(DATA / fn)
    print(f"{sym}: {len(h)} rows, last {h.index[-1].date()}")

t = yf.Ticker("NVDA")
t.get_earnings_dates(limit=48).to_csv(DATA / "nvda_earnings_dates_yf.csv")
t.quarterly_income_stmt.to_csv(DATA / "nvda_quarterly_income_yf.csv")
print("earnings + financials saved")
