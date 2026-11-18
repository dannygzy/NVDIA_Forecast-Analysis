"""Refresh market data from Yahoo Finance (adjusted prices, earnings calendar, financials).

After fetching, update `valuation_date` (and, if needed, `report_dates`,
`next_report_implied_abs_move`, `nyse_holidays`) in config/model_config.json.
"""
from pathlib import Path

import yfinance as yf

DATA = Path(__file__).resolve().parents[1] / "data"
DATA.mkdir(exist_ok=True)

import pandas as pd

# Never store a partial session: during US trading hours Yahoo returns today's live price as the
# last "daily" row. Keep only completed sessions (close 16:00 ET; allow 30 min for the final print).
now_et = pd.Timestamp.now(tz="America/New_York")
session_done = now_et.hour * 60 + now_et.minute >= 16 * 60 + 30

for sym, fn in [("NVDA", "nvda_daily_yf.csv"), ("SPY", "SPY_daily_yf.csv"), ("^VIX", "VIX_daily_yf.csv"), ("SMH", "SMH_daily_yf.csv")]:
    h = yf.Ticker(sym).history(start="2015-01-01", auto_adjust=True)
    if len(h) and h.index[-1].date() == now_et.date() and not session_done:
        h = h.iloc[:-1]
    # Yahoo sometimes publishes a row with volume but blank prices shortly after the close
    # (seen for 17 Nov 2026); such a row is not a usable close.
    h = h.dropna(subset=["Close"])
    h.to_csv(DATA / fn)
    print(f"{sym}: {len(h)} rows, last {h.index[-1].date()}")

t = yf.Ticker("NVDA")
t.get_earnings_dates(limit=48).to_csv(DATA / "nvda_earnings_dates_yf.csv")
t.quarterly_income_stmt.to_csv(DATA / "nvda_quarterly_income_yf.csv")
print("earnings + financials saved")
