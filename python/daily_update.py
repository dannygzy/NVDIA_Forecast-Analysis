"""Daily re-run driver: fetch the latest close, roll the valuation date, re-run the full pipeline,
and refresh the generated parts of README.md and the research report.

Run from the project root:   python python/daily_update.py   [--force]

Exit codes
  0  pipeline re-run on a new close; outputs, README and report blocks updated
  3  no new completed trading session since the last run (nothing changed; data files restored)
  1  a pipeline step failed (see outputs/daily/logs/)

What it does NOT do: write narrative text, commit or push. The scheduled task (or a person)
reviews outputs/daily/latest_summary.md, adds the narrative and research-log entry, then commits.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from nvda_mc import data as D  # noqa: E402

CFG = ROOT / "config" / "model_config.json"
OUT = ROOT / "outputs"
DAILY = OUT / "daily"
LOGS = DAILY / "logs"
HIST = DAILY / "history.csv"
RSCRIPT = os.environ.get("RSCRIPT", "C:/Program Files/R/R-4.5.0/bin/Rscript.exe")
BASH = shutil.which("bash") or "C:/Program Files/Git/bin/bash.exe"
PY = sys.executable

MARK = {"readme": ("<!-- DAILY-HEADLINE:START -->", "<!-- DAILY-HEADLINE:END -->"),
        "report": ("<!-- DAILY-RERUNS:START -->", "<!-- DAILY-RERUNS:END -->")}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def run_step(name, cmd, logfile, cwd=ROOT):
    log(f"step: {name}")
    t0 = time.time()
    logfile.parent.mkdir(parents=True, exist_ok=True)
    with open(logfile, "w", encoding="utf-8") as fh:
        p = subprocess.run(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if p.returncode != 0:
        log(f"FAILED: {name} (exit {p.returncode}); log: {logfile}")
        sys.exit(1)
    log(f"  done in {time.time() - t0:.0f}s")


# ------------------------------------------------------------------ snapshot of a finished run
def snapshot() -> dict:
    """Headline numbers from the outputs currently on disk."""
    cal = json.load(open(OUT / "python" / "calibration.json"))
    summ = pd.read_csv(OUT / "python" / "summary_by_model.csv")
    risk = json.load(open(OUT / "python" / "flagship_path_risk.json"))
    ed = json.load(open(OUT / "python" / "earnings_reaction_distribution.json"))
    reac = pd.read_csv(OUT / "python" / "earnings_reactions.csv")
    pvr = pd.read_csv(OUT / "r" / "python_vs_r.csv")
    f = summ[summ.model == "M4_flagship"].set_index("day")
    row = dict(valuation_date=cal["valuation_date"], s0=round(cal["s0"], 2))
    for d in (21, 63, 126, 252):
        row.update({f"med_{d}": round(f.loc[d, "q50"], 2), f"q05_{d}": round(f.loc[d, "q05"], 2),
                    f"q95_{d}": round(f.loc[d, "q95"], 2), f"p_up_{d}": round(f.loc[d, "p_up"], 4)})
    e = cal["earnings"]
    row.update(p_touch_120=round(risk["p_touch_below_120"], 4), p_touch_100=round(risk["p_touch_below_100"], 4),
               mdd_median=round(risk["mdd_median"], 4), p_any_swan=round(risk["p_any_black_swan"], 4),
               vol_now=round(float(np.sqrt(cal["garch"]["h0"] * 252)), 4), drift_mean=round(cal["drift"]["post_mean_ann"], 4),
               next_report=e.get("next_report_date") or str(ed.get("report_date", ""))[:10],
               implied_used=e.get("implied_used", True),
               earn_mean_abs=round(ed["model_mean_abs_move"], 4), earn_p_gt10=round(ed["p_move_gt_10pct"], 4),
               last_report=str(reac["report_date"].iloc[-1])[:10],
               last_reaction=round(float(np.expm1(reac["log_reaction"].iloc[-1])), 4),
               py_vs_r_max_rel_diff=round(float(pvr[["rel_diff_q05", "rel_diff_q50", "rel_diff_q95"]].abs().max().max()), 5),
               run_at=time.strftime("%Y-%m-%d %H:%M"))
    return row


def record(row):
    DAILY.mkdir(parents=True, exist_ok=True)
    h = pd.read_csv(HIST) if HIST.exists() else pd.DataFrame()
    if len(h):
        h = h[h.valuation_date != row["valuation_date"]]
    h = pd.concat([h, pd.DataFrame([row])], ignore_index=True).sort_values("valuation_date")
    h.to_csv(HIST, index=False)
    return h


def archive(vdate):
    dst = OUT / "archive" / vdate
    if dst.exists():
        log(f"archive {dst.relative_to(ROOT)} already exists; skipping")
        return
    # Tables, logs, deck data and the exact config only (~0.5 MB). Figures are not archived: they are
    # reproducible bit-for-bit from the archived config + fixed seed, and would add ~1.2 MB a day to git.
    shutil.copytree(OUT / "r", dst / "r")
    (dst / "config").mkdir()
    shutil.copy2(CFG, dst / "config" / CFG.name)
    (dst / "python").mkdir(parents=True)
    for p in (OUT / "python").iterdir():
        if p.is_file() and p.suffix != ".npz":
            shutil.copy2(p, dst / "python" / p.name)
    (dst / "docs").mkdir()
    shutil.copy2(ROOT / "docs" / "data.js", dst / "docs" / "data.js")
    log(f"archived previous run to {dst.relative_to(ROOT)}")


# ------------------------------------------------------------------ generated markdown
def fmt_day(s):
    return pd.Timestamp(s).strftime("%d %b %Y").lstrip("0")


def headline_md(h: pd.DataFrame) -> str:
    cur = h.iloc[-1]
    prev = h.iloc[-2] if len(h) > 1 else None
    cal = json.load(open(OUT / "python" / "calibration.json"))
    cpd = cal["checkpoint_dates"]
    s0 = cur.s0
    lines = [f"## Headline (flagship model v3, 1,000,000 paths, {fmt_day(cur.valuation_date)} close of ${s0:.2f})", ""]
    if prev is not None:
        lines += [f"Previous run: {fmt_day(prev.valuation_date)} close of ${prev.s0:.2f}. "
                  f"Earlier runs are archived in `outputs/archive/` and listed in `outputs/daily/history.csv`.", ""]
    hdr = "| Horizon | Median | 90% interval | P(price above ${:.2f})* |".format(s0)
    if prev is not None:
        hdr += " Median in previous run |"
    lines += [hdr, "|---|---|---|---|" + ("---|" if prev is not None else "")]
    for d, lab in ((21, "1 month"), (126, "6 months"), (252, "12 months")):
        r = f"| {lab} ({fmt_day(cpd[str(d)])}) | ${cur[f'med_{d}']:.0f} | ${cur[f'q05_{d}']:.0f} – ${cur[f'q95_{d}']:.0f} | {cur[f'p_up_{d}']:.0%} |"
        if prev is not None:
            r += f" ${prev[f'med_{d}']:.0f} |"
        lines.append(r)
    lines += ["", f"\\*Conditional on the drift assumption ({cur.drift_mean:.0%} a year, posterior mean). "
              "See the drift-scenario table in the report for how much this matters.", ""]
    lr = cur.last_reaction
    ev = [f"* Latest realised earnings reaction: report of {fmt_day(cur.last_report)}, next-day move **{lr:+.1%}**."]
    src = "matched to the options-implied move" if bool(cur.implied_used) else "12-quarter average reaction; no options quote yet"
    ev.append(f"* Next report modelled: **{fmt_day(cur.next_report)}** (mean |move| {cur.earn_mean_abs:.1%}, {src}); "
              f"chance of a move larger than 10%: {cur.earn_p_gt10:.0%}.")
    lines += ["**Earnings:**", ""] + ev + ["",
              "**12-month path risk:**", "",
              f"* {cur.p_touch_120:.0%} probability of touching $120 ({cur.p_touch_100:.0%} for $100);",
              f"* median drawdown of {cur.mdd_median:.0%};",
              f"* {cur.p_any_swan:.0%} probability of at least one black-swan event.", "",
              f"Python and R engines agree to within {cur.py_vs_r_max_rel_diff:.2%} on every reported quantile.", "",
              "These are research outputs describing a probability distribution under stated assumptions. "
              "They are **not investment advice**."]
    return "\n".join(lines)


def history_md(h: pd.DataFrame) -> str:
    lines = ["| Valuation close | Price | 1-month median | 6-month median | 12-month median | 12-month P(up) | P(touch $120) | Next report modelled |",
             "|---|---|---|---|---|---|---|---|"]
    for _, r in h.iterrows():
        lines.append(f"| {fmt_day(r.valuation_date)} | ${r.s0:.2f} | ${r.med_21:.1f} | ${r.med_126:.1f} | ${r.med_252:.1f} | "
                     f"{r.p_up_252:.1%} | {r.p_touch_120:.0%} | {fmt_day(r.next_report)} |")
    return "\n".join(lines)


def replace_block(path: Path, key: str, body: str, anchor: str | None = None):
    a, b = MARK[key]
    s = path.read_text(encoding="utf-8")
    block = f"{a}\n{body}\n{b}"
    if a in s and b in s:
        s = s[: s.index(a)] + block + s[s.index(b) + len(b):]
    elif anchor and anchor in s:
        s = s.replace(anchor, block + "\n\n" + anchor, 1)
    else:
        raise RuntimeError(f"markers for {key} not found in {path}")
    path.write_text(s, encoding="utf-8")


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="re-run even if there is no new close")
    ap.add_argument("--skip-fetch", action="store_true")
    args = ap.parse_args()
    cfg = json.load(open(CFG, encoding="utf-8"))
    old_vd = cfg["valuation_date"]

    # make sure the run currently on disk is in the history before it is overwritten
    if not (HIST.exists() and old_vd in set(pd.read_csv(HIST).valuation_date)):
        record(snapshot())

    if not args.skip_fetch:
        run_step("fetch data", [PY, "python/fetch_data.py"], LOGS / "fetch_data.txt")
    last = D.load_prices("nvda").index[-1].strftime("%Y-%m-%d")
    log(f"latest completed close: {last}; previous valuation date: {old_vd}")
    if last <= old_vd and not args.force:
        subprocess.run(["git", "checkout", "--", "data"], cwd=ROOT)
        log("NO_NEW_CLOSE: nothing to do")
        sys.exit(3)

    if last != old_vd:
        archive(old_vd)
        txt = CFG.read_text(encoding="utf-8")
        txt = txt.replace(f'"valuation_date": "{old_vd}"', f'"valuation_date": "{last}"', 1)
        CFG.write_text(txt, encoding="utf-8")
        log(f"config valuation_date {old_vd} -> {last}")

    tag = last
    run_step("unit tests", [PY, "-m", "pytest", "python/tests", "-q", "-p", "no:cacheprovider"], LOGS / f"{tag}_tests.txt")
    run_step("1M-path forecast (Python)", [PY, "python/run_forecast.py"], OUT / "python" / "run_forecast_log.txt")
    run_step("walk-forward backtest", [PY, "python/run_backtest.py"], OUT / "python" / "run_backtest_log.txt")
    run_step("1M-path forecast (R)", [RSCRIPT, "R/nvda_mc_engine.R"], OUT / "r" / "run_r_engine_log.txt")
    run_step("fable cross-check (R)", [RSCRIPT, "R/fable_crosscheck.R"], OUT / "r" / "run_fable_log.txt")
    run_step("earnings scenarios", [PY, "python/earnings_scenarios.py"], OUT / "python" / "run_earnings_log.txt")
    run_step("presentation data", [PY, "python/build_presentation_data.py"], LOGS / f"{tag}_build_presentation.txt")

    row = snapshot()
    h = record(row)
    head = headline_md(h)
    hist = history_md(h)
    replace_block(ROOT / "README.md", "readme", head + "\n\n### Daily re-runs\n\n" + hist)
    replace_block(ROOT / "reports" / "NVDA_MonteCarlo_Research_Report.md", "report",
                  "### Daily re-run history (generated by `python/daily_update.py`)\n\n" + hist)
    (DAILY / "latest_summary.md").write_text(head + "\n\n## Run history\n\n" + hist + "\n", encoding="utf-8")
    run_step("render HTML reports", [BASH, "render_html.sh"], LOGS / f"{tag}_render.txt", cwd=ROOT / "reports")
    run_step("standalone deliverables", [PY, "python/build_standalone.py"], LOGS / f"{tag}_standalone.txt")
    # README/link-preview screenshots: refreshed on a best-effort basis (a failure here must not block a forecast)
    with open(LOGS / f"{tag}_screenshots.txt", "w", encoding="utf-8") as fh:
        rc = subprocess.run([PY, "python/capture_screenshots.py"], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                            env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode
    log("screenshots refreshed" if rc == 0 else f"WARNING: screenshot capture failed (exit {rc}); old screenshots kept")
    print(json.dumps(row, indent=1, default=str))
    log("UPDATED")


if __name__ == "__main__":
    main()
