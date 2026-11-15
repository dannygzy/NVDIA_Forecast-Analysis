"""Walk-forward (rolling-origin) out-of-sample evaluation of the forecast distributions.

At every origin we re-estimate every parameter using ONLY data available on that date,
simulate, and score the realised price 21 and 126 trading days later.
Known look-ahead: future earnings *dates* are taken from the actual calendar (NVIDIA
pre-announces them, so this is close to what a forecaster would have known).
The elevated post-resignation governance hazard is NOT used historically -- only the
baseline black-swan rates are.

Scores
  PIT       : F_hat(y). Uniform(0,1) if the forecast is calibrated.
  coverage  : share of outcomes inside the 50% / 90% central intervals.
  CRPS      : continuous ranked probability score on log price (lower = better).
  DM test   : Diebold-Mariano test on CRPS differences with Newey-West HAC errors
              (overlapping 126-day windows => serially correlated losses).
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nvda_mc import calibrate as cal  # noqa: E402
from nvda_mc import data as D  # noqa: E402
from nvda_mc import simulate as S  # noqa: E402

OUT = D.OUT / "python"
FIG = D.OUT / "figures"


def crps_sample(x, y):
    """CRPS of an ensemble x (1-D) at observation y. O(n log n) via sorted-sample identity."""
    x = np.sort(x)
    n = len(x)
    t1 = np.mean(np.abs(x - y))
    i = np.arange(1, n + 1)
    t2 = np.sum((2 * i - n - 1) * x) / (n * n)
    return t1 - t2


def block_bootstrap_ci(x, block, reps=4000, seed=0, alpha=0.10):
    """Moving-block bootstrap CI for the mean of a serially dependent series (e.g. coverage hits)."""
    x = np.asarray(x, dtype=float)
    T = len(x)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(T / block))
    starts = rng.integers(0, T - block + 1, size=(reps, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(reps, -1)[:, :T]
    m = x[idx].mean(axis=1)
    return float(np.quantile(m, alpha / 2)), float(np.quantile(m, 1 - alpha / 2))


def dm_test_hln(d, h, lags):
    """Diebold-Mariano with Newey-West variance, plus the Harvey-Leybourne-Newbold (1997)
    small-sample correction (statistic scaled, compared with t(T-1)). h = forecast horizon
    in units of the origin spacing (126d / 21d = 6)."""
    stat, p = dm_test(d, lags)
    T = len(d)
    k = np.sqrt((T + 1 - 2 * h + h * (h - 1) / T) / T)
    s_hln = stat * k
    return stat, p, float(s_hln), float(2 * (1 - stats.t.cdf(abs(s_hln), df=T - 1)))


def dm_test(d, lags):
    """Diebold-Mariano on loss differential d with Newey-West variance."""
    d = np.asarray(d)
    T = len(d)
    m = d.mean()
    u = d - m
    v = np.sum(u * u) / T
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        v += 2 * w * np.sum(u[L:] * u[:-L]) / T
    stat = m / np.sqrt(v / T)
    return float(stat), float(2 * (1 - stats.norm.cdf(abs(stat))))


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--prior-sd", type=float, default=None, help="override drift_prior_sd (sensitivity runs)")
    ap.add_argument("--tag", default="", help="suffix for output files")
    args = ap.parse_args()
    cfg = D.load_config()
    if args.prior_sd is not None:
        cfg["drift_prior_sd"] = args.prior_sd
    TAG = args.tag
    bt = cfg["backtest"]
    H = bt["horizon_days"]
    npaths = bt["paths_per_origin"]
    px_all = D.load_prices("nvda", cfg["valuation_date"])
    spy_all = D.load_prices("spy", cfg["valuation_date"])
    earn = D.load_earnings()
    reac_all = D.earnings_reactions(px_all, earn)
    idx = px_all.index
    start = idx.searchsorted(pd.Timestamp(bt["start"]))
    origins = list(range(start, len(idx) - H, bt["step_days"]))
    swans = json.loads(json.dumps(cfg["black_swans"]))
    swans["governance_regulatory"]["lambda_first_90d"] = swans["governance_regulatory"]["lambda_after"]
    lg = cfg["legacy_gbm"]
    rows = []
    t0 = time.time()
    origins = [o for o in origins if o >= bt["min_train_days"]]
    for oi, o in enumerate(origins):
        od = idx[o]
        px = px_all.iloc[: o + 1]
        r = cal.log_returns(px)
        r10 = cal.window(r, cfg["drift_history_years"])
        reac = reac_all[reac_all["reaction_date"] <= od]
        r_ne = cal.neutralise_earnings(r10, reac["reaction_date"])
        try:
            g = cal.fit_gjr_garch_t(r_ne)
        except Exception as ex:  # pragma: no cover
            print("GARCH fail", od, ex)
            continue
        beta = cal.capm_beta(r, cal.log_returns(spy_all.loc[:od]))
        dr = cal.drift_posterior(r, beta, cfg)
        sig1y = float(cal.window(r, 1).std() * np.sqrt(252))
        fut = idx[o + 1: o + 1 + H]
        steps = []
        for d in earn["report_date"]:
            p = fut.searchsorted(d)
            if d > od and p < len(fut) - 1 and fut[p] == d:
                steps.append(p + 2)
        mean_abs = float(reac["log_reaction"].tail(12).abs().mean()) if len(reac) >= 4 else 0.06
        e = S.Earnings(steps, [mean_abs] * len(steps), df=4)  # t(4): scale == E|J|
        models = {
            "M0_legacy_GBM": S.GBM(lg["mu"], lg["sigma"]),
            "M1_calibrated_GBM": S.GBM(dr.post_mean_ann, sig1y),
            "M4_flagship": S.FlagshipGARCHJump(asdict(g), dr.post_mean_ann, dr.post_sd_ann, e, swans, mu_components=dr.components),
        }
        s0 = float(px.iloc[-1])
        y21 = float(np.log(px_all.iloc[o + 21]))
        y126 = float(np.log(px_all.iloc[o + H]))
        for k, (name, m) in enumerate(models.items()):
            # v3: common random numbers -- the same seed for every model at an origin,
            # which sharpens the paired Diebold-Mariano comparison
            res = S.run(m, npaths, npaths, H, [21, H], s0, cfg["seed"] + 7 * oi)
            for h, col, y in [(21, 0, y21), (H, 1, y126)]:
                x = np.log(res["cp"][:, col])
                q = np.quantile(x, [0.05, 0.25, 0.75, 0.95])
                rows.append(dict(origin=od, model=name, h=h, y=y, pit=float((x < y).mean()),
                                 in50=bool(q[1] <= y <= q[2]), in90=bool(q[0] <= y <= q[3]),
                                 crps=crps_sample(x, y), width90=float(np.exp(q[3]) - np.exp(q[0])) / s0,
                                 med_err=float(np.median(x) - y)))
        if oi % 10 == 0:
            print(f"origin {oi + 1}/{len(origins)} {od.date()}  elapsed {time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"backtest_scores{TAG}.csv", index=False)

    summ = []
    for (m, h), g in df.groupby(["model", "h"]):
        ks = stats.kstest(g["pit"], "uniform")
        blk = 6 if h == H else 2
        lo90, hi90 = block_bootstrap_ci(g["in90"].values, blk)
        summ.append(dict(model=m, h=h, n=len(g), cov50=g["in50"].mean(), cov90=g["in90"].mean(),
                         cov90_ci90_lo=lo90, cov90_ci90_hi=hi90,
                         miss_below_q05=float((g["pit"] < 0.05).mean()), miss_above_q95=float((g["pit"] > 0.95).mean()),
                         crps=g["crps"].mean(), mean_pit=g["pit"].mean(), ks_p_naive=ks.pvalue,
                         rel_width90=g["width90"].mean(), median_bias_log=g["med_err"].mean()))
    summ = pd.DataFrame(summ)
    dm = []
    for h, hs, lags in [(21, 1, 1), (H, H // bt["step_days"], H // bt["step_days"])]:
        g = df[df.h == h].pivot(index="origin", columns="model", values="crps")
        for a, b in [("M4_flagship", "M0_legacy_GBM"), ("M4_flagship", "M1_calibrated_GBM"), ("M1_calibrated_GBM", "M0_legacy_GBM")]:
            st, p, st_h, p_h = dm_test_hln((g[a] - g[b]).values, hs, lags)
            dm.append(dict(h=h, comparison=f"{a} vs {b}", mean_crps_diff=float((g[a] - g[b]).mean()),
                           dm_stat=st, p_value_normal=p, hln_stat=st_h, p_value_hln=p_h))
    dm = pd.DataFrame(dm)
    summ.to_csv(OUT / f"backtest_summary{TAG}.csv", index=False)
    dm.to_csv(OUT / f"backtest_dm_tests{TAG}.csv", index=False)
    print(summ.to_string())
    print(dm.to_string())

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 3, figsize=(13, 6.5), sharey="row")
    for j, m in enumerate(["M0_legacy_GBM", "M1_calibrated_GBM", "M4_flagship"]):
        for i, h in enumerate([21, H]):
            g = df[(df.model == m) & (df.h == h)]
            ax[i, j].hist(g["pit"], bins=10, range=(0, 1), color="#4c72b0", edgecolor="white")
            ax[i, j].axhline(len(g) / 10, color="k", ls="--", lw=0.8)
            s = summ[(summ.model == m) & (summ.h == h)].iloc[0]
            ax[i, j].set_title(f"{m}, h={h}d\n90% cov={s.cov90:.0%}  CRPS={s.crps:.4f}", fontsize=9)
    fig.suptitle("Walk-forward PIT histograms (flat = well calibrated)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / f"fig08_backtest_pit{TAG}.png", dpi=130)
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
