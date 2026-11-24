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

MAX_FALLBACK_GAP = 0.005  # quote and last intraday bar must agree to within 0.5%


def fill_blank_last_close(sym, ticker, h):
    """Yahoo sometimes publishes the latest daily row with open/high/volume but a blank close for
    hours after the session (seen 17 and 23 Nov 2026). Fill it from a second Yahoo source, the
    regular-market quote, but only when the quote is stamped at/after that session's 16:00 ET close
    and agrees with the last intraday bar. Otherwise leave it blank (it is dropped below)."""
    if not len(h) or pd.notna(h["Close"].iloc[-1]):
        return h
    day = h.index[-1]
    if day.date() == now_et.date() and not session_done:
        return h
    try:
        meta = ticker.get_history_metadata()
        px = float(meta["regularMarketPrice"])
        q_raw = meta["regularMarketTime"]  # epoch seconds, or already a tz-aware datetime
        q_time = pd.Timestamp(q_raw, unit="s", tz="UTC") if isinstance(q_raw, (int, float)) else pd.Timestamp(q_raw)
        q_time = (q_time.tz_localize("UTC") if q_time.tzinfo is None else q_time).tz_convert("America/New_York")
        bars = ticker.history(start=day.date(), end=day.date() + pd.Timedelta(days=1), interval="5m")
    except Exception as exc:  # network/schema problems: fall back to dropping the row
        print(f"{sym}: blank close on {day.date()}, fallback unavailable ({exc})")
        return h
    if q_time.date() != day.date() or q_time.hour < 16 or not len(bars):
        print(f"{sym}: blank close on {day.date()}, quote stamped {q_time}; not filled")
        return h
    bar_px = float(bars["Close"].dropna().iloc[-1])
    if abs(px / bar_px - 1) > MAX_FALLBACK_GAP:
        print(f"{sym}: blank close on {day.date()}, quote {px:.2f} vs last 5m bar {bar_px:.2f}; not filled")
        return h
    h = h.copy()
    h.loc[day, "Close"] = px
    for col, agg in [("Open", bars["Open"].dropna().iloc[0]), ("High", bars["High"].max()), ("Low", bars["Low"].min())]:
        if pd.isna(h.loc[day, col]):
            h.loc[day, col] = float(agg)
    h.loc[day, "High"] = max(h.loc[day, "High"], px)
    h.loc[day, "Low"] = min(h.loc[day, "Low"], px)
    print(f"{sym}: {day.date()} close FILLED from Yahoo regular-market quote {px:.2f} "
          f"(stamped {q_time:%Y-%m-%d %H:%M} ET; last 5m bar {bar_px:.2f})")
    return h


for sym, fn in [("NVDA", "nvda_daily_yf.csv"), ("SPY", "SPY_daily_yf.csv"), ("^VIX", "VIX_daily_yf.csv"), ("SMH", "SMH_daily_yf.csv")]:
    tk = yf.Ticker(sym)
    h = tk.history(start="2015-01-01", auto_adjust=True)
    if len(h) and h.index[-1].date() == now_et.date() and not session_done:
        h = h.iloc[:-1]
    h = fill_blank_last_close(sym, tk, h)
    # Any remaining row with blank prices is not a usable close.
    h = h.dropna(subset=["Close"])
    h.to_csv(DATA / fn)
    print(f"{sym}: {len(h)} rows, last {h.index[-1].date()}")

t = yf.Ticker("NVDA")
t.get_earnings_dates(limit=48).to_csv(DATA / "nvda_earnings_dates_yf.csv")
t.quarterly_income_stmt.to_csv(DATA / "nvda_quarterly_income_yf.csv")
print("earnings + financials saved")
