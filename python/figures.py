"""Publication figures for the NVDA Monte Carlo study."""
from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy import stats  # noqa: E402

from nvda_mc.data import OUT  # noqa: E402

FIG = OUT / "figures"
PAL = {"M0_legacy_GBM": "#9e9e9e", "M1_calibrated_GBM": "#4c72b0", "M2_merton": "#dd8452",
       "M3_regime_switch": "#55a868", "M4_flagship": "#c44e52"}
LBL = {"M0_legacy_GBM": "M0 Legacy GBM (2025 report)", "M1_calibrated_GBM": "M1 Calibrated GBM",
       "M2_merton": "M2 Merton jump-diffusion", "M3_regime_switch": "M3 Regime-switching + earnings",
       "M4_flagship": "M4 Flagship GARCH-t + jumps + black swans"}
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 10, "axes.titleweight": "bold"})


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


def fig_history(C):
    px = C["px"].loc["2019":]
    dd = px / px.cummax() - 1
    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax[0].plot(px.index, px.values, color="#333", lw=1)
    ax[0].set_yscale("log")
    ax[0].set_ylabel("Adj. close (USD, log)")
    ax[0].set_title("NVDA price history and drawdowns (2019 - 13 Nov 2026)")
    for d, txt in [("2020-03-16", "COVID crash"), ("2022-10-13", "2022 bear low"), ("2025-01-27", "DeepSeek shock"),
                   ("2025-04-04", "Tariff shock"), ("2026-11-12", "CEO resignation")]:
        d = pd.Timestamp(d)
        if d in px.index or True:
            y = px.asof(d)
            ax[0].annotate(txt, (d, y), xytext=(0, -28), textcoords="offset points", ha="center", fontsize=8,
                           arrowprops=dict(arrowstyle="-", color="#888"))
    ax[1].fill_between(dd.index, dd.values, 0, color="#c44e52", alpha=0.5)
    ax[1].set_ylabel("Drawdown")
    ax[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    _save(fig, "fig01_price_history.png")


def fig_diagnostics(C):
    r = C["r10"]
    gres = C["gres"]
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    (osm, osr), (sl, ic, _) = stats.probplot((r - r.mean()) / r.std(), dist="norm")
    ax[0].scatter(osm, osr, s=4, color="#4c72b0")
    ax[0].plot(osm, sl * osm + ic, color="k", lw=1)
    ax[0].set_title(f"Normal QQ, daily log returns\nkurtosis={stats.kurtosis(r):.1f}, skew={stats.skew(r):.2f}")
    cv = gres.conditional_volatility / 100 * np.sqrt(252)
    ax[1].plot(cv.index, cv.values, color="#c44e52", lw=0.8)
    ax[1].set_title("GJR-GARCH(1,1)-t conditional vol (ann.)")
    ax[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    std = gres.std_resid.dropna()
    nu = gres.params["nu"]
    (osm, osr), _ = stats.probplot(std / np.sqrt(nu / (nu - 2)), dist=stats.t, sparams=(nu,))
    ax[2].scatter(osm, osr, s=4, color="#55a868")
    lim = np.nanmax(np.abs(osm))
    ax[2].plot([-lim, lim], [-lim, lim], color="k", lw=1)
    ax[2].set_title(f"Std. residuals vs t({nu:.1f}) QQ")
    _save(fig, "fig02_return_diagnostics.png")


def fig_fan(C, cfg, results):
    s0 = C["s0"]
    cal = C["calendar"]
    d = np.exp(results["M4_flagship"]["daily"].astype(np.float64))
    qs = np.quantile(d, [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99], axis=0)
    hist = C["px"].loc["2026-03":]
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(hist.index, hist.values, color="#222", lw=1.2, label="History")
    x = cal
    ax.fill_between(x, qs[0], qs[6], color="#c44e52", alpha=0.10, label="1-99%")
    ax.fill_between(x, qs[1], qs[5], color="#c44e52", alpha=0.18, label="5-95%")
    ax.fill_between(x, qs[2], qs[4], color="#c44e52", alpha=0.30, label="25-75%")
    ax.plot(x, qs[3], color="#c44e52", lw=2, label="Median (flagship)")
    rng = np.random.default_rng(0)
    for i in rng.choice(d.shape[0], 25, replace=False):
        ax.plot(x, d[i], color="#555", lw=0.4, alpha=0.35)
    leg = np.exp(results["M0_legacy_GBM"]["daily"].astype(np.float64))
    ax.plot(x, np.median(leg, axis=0), color="#9e9e9e", ls="--", lw=1.4, label="Median (legacy GBM)")
    for dd in C["earnp"].report_steps:
        ax.axvline(x[int(dd) - 1], color="#4c72b0", ls=":", lw=0.9)
    ax.axhline(s0, color="k", lw=0.6, ls="--")
    ax.set_ylim(0, np.quantile(d[:, -1], 0.995) * 1.02)
    ax.set_title("NVDA 12-month Monte Carlo fan chart: flagship model (blue dotted = earnings dates)")
    ax.set_ylabel("USD")
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    _save(fig, "fig03_fan_chart.png")


def fig_terminal(C, results, day_idx=2, name="fig04_terminal_6m.png", label="6-month (18 May 2027)"):
    s0 = C["s0"]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    bins = np.logspace(np.log10(20), np.log10(900), 160)
    for k, res in results.items():
        x = res["cp"][:, day_idx]
        # density of LOG price, so areas are honest on the log-scaled axis
        h, e = np.histogram(np.log(x), bins=np.log(bins), density=True)
        c = np.exp(0.5 * (e[1:] + e[:-1]))
        ax.plot(c, h, color=PAL[k], lw=2.2 if k == "M4_flagship" else 1.3, label=f"{LBL[k]}  (median ${np.median(x):.0f})")
    ax.axvline(s0, color="k", ls="--", lw=0.8)
    ax.text(s0, ax.get_ylim()[1] * 0.95, f" S0=${s0:.2f}", fontsize=8)
    ax.set_xscale("log")
    ax.set_xlim(40, 700)
    ax.set_xticks([50, 75, 100, 150, 200, 300, 400, 600])
    ax.xaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("Simulated price (USD, log scale)")
    ax.set_ylabel("Density of log price")
    ax.set_title(f"Terminal price distributions, {label}: 1,000,000 paths per model")
    ax.legend(fontsize=8)
    _save(fig, name)


def fig_convergence(conv):
    c = pd.DataFrame(conv)
    fig, ax = plt.subplots(figsize=(8, 4))
    for col, colr in [("q05", "#4c72b0"), ("q50", "#c44e52"), ("q95", "#55a868"), ("mean", "#333")]:
        ax.plot(c["n"], c[col], marker="o", color=colr, label=col)
        ax.axhline(c[col].iloc[-1], color=colr, lw=0.5, ls=":")
    ax.set_xscale("log")
    ax.set_xlabel("Number of paths")
    ax.set_ylabel("6-month price estimate (USD)")
    ax.set_title("Monte Carlo convergence: flagship model")
    ax.legend()
    _save(fig, "fig05_convergence.png")


def fig_earnings(C):
    rc = C["reac"].dropna(subset=["surprise_pct"])
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    cols = np.where(rc["log_reaction"] > 0, "#55a868", "#c44e52")
    ax[0].bar(rc["report_date"], np.expm1(rc["log_reaction"]), width=40, color=cols)
    ax[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax[0].set_title("Next-day price reaction to each earnings report")
    e = C["earnp"]
    ax[1].scatter(rc["surprise_pct"], np.expm1(rc["log_reaction"]), color="#4c72b0", s=18)
    xx = np.linspace(rc["surprise_pct"].min(), rc["surprise_pct"].max(), 10)
    b0 = rc["log_reaction"].mean() - e.surprise_beta * rc["surprise_pct"].mean()
    ax[1].plot(xx, np.expm1(b0 + e.surprise_beta * xx), color="k")
    ax[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax[1].set_xlabel("EPS surprise (%)")
    ax[1].set_title(f"Surprise -> reaction: slope={e.surprise_beta * 100:.2f}pp per 1% surprise, R²={e.surprise_r2:.2f}, p={e.surprise_beta_p:.3f}")
    _save(fig, "fig06_earnings.png")


def fig_risk(C, results):
    f = results["M4_flagship"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].hist(f["mdd"], bins=120, color="#c44e52", alpha=0.8, density=True)
    ax[0].xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax[0].set_title(f"Max drawdown within 12 months (median {np.median(f['mdd']):.0%})")
    bins = np.logspace(np.log10(20), np.log10(900), 140)
    for mask, lab, col in [(f["events"] == 0, "No black-swan event", "#4c72b0"), (f["events"] > 0, ">=1 black-swan event", "#c44e52")]:
        ax[1].hist(f["cp"][mask, 3], bins=bins, density=True, histtype="step", lw=1.6, color=col,
                   label=f"{lab} ({mask.mean():.0%} of paths, median ${np.median(f['cp'][mask, 3]):.0f})")
    ax[1].set_xscale("log")
    ax[1].set_xticks([25, 50, 100, 200, 400, 800])
    ax[1].xaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("${x:,.0f}"))
    ax[1].xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax[1].set_title("12-month price conditional on black-swan occurrence")
    ax[1].legend(fontsize=8)
    _save(fig, "fig07_tail_risk.png")


def make_all(C, cfg, results, summ, conv, risk):
    fig_history(C)
    fig_diagnostics(C)
    fig_fan(C, cfg, results)
    fig_terminal(C, results, 2, "fig04_terminal_6m.png", "6-month (18 May 2027)")
    fig_terminal(C, results, 3, "fig04b_terminal_12m.png", "12-month (16 Nov 2027)")
    fig_convergence(conv)
    fig_earnings(C)
    fig_risk(C, results)
