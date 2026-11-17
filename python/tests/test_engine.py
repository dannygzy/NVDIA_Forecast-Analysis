"""Correctness tests for the Monte Carlo engine. Run:  python -m pytest python/tests -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nvda_mc import simulate as S  # noqa: E402
from nvda_mc import data as D  # noqa: E402
from nvda_mc import calibrate as calib  # noqa: E402
from run_backtest import crps_sample  # noqa: E402

N, H = 200_000, 126


def _terminal(model, n=N, h=H, s0=100.0, seed=1):
    return S.run(model, n, 50_000, h, [h], s0, seed)["cp"][:, 0]


def test_gbm_matches_closed_form():
    mu, sig, T = 0.15, 0.45, H / 252
    x = _terminal(S.GBM(mu, sig))
    # E[S_T] = S0 e^{mu T};  median = S0 e^{(mu - sig^2/2) T}
    se = x.std() / np.sqrt(len(x))
    assert abs(x.mean() - 100 * np.exp(mu * T)) < 4 * se
    assert abs(np.median(x) / (100 * np.exp((mu - 0.5 * sig ** 2) * T)) - 1) < 0.01


def test_merton_is_mean_preserving():
    mu = 0.10
    x = _terminal(S.Merton(mu, 0.35, 4.0, -0.03, 0.10))
    se = x.std() / np.sqrt(len(x))
    assert abs(x.mean() - 100 * np.exp(mu * H / 252)) < 4 * se


def test_earnings_jump_compensated():
    e = S.Earnings([5, 60], [0.08, 0.05], df=4)
    x = _terminal(S.GBM(0.0, 0.0001, earnings=e))
    se = x.std() / np.sqrt(len(x))
    assert abs(x.mean() - 100) < 4 * se


def test_flagship_mean_preserving_and_fat_tailed():
    g = dict(omega=2.9e-5, alpha=0.04, gamma=0.08, beta=0.886, nu=6.0, h0=0.0009)
    swans = {"a": {"lambda": 0.5, "log_mean": -0.3, "log_sd": 0.1, "vol_multiplier": 2.0, "vol_halflife_days": 20}}
    e = S.Earnings([3], [0.08])
    x = _terminal(S.FlagshipGARCHJump(g, 0.10, 0.0, e, swans))
    se = x.std() / np.sqrt(len(x))
    assert abs(x.mean() - 100 * np.exp(0.10 * H / 252)) < 5 * se
    lr = np.log(x)
    from scipy.stats import kurtosis
    assert kurtosis(lr) > 0.3  # fatter than Gaussian


def test_reproducible_seed():
    a = _terminal(S.GBM(0.1, 0.4), n=60_000, seed=9)
    b = _terminal(S.GBM(0.1, 0.4), n=60_000, seed=9)
    assert np.array_equal(a, b)


def test_chunking_invariance_of_distribution():
    """Chunked streams must reproduce the exact lognormal law.
    (v1 of this test compared ONE pair of seeds with a 2-sample KS and failed at p=0.0008;
    a 40-seed study showed uniform p-values -- a chance event, not a bug. We now test the
    *distribution of p-values* across seeds, which is the statistically correct check.)"""
    from scipy import stats
    mu, sig, T = 0.1, 0.4, H / 252
    ref = stats.lognorm(s=sig * np.sqrt(T), scale=100 * np.exp((mu - 0.5 * sig ** 2) * T))
    ps = [stats.kstest(S.run(S.GBM(mu, sig), 50_000, 5_000, H, [H], 100, s)["cp"][:, 0], ref.cdf).pvalue
          for s in range(10)]
    assert sum(p < 0.01 for p in ps) <= 2


def test_trading_calendar_and_report_steps():
    cfg = D.load_config()
    cal = D.trading_days_after("2026-11-13", 252, cfg["nyse_holidays"])
    assert cal[0] == pd.Timestamp("2026-11-16")
    assert pd.Timestamp("2026-11-26") not in cal  # Thanksgiving
    steps = D.report_day_indices("2026-11-13", ["2026-11-17"], cal)
    assert steps == [3]  # Mon16=1, Tue17=2 (report after close), Wed18=3 (reaction)


def test_crps_point_mass():
    assert abs(crps_sample(np.full(1000, 2.0), 2.0)) < 1e-12
    x = np.random.default_rng(0).standard_normal(200_000)
    # CRPS of N(0,1) at y=0 is (sqrt(2)-1)/sqrt(pi) ~= 0.2337
    assert abs(crps_sample(x, 0.0) - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 0.005


def test_black_swan_vol_multiplier_scales_volatility_not_variance():
    """Regression test for the v2 -> v3 fix found in the Fable review: a vol_multiplier of 2
    must double daily VOLATILITY (variance x4) during the after-shock."""
    h0 = 0.0004  # 2% daily vol, constant (no GARCH dynamics)
    g = dict(omega=h0, alpha=0.0, gamma=0.0, beta=0.0, nu=200.0, h0=h0)
    swans = {"x": {"lambda": 252 * 0.999, "log_mean": 0.0, "log_sd": 1e-9, "vol_multiplier": 2.0,
                   "vol_halflife_days": 1e9}}
    m = S.FlagshipGARCHJump(g, 0.0, 0.0, S.Earnings([], []), swans, compensate_swans=False)
    res = S.run(m, 50_000, 50_000, 3, [1, 3], 100.0, 5)
    day2_3 = np.log(res["cp"][:, 1] / res["cp"][:, 0])        # two days fully in the after-shock
    assert abs(day2_3.std() / (np.sqrt(2 * h0) * 2.0) - 1) < 0.02


def test_garch_parameter_draws_are_valid():
    point = np.array([2.9e-5, 0.04, 0.08, 0.886, 6.3])
    cov = np.diag([1e-11, 1e-4, 4e-4, 2e-4, 0.5])
    th = S.FlagshipGARCHJump._draw_params(point, cov, 20_000, np.random.default_rng(1))
    assert (th[:, 0] > 0).all() and (th[:, 4] > 3).all()
    assert (th[:, 1] + 0.5 * th[:, 2] + th[:, 3] < 0.995).all()
    assert abs(th[:, 3].mean() - 0.886) < 0.01


def test_implied_move_switches_off_after_its_report():
    """The options-implied move belongs to one report; once its reaction is in the price
    (valuation on/after the reaction day) the next report must use the historical scale."""
    cfg = D.load_config()
    cfg["earnings"].update(report_dates=["2026-11-17", "2027-02-24"], next_report_implied_abs_move=0.085,
                           implied_move_report_date="2026-11-17")
    reac = pd.DataFrame({"log_reaction": [0.03, -0.05, 0.08, -0.02], "surprise_pct": [5.0, 2.0, 8.0, 1.0]})
    for vd, nxt, used in [("2026-11-16", "2026-11-17", True), ("2026-11-17", "2026-11-17", True),
                          ("2026-11-18", "2027-02-24", False)]:
        cal = D.trading_days_after(vd, 252, cfg["nyse_holidays"])
        up = D.upcoming_reports(vd, cfg["earnings"]["report_dates"], cal)
        steps = D.report_day_indices(vd, cfg["earnings"]["report_dates"], cal)
        e = calib.fit_earnings(reac, cfg, 0.0009, steps, up)
        assert e.next_report_date == nxt and e.implied_used is used, (vd, e)
        assert e.next_reaction_date == str(cal[steps[0] - 1].date())
        if not used:
            assert abs(e.next_scale - e.hist_scale) < 1e-12
    assert D.upcoming_reports("2026-11-17", ["2026-11-17"], D.trading_days_after("2026-11-17", 10, []))[0]["step"] == 1
