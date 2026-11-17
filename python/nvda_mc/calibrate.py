"""Parameter estimation for every model in the study.

Design principles
-----------------
* Scheduled earnings jumps are modelled explicitly, so earnings-reaction days are
  neutralised before the GARCH fit (otherwise their variance would be counted twice).
* Drift is the weakest-identified parameter in finance (the standard error of a 10-year
  mean return at ~50% vol is ~15%/yr). We therefore shrink the historical mean towards a
  CAPM prior and carry the posterior uncertainty into the simulation.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field

import numpy as np
import pandas as pd
from arch import arch_model

TD = 252


@dataclass
class GarchParams:
    mu_daily: float      # in decimal log-return units
    omega: float         # decimal^2
    alpha: float
    gamma: float
    beta: float
    nu: float
    h0: float            # next-day conditional variance (decimal^2)
    loglik: float
    persistence: float
    long_run_vol_ann: float
    cov: list = None     # 5x5 covariance of (omega, alpha, gamma, beta, nu), decimal units


@dataclass
class DriftPosterior:
    sample_mean_ann: float
    sample_se_ann: float
    capm_prior_ann: float
    prior_sd_ann: float
    beta_vs_spy: float
    post_mean_ann: float          # mixture mean (Bayesian model average over prior SDs)
    post_sd_ann: float            # mixture sd
    components: list = field(default_factory=list)   # [(mean, sd, weight, prior_sd), ...]


@dataclass
class MertonParams:
    sigma_ann: float
    lam_ann: float
    jump_mean: float
    jump_sd: float
    n_jumps: int
    threshold_z: float


@dataclass
class RegimeParams:
    mu: list            # per-regime daily mean (decimal)
    sigma: list         # per-regime daily sd (decimal)
    P: list             # transition matrix P[i][j] = Pr(j | i)
    p_last: list        # filtered probability of each regime on valuation date
    expected_duration_days: list


@dataclass
class EarningsParams:
    next_scale: float           # t(4) scale for the upcoming report (== E|J| when df=4)
    hist_scale: float           # scale for later reports
    hist_mean_abs: float
    hist_mean: float
    n_hist: int
    surprise_beta: float        # OLS slope of reaction on EPS surprise %
    surprise_beta_p: float
    surprise_r2: float
    df: int
    report_steps: list = field(default_factory=list)
    next_report_date: str | None = None     # first report whose reaction is still in the future
    next_reaction_date: str | None = None
    implied_used: bool = True               # False -> next report uses the historical scale (no options quote for it)


def log_returns(prices: pd.Series) -> pd.Series:
    return np.log(prices).diff().dropna()


def window(r: pd.Series, years: float) -> pd.Series:
    start = r.index[-1] - pd.DateOffset(days=int(365.25 * years))
    return r.loc[r.index > start]


def neutralise_earnings(r: pd.Series, reaction_dates) -> pd.Series:
    """Replace earnings-reaction returns with the sample median (keeps the time index intact)."""
    r = r.copy()
    mask = r.index.isin(pd.DatetimeIndex(reaction_dates))
    r[mask] = r[~mask].median()
    return r


def fit_gjr_garch_t(r: pd.Series, return_res: bool = False):
    am = arch_model(100 * r, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t", rescale=False)
    res = am.fit(disp="off", options={"maxiter": 2000})
    gp = _garch_params(res)
    return (gp, res) if return_res else gp


def _garch_params(res) -> GarchParams:
    p = res.params
    h0 = float(res.forecast(horizon=1, reindex=False).variance.values[-1, 0]) / 1e4
    omega, alpha, gamma, beta = p["omega"] / 1e4, p["alpha[1]"], p["gamma[1]"], p["beta[1]"]
    pers = alpha + 0.5 * gamma + beta
    lr = omega / (1 - pers) if pers < 1 else np.nan
    names = ["omega", "alpha[1]", "gamma[1]", "beta[1]", "nu"]
    C = res.param_cov.loc[names, names].values.copy()
    sc = np.array([1e-4, 1, 1, 1, 1])        # omega was estimated in percent^2 units
    C = C * np.outer(sc, sc)
    return GarchParams(mu_daily=p["mu"] / 100, omega=omega, alpha=alpha, gamma=gamma, beta=beta, nu=p["nu"],
                       h0=h0, loglik=float(res.loglikelihood), persistence=pers,
                       long_run_vol_ann=float(np.sqrt(lr * TD)) if lr == lr else np.nan, cov=C.tolist())


def capm_beta(r_stock: pd.Series, r_mkt: pd.Series, years: float = 3) -> float:
    df = pd.concat([window(r_stock, years), r_mkt], axis=1, join="inner").dropna()
    df.columns = ["s", "m"]
    # weekly returns reduce asynchronous-trading noise
    w = df.resample("W-FRI").sum()
    return float(np.cov(w["s"], w["m"])[0, 1] / np.var(w["m"], ddof=1))


def drift_posterior(r: pd.Series, beta: float, cfg: dict) -> DriftPosterior:
    """Normal-normal shrinkage of the historical mean towards CAPM.

    `drift_prior_sd` may be a list: we then average the posteriors over the prior SDs with
    `drift_prior_weights` (a discrete hyper-prior -> Bayesian model average). This is how we
    handle the fact that the walk-forward test could not distinguish SD=0.10 from SD=0.20.
    """
    rw = window(r, cfg["drift_history_years"])
    yrs = len(rw) / TD
    sig_ann = rw.std() * np.sqrt(TD)
    # arithmetic expected annual return implied by log-return mean
    m = rw.mean() * TD + 0.5 * sig_ann ** 2
    se = sig_ann / np.sqrt(yrs)
    prior = cfg["risk_free_rate"] + beta * cfg["equity_risk_premium"]
    psds = cfg["drift_prior_sd"]
    psds = psds if isinstance(psds, list) else [psds]
    wts = cfg.get("drift_prior_weights", [1 / len(psds)] * len(psds)) if len(psds) > 1 else [1.0]
    comps = []
    for psd, w in zip(psds, wts):
        w_d, w_p = 1 / se ** 2, 1 / psd ** 2
        comps.append((float((w_d * m + w_p * prior) / (w_d + w_p)), float(np.sqrt(1 / (w_d + w_p))), float(w), float(psd)))
    mix_m = sum(c[0] * c[2] for c in comps)
    mix_v = sum(c[2] * (c[1] ** 2 + c[0] ** 2) for c in comps) - mix_m ** 2
    return DriftPosterior(float(m), float(se), float(prior), float(psds[0]) if len(psds) == 1 else float("nan"),
                          float(beta), float(mix_m), float(np.sqrt(mix_v)), comps)


def fit_merton(r: pd.Series, z_thr: float = 4.0) -> MertonParams:
    """Threshold jump detection on returns standardised by a robust (MAD) 63-day local vol."""
    med = r.rolling(63, min_periods=30).median()
    mad = (r - med).abs().rolling(63, min_periods=30).median() * 1.4826
    z = ((r - med) / mad.shift(1)).dropna()
    jumps = r.loc[z.index][z.abs() > z_thr]
    diff = r.loc[z.index][z.abs() <= z_thr]
    yrs = len(z) / TD
    return MertonParams(sigma_ann=float(diff.std() * np.sqrt(TD)), lam_ann=float(len(jumps) / yrs),
                        jump_mean=float(jumps.mean()) if len(jumps) else 0.0,
                        jump_sd=float(jumps.std()) if len(jumps) > 1 else 0.0,
                        n_jumps=int(len(jumps)), threshold_z=z_thr)


def fit_regimes(r: pd.Series) -> RegimeParams:
    import statsmodels.api as sm
    # NB: pass a plain-indexed Series -- with an ndarray statsmodels returns unnamed params
    y = pd.Series(100 * r.values, name="r")
    mod = sm.tsa.MarkovRegression(y, k_regimes=2, trend="c", switching_variance=True)
    res = mod.fit(disp=False, search_reps=20)
    k = 2
    par = pd.Series(np.asarray(res.params), index=mod.param_names)
    mus = [par[f"const[{i}]"] / 100 for i in range(k)]
    sig = [np.sqrt(par[f"sigma2[{i}]"]) / 100 for i in range(k)]
    P = np.asarray(res.regime_transition)[:, :, 0].T  # statsmodels stores P[to, from]
    filt = np.asarray(res.filtered_marginal_probabilities)[-1]
    order = np.argsort(sig)  # regime 0 = calm, 1 = stress
    P = P[np.ix_(order, order)]
    return RegimeParams(mu=[float(mus[i]) for i in order], sigma=[float(sig[i]) for i in order],
                        P=P.tolist(), p_last=[float(filt[i]) for i in order],
                        expected_duration_days=[float(1 / (1 - P[i, i])) for i in range(k)])


def fit_earnings(reactions: pd.DataFrame, cfg: dict, h_day: float, report_steps: list,
                 upcoming: list | None = None) -> EarningsParams:
    ec = cfg["earnings"]
    recent = reactions.tail(12)
    mean_abs = float(recent["log_reaction"].abs().mean())
    # The options-implied move belongs to one specific report (`implied_move_report_date`). Once that
    # report's reaction is in the price, the next report has no quote and uses the historical scale.
    nxt = upcoming[0] if upcoming else None
    imp_for = ec.get("implied_move_report_date")
    implied_used = bool(nxt) and ec.get("next_report_implied_abs_move") is not None and         (imp_for is None or imp_for == nxt["report_date"])
    # A straddle-implied move includes one ordinary day of diffusion; strip it out.
    implied = ec["next_report_implied_abs_move"]
    df = ec["jump_t_df"]
    # v3: solve numerically for the jump scale s such that the reaction-day move
    # E| clip(s*t(df)) + sqrt(h_day)*Z | equals the options-implied absolute move.
    # (v2 used sqrt(implied^2 - h_day), which mixes E|X|^2 with a variance.)
    from scipy.optimize import brentq
    rng = np.random.default_rng(11)
    T, Z = rng.standard_t(df, 2_000_000), rng.standard_normal(2_000_000)
    # E|X| for scaled t(df): s * 2*sqrt(df)*G((df+1)/2) / ((df-1)*sqrt(pi)*G(df/2))
    from scipy.special import gamma as G
    k = 2 * np.sqrt(df) * G((df + 1) / 2) / ((df - 1) * np.sqrt(np.pi) * G(df / 2))
    if implied_used:
        s_next = brentq(lambda s_: np.mean(np.abs(np.clip(s_ * T, -0.45, 0.45) + np.sqrt(h_day) * Z)) - implied, 1e-4, 0.5)
    else:
        s_next = mean_abs / k
    # surprise -> reaction regression (the hypothesis of the 2025 report)
    d = reactions.dropna(subset=["surprise_pct"])
    import statsmodels.api as sm
    ols = sm.OLS(d["log_reaction"], sm.add_constant(d["surprise_pct"])).fit()
    return EarningsParams(next_scale=float(s_next), hist_scale=mean_abs / k, hist_mean_abs=mean_abs,
                          hist_mean=float(recent["log_reaction"].mean()), n_hist=int(len(recent)),
                          surprise_beta=float(ols.params["surprise_pct"]), surprise_beta_p=float(ols.pvalues["surprise_pct"]),
                          surprise_r2=float(ols.rsquared), df=df, report_steps=list(report_steps),
                          next_report_date=nxt["report_date"] if nxt else None,
                          next_reaction_date=nxt["reaction_date"] if nxt else None, implied_used=implied_used)


def to_dict(obj) -> dict:
    return asdict(obj)
