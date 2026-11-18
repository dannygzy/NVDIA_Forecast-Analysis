"""Earnings-event analysis for the NEXT report whose reaction is not yet in the price
(taken from the calendar in config/model_config.json; 17 Nov 2026 until its reaction closes).

1. The flagship model's own distribution of the earnings-day move (1,000,000 paths).
2. Conditional forecasts: re-run the flagship with the reaction FIXED at a grid of
   scenarios (everything else unchanged), 200,000 paths each, to show how much the outcome
   of the report shifts the 1-, 6- and 12-month distributions.

Note: the model keeps the drift unchanged after the report (semi-strong EMH). The
post-earnings-announcement-drift literature suggests a small continuation effect, so
these conditional medians are, if anything, slightly compressed towards each other.

Run from project root:  python python/earnings_scenarios.py
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nvda_mc import data as D  # noqa: E402
from nvda_mc import simulate as S  # noqa: E402
from run_forecast import calibrate_all, build_models  # noqa: E402

OUT = D.OUT / "python"
FIG = D.OUT / "figures"

# Scenario grid (simple % move on the reaction day) with the narrative each one usually corresponds to
SCENARIOS = [
    (-0.20, "Severe miss / guide-down, leadership credibility shock"),
    (-0.12, "Guide below consensus or margin miss"),
    (-0.06, "In-line beat, cautious guidance"),
    (0.00, "In line, no news"),
    (+0.06, "Clean beat, guidance at or above consensus"),
    (+0.12, "Beat-and-raise, reassuring on AI demand and China"),
    (+0.20, "Blow-out quarter, relief rally"),
]


class ScenarioEarnings(S.Earnings):
    """Earnings process whose first report produces a fixed, known reaction."""

    def __init__(self, base: S.Earnings, first_step: int, simple_move: float):
        self.__dict__.update(base.__dict__)
        self.first_step, self.fixed = first_step, float(np.log1p(simple_move))

    def __call__(self, t, n, rng):
        if t == self.first_step:
            return np.full(n, self.fixed)
        return super().__call__(t, n, rng)


def main():
    cfg = D.load_config()
    C = calibrate_all(cfg)
    s0 = C["s0"]
    models, earn, _ = build_models(C, cfg)
    flag = models["M4_flagship"]
    ep = C["earnp"]
    step = int(ep.report_steps[0])
    seed = cfg["seed"]
    implied = cfg["earnings"]["next_report_implied_abs_move"] if ep.implied_used else None
    rep_lbl = pd.Timestamp(ep.next_report_date).strftime("%d %b %Y").lstrip("0")
    reac_lbl = pd.Timestamp(ep.next_reaction_date).strftime("%d %b").lstrip("0")

    # 1. model-implied distribution of the reaction-day move (1M paths). When the reaction is on
    # step 1 (valuation on the report day) there is no "day 0" checkpoint: the base is S0 itself.
    if step >= 2:
        res = S.run(flag, 1_000_000, 50_000, step, [step - 1, step], s0, seed + 777)
        move = res["cp"][:, 1] / res["cp"][:, 0] - 1
    else:
        res = S.run(flag, 1_000_000, 50_000, step, [step], s0, seed + 777)
        move = res["cp"][:, 0] / s0 - 1
    assert np.isfinite(move).all(), "non-finite earnings moves"
    dist = dict(
        report_date=ep.next_report_date, reaction_date=ep.next_reaction_date, reaction_step=step,
        options_implied_abs_move=implied, implied_used=bool(ep.implied_used),
        scale_source="options-implied move" if ep.implied_used else "12-quarter average reaction (no options quote yet)",
        model_mean_abs_move=float(np.mean(np.abs(move))), model_median_abs_move=float(np.median(np.abs(move))),
        p_move_gt_10pct=float((np.abs(move) > 0.10).mean()), p_up_gt_10pct=float((move > 0.10).mean()),
        p_down_gt_10pct=float((move < -0.10).mean()), p_up=float((move > 0).mean()),
        quantiles={f"q{int(q * 100):02d}": float(np.quantile(move, q)) for q in (0.05, 0.10, 0.25, 0.5, 0.75, 0.90, 0.95)},
        historical_mean_abs_reaction_12q=float(C["earnp"].hist_mean_abs),
        historical_reactions_last8=[round(float(x), 4) for x in np.expm1(C["reac"]["log_reaction"].tail(8))],
    )
    hist = np.histogram(move, bins=np.linspace(-0.35, 0.35, 71))
    dist["hist_edges"] = hist[1].round(4).tolist()
    dist["hist_density"] = (hist[0] / hist[0].sum()).round(6).tolist()
    # probability of each scenario bucket (midpoints between grid points)
    grid = np.array([m for m, _ in SCENARIOS])
    edges = np.concatenate([[-np.inf], (grid[1:] + grid[:-1]) / 2, [np.inf]])
    dist["scenario_bucket_probability"] = {f"{m:+.0%}": float(((move >= lo) & (move < hi)).mean())
                                           for m, lo, hi in zip(grid, edges[:-1], edges[1:])}
    print(json.dumps({k: v for k, v in dist.items() if not k.startswith("hist")}, indent=1))

    # 2. conditional forecasts
    rows = []
    g = asdict(C["garch"])
    for j, (m, story) in enumerate(SCENARIOS):
        e = ScenarioEarnings(earn, step, m)
        mod = S.FlagshipGARCHJump(g, C["drift"].post_mean_ann, C["drift"].post_sd_ann, e, cfg["black_swans"],
                                  mu_components=C["drift"].components)
        cps = sorted({step, 21, 126, 252})   # S.run needs ascending checkpoints
        r = S.run(mod, 200_000, 50_000, cfg["horizon_days"], cps, s0, seed + 9000 + j)
        ci = {d: cps.index(d) for d in cps}
        row = dict(reaction=m, scenario=story, price_after_reaction=s0 * (1 + m),
                   bucket_probability=dist["scenario_bucket_probability"][f"{m:+.0%}"])
        for d in (21, 126, 252):
            x = r["cp"][:, ci[d]]
            row.update({f"med_{d}": float(np.median(x)), f"q05_{d}": float(np.quantile(x, .05)),
                        f"q95_{d}": float(np.quantile(x, .95)), f"p_up_{d}": float((x > s0).mean())})
        row["p_touch_120"] = float((r["min"] < 120).mean())
        rows.append(row)
        print(f"{m:+.0%}: 6m median {row['med_126']:.1f}  12m median {row['med_252']:.1f}  P(up 12m) {row['p_up_252']:.2f}")
    sc = pd.DataFrame(rows)
    sc.to_csv(OUT / "earnings_scenarios.csv", index=False)
    with open(OUT / "earnings_reaction_distribution.json", "w") as f:
        json.dump(dist, f, indent=2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.3))
    c = 0.5 * (hist[1][1:] + hist[1][:-1])
    ax[0].bar(c * 100, np.array(dist["hist_density"]) * 100, width=0.95, color="#76b041")
    ref = implied if implied is not None else dist["model_mean_abs_move"]
    for v in (-ref, ref):
        ax[0].axvline(v * 100, color="k", ls="--", lw=0.9)
    ax[0].set_title(f"Model distribution of the {reac_lbl} earnings reaction (1M paths)\n"
                    f"median |move| {dist['model_median_abs_move']:.1%}, P(|move|>10%) {dist['p_move_gt_10pct']:.0%}; "
                    f"dashed = ±{ref:.1%} {'implied' if implied is not None else 'model mean'}")
    ax[0].set_xlabel("Reaction-day move (%)")
    ax[0].set_ylabel("% of paths")
    x = sc["reaction"] * 100
    for col, lab, colr in [("med_21", "1-month median", "#4c72b0"), ("med_126", "6-month median", "#c44e52"), ("med_252", "12-month median", "#333")]:
        ax[1].plot(x, sc[col], marker="o", label=lab, color=colr)
    ax[1].fill_between(x, sc["q05_126"], sc["q95_126"], color="#c44e52", alpha=0.12, label="6-month 5-95%")
    ax[1].axhline(s0, color="k", ls=":", lw=0.8)
    ax[1].set_xlabel(f"Assumed {reac_lbl} reaction (%)")
    ax[1].set_ylabel("USD")
    ax[1].set_title(f"Conditional forecasts given the {rep_lbl} report's reaction (200k paths each)")
    ax[1].legend(fontsize=8)
    for a in ax:
        a.grid(alpha=0.25)
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig11_earnings_scenarios.png", dpi=130)


if __name__ == "__main__":
    main()
