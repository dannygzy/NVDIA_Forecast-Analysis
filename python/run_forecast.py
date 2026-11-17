"""NVDA 1,000,000-path Monte Carlo forecast -- calibration, simulation, figures, tables.

Run from the project root:   python python/run_forecast.py   [--paths 1000000]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nvda_mc import calibrate as cal  # noqa: E402
from nvda_mc import data as D  # noqa: E402
from nvda_mc import simulate as S  # noqa: E402

OUT = D.OUT / "python"
FIG = D.OUT / "figures"
OUT.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def calibrate_all(cfg):
    px = D.load_prices("nvda", cfg["valuation_date"])
    spy = D.load_prices("spy", cfg["valuation_date"])
    s0 = float(px.iloc[-1])
    r = cal.log_returns(px)
    earn = D.load_earnings()
    reac = D.earnings_reactions(px, earn)
    r10 = cal.window(r, cfg["drift_history_years"])
    r_ne = cal.neutralise_earnings(r10, reac["reaction_date"])
    garch, gres = cal.fit_gjr_garch_t(r_ne, return_res=True)
    beta = cal.capm_beta(r, cal.log_returns(spy))
    drift = cal.drift_posterior(r, beta, cfg)
    merton = cal.fit_merton(r10)
    regimes = cal.fit_regimes(r_ne)
    calday = D.trading_days_after(cfg["valuation_date"], cfg["horizon_days"], cfg["nyse_holidays"])
    steps = D.report_day_indices(cfg["valuation_date"], cfg["earnings"]["report_dates"], calday)
    upcoming = D.upcoming_reports(cfg["valuation_date"], cfg["earnings"]["report_dates"], calday)
    earnp = cal.fit_earnings(reac, cfg, garch.h0, steps, upcoming)
    return dict(px=px, s0=s0, r=r, r10=r10, r_ne=r_ne, reac=reac, garch=garch, gres=gres, drift=drift,
                merton=merton, regimes=regimes, earnp=earnp, calendar=calday)


def build_models(C, cfg):
    e = C["earnp"]
    scales = [e.next_scale] + [e.hist_scale] * (len(e.report_steps) - 1)
    earn = S.Earnings(e.report_steps, scales, df=e.df)
    mu, mu_sd = C["drift"].post_mean_ann, C["drift"].post_sd_ann
    sig1y = float(cal.window(C["r"], 1).std() * np.sqrt(252))
    g = asdict(C["garch"])
    lg = cfg["legacy_gbm"]
    m = C["merton"]
    rg = C["regimes"]
    return {
        "M0_legacy_GBM": S.GBM(lg["mu"], lg["sigma"], label="M0 Legacy GBM (mu=40%, sigma=60%)"),
        "M1_calibrated_GBM": S.GBM(mu, sig1y, label="M1 Calibrated GBM"),
        "M2_merton": S.Merton(mu, m.sigma_ann, m.lam_ann, m.jump_mean, m.jump_sd),
        "M3_regime_switch": S.RegimeSwitching(mu, rg.sigma, rg.P, rg.p_last, earnings=earn),
        "M4_flagship": S.FlagshipGARCHJump(g, mu, mu_sd, earn, cfg["black_swans"], mu_components=C["drift"].components),
    }, earn, sig1y


def ablations(C, cfg, earn):
    g = asdict(C["garch"])
    mu, mu_sd = C["drift"].post_mean_ann, C["drift"].post_sd_ann
    mc = C["drift"].components
    sw = cfg["black_swans"]
    sw2 = json.loads(json.dumps(sw))
    sw2["governance_regulatory"]["lambda_first_90d"] *= 2
    sw2["governance_regulatory"]["lambda_after"] *= 2
    no_earn = S.Earnings([], [])
    out = {
        "A1_no_black_swans": S.FlagshipGARCHJump(g, mu, mu_sd, earn, sw, use_swans=False, mu_components=mc),
        "A2_no_drift_uncertainty": S.FlagshipGARCHJump(g, mu, 0.0, earn, sw),
        "A3_uncompensated_swans": S.FlagshipGARCHJump(g, mu, mu_sd, earn, sw, compensate_swans=False, mu_components=mc),
        "A4_governance_hazard_x2": S.FlagshipGARCHJump(g, mu, mu_sd, earn, sw2, mu_components=mc),
        "A5_no_earnings_jumps": S.FlagshipGARCHJump(g, mu, mu_sd, no_earn, sw, mu_components=mc),
    }
    for psd in (0.10, 0.20):
        c = [x for x in mc if abs(x[3] - psd) < 1e-9]
        if c:
            out[f"A7_prior_sd_{psd:.2f}_only"] = S.FlagshipGARCHJump(g, c[0][0], c[0][1], earn, sw)
    out["A8_no_garch_param_uncertainty"] = S.FlagshipGARCHJump(g, mu, mu_sd, earn, sw, mu_components=mc,
                                                               param_uncertainty=False)
    # Drift scenarios (fixed drift, everything else = flagship). The drift is the dominant
    # driver of the centre of the distribution, so the report leads with this table.
    dr = C["drift"]
    for name, d in [("00pct_zero", 0.0), ("capm_prior", dr.capm_prior_ann), ("30pct", 0.30),
                    ("sample_mean_no_shrink", dr.sample_mean_ann)]:
        out[f"A6_drift_{name}"] = S.FlagshipGARCHJump(g, d, 0.0, earn, sw)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=None)
    ap.add_argument("--ablation-paths", type=int, default=250_000)
    ap.add_argument("--no-figures", action="store_true")
    args = ap.parse_args()
    cfg = D.load_config()
    N = args.paths or cfg["n_paths"]
    H, CP, chunk, seed = cfg["horizon_days"], cfg["checkpoints_days"], cfg["chunk_size"], cfg["seed"]

    log("Calibrating ...")
    C = calibrate_all(cfg)
    s0 = C["s0"]
    models, earn, sig1y = build_models(C, cfg)
    calib = dict(valuation_date=cfg["valuation_date"], s0=s0, n_obs_10y=len(C["r10"]), realised_vol_1y=sig1y,
                 garch=asdict(C["garch"]), drift=asdict(C["drift"]), merton=asdict(C["merton"]),
                 regimes=asdict(C["regimes"]), earnings=asdict(C["earnp"]),
                 earnings_compensators={str(k): v for k, v in earn.comp.items()},
                 calendar_end=str(C["calendar"][-1].date()),
                 checkpoint_dates={str(d): str(C["calendar"][d - 1].date()) for d in CP})
    with open(OUT / "calibration.json", "w") as f:
        json.dump(calib, f, indent=2, default=float)
    C["reac"].to_csv(OUT / "earnings_reactions.csv", index=False)
    log(f"S0={s0:.2f}  GARCH h0 vol(ann)={np.sqrt(C['garch'].h0 * 252):.3f}  persistence={C['garch'].persistence:.4f}  nu={C['garch'].nu:.2f}")
    log(f"Drift: sample={C['drift'].sample_mean_ann:.3f}+/-{C['drift'].sample_se_ann:.3f}  CAPM prior={C['drift'].capm_prior_ann:.3f}  posterior={C['drift'].post_mean_ann:.3f}+/-{C['drift'].post_sd_ann:.3f}")
    log(f"Earnings steps={C['earnp'].report_steps}  next report={C['earnp'].next_report_date} (implied used: {C['earnp'].implied_used})  "
        f"next scale={C['earnp'].next_scale:.4f} hist scale={C['earnp'].hist_scale:.4f}")

    rows, results = [], {}
    for i, (key, m) in enumerate(models.items()):
        t0 = time.time()
        keep = 100_000 if key in ("M4_flagship", "M0_legacy_GBM") else 0
        res = S.run(m, N, chunk, H, CP, s0, seed + 1000 * i, keep_daily=keep)
        results[key] = res
        rows += S.summarise(res, s0, CP, key)
        log(f"{key}: {N:,} paths x {H} days in {time.time() - t0:.1f}s  median@126={np.median(res['cp'][:, 2]):.2f}")
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT / "summary_by_model.csv", index=False)

    # path-dependent risk for flagship
    f = results["M4_flagship"]
    risk = dict(
        p_touch_below_120=float((f["min"] < 120).mean()), p_touch_below_100=float((f["min"] < 100).mean()),
        p_touch_below_80=float((f["min"] < 80).mean()),
        mdd_median=float(np.median(f["mdd"])), mdd_q95=float(np.quantile(f["mdd"], 0.95)),
        p_mdd_gt_50=float((f["mdd"] > 0.5).mean()),
        p_any_black_swan=float((f["events"] > 0).mean()),
        **{f"p_any_{k}": float((f["events_k"][i] > 0).mean()) for i, k in enumerate(f["swan_keys"])},
        p_any_systemic_or_geopolitical=float(((f["events_k"][0] + f["events_k"][1]) > 0).mean()),
        drawdown_definition="max peak-to-trough decline along each simulated path, peaks measured from S0 onward "
                            "(not from the $239 all-time high)",
        median_252_given_swan=float(np.median(f["cp"][f["events"] > 0, 3])) if (f["events"] > 0).any() else None,
        median_252_no_swan=float(np.median(f["cp"][f["events"] == 0, 3])),
        p_recover_ath_252=float((f["cp"][:, 3] > float(C["px"].max())).mean()),
        all_time_high=float(C["px"].max()),
    )
    d = f["daily"]
    # move on the first earnings-reaction day (step k is column k-1; a step-1 reaction starts from S0)
    k = int(C["earnp"].report_steps[0])
    jump = d[:, k - 1] - (d[:, k - 2] if k >= 2 else np.log(s0))
    risk["earnings_reaction_step"] = k
    risk["post_earnings_day_abs_move_median"] = float(np.median(np.abs(np.expm1(jump))))
    risk["p_252_up_given_positive_reaction"] = float((np.exp(d[jump > 0, -1]) > s0).mean())
    risk["p_252_up_given_negative_reaction"] = float((np.exp(d[jump <= 0, -1]) > s0).mean())
    with open(OUT / "flagship_path_risk.json", "w") as fh:
        json.dump(risk, fh, indent=2)
    log(f"Flagship path risk: {risk}")

    # convergence study on the flagship 6-month (126-day) terminal price
    x = f["cp"][:, 2]
    conv = []
    for n in [1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000]:
        if n > len(x):
            break
        xs = x[:n]
        conv.append(dict(n=n, mean=xs.mean(), q05=np.quantile(xs, .05), q50=np.median(xs), q95=np.quantile(xs, .95)))
    pd.DataFrame(conv).to_csv(OUT / "convergence_flagship_126d.csv", index=False)

    # ablations
    arows = []
    abl = ablations(C, cfg, earn)
    for j, (key, m) in enumerate(abl.items()):
        res = S.run(m, args.ablation_paths, chunk, H, CP, s0, seed + 50_000 + 1000 * j)
        arows += S.summarise(res, s0, CP, key)
        log(f"ablation {key}: median@126={np.median(res['cp'][:, 2]):.2f}  q05={np.quantile(res['cp'][:, 2], .05):.2f}")
    pd.DataFrame(arows).to_csv(OUT / "ablations.csv", index=False)

    # export a 200k terminal-price sample for the Python <-> R comparison
    np.savez_compressed(OUT / "flagship_terminal_sample.npz", cp=f["cp"][:200_000].astype(np.float32), checkpoints=np.array(CP))

    if not args.no_figures:
        from figures import make_all
        make_all(C, cfg, results, summ, conv, risk)
    log("Done.")


if __name__ == "__main__":
    main()
