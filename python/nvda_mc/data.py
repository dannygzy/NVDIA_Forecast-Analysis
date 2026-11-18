"""Data loading and trading-calendar utilities (shared by every model)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "outputs"


def load_config() -> dict:
    with open(ROOT / "config" / "model_config.json", encoding="utf-8") as f:
        return json.load(f)


def _read_yf(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    # yfinance writes tz-aware timestamps; keep the exchange-local calendar date.
    df["Date"] = pd.to_datetime(df["Date"], utc=True).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
    return df.set_index("Date").sort_index()


def load_prices(ticker: str = "nvda", upto: str | None = None) -> pd.Series:
    """Split/dividend-adjusted daily close."""
    name = {"nvda": "nvda_daily_yf.csv", "spy": "SPY_daily_yf.csv", "vix": "VIX_daily_yf.csv", "smh": "SMH_daily_yf.csv"}[ticker]
    s = _read_yf(DATA / name)["Close"].astype(float)
    s = s[~s.index.duplicated(keep="last")].dropna()   # blank-price rows are not closes
    if upto is not None:
        s = s.loc[: pd.Timestamp(upto)]
    return s


def load_earnings() -> pd.DataFrame:
    """Earnings report dates (all NVDA reports are after the US close)."""
    df = pd.read_csv(DATA / "nvda_earnings_dates_yf.csv")
    df["report_date"] = pd.to_datetime(df["Earnings Date"], utc=True).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
    df = df.rename(columns={"EPS Estimate": "eps_est", "Reported EPS": "eps_act", "Surprise(%)": "surprise_pct"})
    return df[["report_date", "eps_est", "eps_act", "surprise_pct"]].drop_duplicates("report_date").sort_values("report_date").reset_index(drop=True)


def earnings_reactions(prices: pd.Series, earnings: pd.DataFrame) -> pd.DataFrame:
    """Log return from the report-day close to the next trading day's close."""
    rows = []
    idx = prices.index
    for _, e in earnings.iterrows():
        d = e["report_date"]
        pos = idx.searchsorted(d)  # first trading day >= report date
        if pos >= len(idx) - 1 or idx[pos] != d:
            continue  # report not yet out, or date not a trading day in our sample
        r = float(np.log(prices.iloc[pos + 1] / prices.iloc[pos]))
        rows.append({"report_date": d, "reaction_date": idx[pos + 1], "log_reaction": r,
                     "surprise_pct": e["surprise_pct"], "eps_est": e["eps_est"], "eps_act": e["eps_act"]})
    return pd.DataFrame(rows)


def trading_days_after(start: str | pd.Timestamp, n: int, holidays: list[str]) -> pd.DatetimeIndex:
    """The n NYSE trading days strictly after `start` (weekends + listed holidays excluded)."""
    hol = pd.to_datetime(holidays)
    days = pd.bdate_range(pd.Timestamp(start) + pd.Timedelta(days=1), periods=int(n * 1.6) + 30)
    days = days[~days.isin(hol)]
    if len(days) < n:
        raise ValueError("Holiday list too short / horizon too long")
    return days[:n]


def report_day_indices(valuation_date: str, report_dates: list[str], calendar: pd.DatetimeIndex) -> list[int]:
    """1-based step index at which each after-close report's price reaction is realised."""
    out = []
    for d in pd.to_datetime(report_dates):
        if d < pd.Timestamp(valuation_date):
            continue
        pos = calendar.searchsorted(d)          # 0-based position of report day
        if pos < len(calendar) and calendar[pos] == d:
            out.append(pos + 2)                 # reaction lands next trading day; +1 for 1-based
        elif pos < len(calendar):
            out.append(pos + 1)
    return [i for i in out if i <= len(calendar)]


def upcoming_reports(valuation_date: str, report_dates: list[str], calendar: pd.DatetimeIndex) -> list[dict]:
    """Reports whose price reaction is still ahead of the valuation date, with the reaction step and date."""
    out = []
    for d in sorted(pd.to_datetime(report_dates)):
        steps = report_day_indices(valuation_date, [str(d.date())], calendar)
        if steps:
            out.append(dict(report_date=str(d.date()), reaction_date=str(calendar[steps[0] - 1].date()), step=steps[0]))
    return out
