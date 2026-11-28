"""Export every number the interactive presentation (docs/index.html) needs into docs/data.js.

The models are re-simulated with the SAME seeds as run_forecast.py (SeedSequence children
depend only on the chunk index), so all figures in the deck are identical to the report.
Run from project root after run_forecast.py, run_backtest.py, earnings_scenarios.py and
the R scripts:   python python/build_presentation_data.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nvda_mc import data as D  # noqa: E402
from nvda_mc import simulate as S  # noqa: E402
from run_forecast import calibrate_all, build_models  # noqa: E402

ROOT = D.ROOT
PY, RR = D.OUT / "python", D.OUT / "r"
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)


def r(x, n=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def main():
    cfg = D.load_config()
    C = calibrate_all(cfg)
    s0 = C["s0"]
    models, _, _ = build_models(C, cfg)
    H, CP, chunk, seed = cfg["horizon_days"], cfg["checkpoints_days"], cfg["chunk_size"], cfg["seed"]
    N = cfg["n_paths"]
    cal = C["calendar"]

    out = {"meta": dict(valuation_date=cfg["valuation_date"], s0=r(s0), n_paths=N, horizon_days=H,
                        ath=r(C["px"].max()), ath_date=str(C["px"].idxmax().date()),
                        checkpoint_dates={str(d): str(cal[d - 1].date()) for d in CP},
                        next_report_date=C["earnp"].next_report_date, next_reaction_date=C["earnp"].next_reaction_date,
                        implied_used=bool(C["earnp"].implied_used),
                        last_report_date=str(C["reac"]["report_date"].iloc[-1].date()),
                        last_reaction_date=str(C["reac"]["reaction_date"].iloc[-1].date()),
                        last_reaction_move=r(np.expm1(C["reac"]["log_reaction"].iloc[-1]), 4))}

    px = C["px"].loc["2024-01":]
    out["history"] = dict(dates=[str(d.date()) for d in px.index], close=[r(v) for v in px.values])
    out["events"] = [
        {"date": "2025-01-27", "label": "DeepSeek shock"}, {"date": "2025-04-04", "label": "Tariff shock"},
        {"date": "2026-10-06", "label": "All-time high $239"}, {"date": "2026-11-05", "label": "AI-capex scare (-9.3%)"},
        {"date": "2026-11-12", "label": "CEO resigns"},
        {"date": "2026-11-20", "label": "Sell-off (-14%)"}, {"date": "2026-11-23", "label": "Huang reinstated (+31%)"}]

    bins = np.logspace(np.log10(30), np.log10(900), 91)
    out["hist_bins"] = [r(b) for b in bins]
    out["hists"] = {}
    for i, (key, m) in enumerate(models.items()):
        keep = 100_000 if key in ("M4_flagship", "M0_legacy_GBM") else 0
        res = S.run(m, N, chunk, H, CP, s0, seed + 1000 * i, keep_daily=keep)
        print(f"re-simulated {key}: 6m median {np.median(res['cp'][:, 2]):.2f}")
        out["hists"][key] = {}
        for k, d in enumerate(CP):
            h, _ = np.histogram(np.log(res["cp"][:, k]), bins=np.log(bins))
            out["hists"][key][str(d)] = [r(v, 5) for v in h / h.sum()]
        if key == "M4_flagship":
            dl = np.exp(res["daily"].astype(np.float64))
            qs = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]
            fq = np.quantile(dl, qs, axis=0)
            out["fan"] = dict(dates=[str(d.date()) for d in cal], q=[[r(v) for v in row] for row in fq], levels=qs)
            rng = np.random.default_rng(3)
            idx = rng.choice(dl.shape[0], 40, replace=False)
            out["sample_paths"] = [[r(v, 1) for v in dl[i, ::2]] for i in idx]
            grid = np.concatenate([[0.001, 0.0025], np.arange(0.005, 0.9951, 0.005), [0.9975, 0.999]])
            out["qgrid"] = dict(p=[r(p, 4) for p in grid],
                                q={str(d): [r(v) for v in np.quantile(res["cp"][:, k], grid)] for k, d in enumerate(CP)})
            out["touch"] = {str(lv): r((res["min"] < lv).mean(), 4) for lv in range(60, 165, 5)}
        if key == "M0_legacy_GBM":
            out["legacy_median"] = [r(v) for v in np.median(np.exp(res["daily"].astype(np.float64)), axis=0)]

    summ = pd.read_csv(PY / "summary_by_model.csv")
    out["summary"] = summ.round(4).to_dict(orient="records")
    abl = pd.read_csv(PY / "ablations.csv")
    out["ablations"] = abl.round(4).to_dict(orient="records")
    out["risk"] = json.load(open(PY / "flagship_path_risk.json"))
    calib = json.load(open(PY / "calibration.json"))
    g = calib["garch"]
    out["calib"] = dict(alpha=r(g["alpha"], 4), gamma=r(g["gamma"], 4), beta=r(g["beta"], 4), nu=r(g["nu"], 2),
                        vol_now=r(np.sqrt(g["h0"] * 252), 4), vol_lr=r(g["long_run_vol_ann"], 4),
                        persistence=r(g["persistence"], 4), beta_spy=r(calib["drift"]["beta_vs_spy"], 3),
                        drift_sample=r(calib["drift"]["sample_mean_ann"], 4), drift_capm=r(calib["drift"]["capm_prior_ann"], 4),
                        drift_mix=r(calib["drift"]["post_mean_ann"], 4), drift_mix_sd=r(calib["drift"]["post_sd_ann"], 4),
                        earn_next_scale=r(calib["earnings"]["next_scale"], 4), earn_hist_scale=r(calib["earnings"]["hist_scale"], 4),
                        surprise_beta=r(calib["earnings"]["surprise_beta"], 5), surprise_p=r(calib["earnings"]["surprise_beta_p"], 4),
                        surprise_r2=r(calib["earnings"]["surprise_r2"], 3), regime_p_stress=r(calib["regimes"]["p_last"][1], 3))
    reac = pd.read_csv(PY / "earnings_reactions.csv")
    out["earnings_history"] = [dict(date=d[:10], move=r(np.expm1(x), 4), surprise=r(s, 2))
                               for d, x, s in zip(reac["report_date"], reac["log_reaction"], reac["surprise_pct"])]
    out["earnings_dist"] = json.load(open(PY / "earnings_reaction_distribution.json"))
    out["earnings_scenarios"] = pd.read_csv(PY / "earnings_scenarios.csv").round(4).to_dict(orient="records")

    bt = pd.read_csv(PY / "backtest_scores.csv")
    out["backtest_summary"] = pd.read_csv(PY / "backtest_summary.csv").round(4).to_dict(orient="records")
    out["backtest_dm"] = pd.read_csv(PY / "backtest_dm_tests.csv").round(4).to_dict(orient="records")
    out["pit"] = {f"{m}|{h}": np.histogram(g_["pit"], bins=10, range=(0, 1))[0].tolist()
                  for (m, h), g_ in bt.groupby(["model", "h"])}
    out["py_vs_r"] = pd.read_csv(RR / "python_vs_r.csv").round(4).to_dict(orient="records")
    out["fable"] = pd.read_csv(RR / "fable_vs_montecarlo.csv").round(3).to_dict(orient="records")
    out["fable_wf"] = pd.read_csv(RR / "fable_walkforward_crps_h6m.csv").round(4).to_dict(orient="records")
    out["fable_cov"] = pd.read_csv(RR / "fable_walkforward_coverage.csv").round(4).to_dict(orient="records")

    js = "// Auto-generated by python/build_presentation_data.py -- do not edit by hand\nwindow.NVDA = " + \
         json.dumps(out, separators=(",", ":")) + ";\n"
    (DOCS / "data.js").write_text(js, encoding="utf-8")
    print(f"wrote docs/data.js ({len(js) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
