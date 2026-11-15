"""Chunked Monte Carlo engine.

All models expose  start(n, rng)  and  step(t, rng) -> daily log-return array.
The engine streams paths in chunks so 1,000,000+ paths never need a full
(paths x days) matrix in memory -- the 2025 script built a 10M x 126 matrix
(~10 GB) and then looped over it with apply(), which is what made it fail.

Every jump component is *compensated*: we subtract log E[e^J] so that the
expected gross return of each component is 1, and the total expected return
equals the drift posterior. Under semi-strong EMH the current price already
discounts known tail risks; jumps then change the *shape* of the distribution
(fatter left tail, lower median) rather than its mean.
"""
from __future__ import annotations

import numpy as np

TD = 252.0


def _std_t(rng, df, size):
    """Student-t draws rescaled to unit variance."""
    return rng.standard_t(df, size) * np.sqrt((df - 2.0) / df)


def _log_mgf_normal(m, s):
    return m + 0.5 * s * s


def _log_mgf_t_jump(mean, scale, df, clip, n=4_000_000, seed=7):
    """log E[exp(J)] for J = mean + scale*t(df), clipped (the t has no MGF otherwise)."""
    rng = np.random.default_rng(seed)
    j = np.clip(mean + scale * rng.standard_t(df, n), -clip, clip)
    return float(np.log(np.mean(np.exp(j))))


class Earnings:
    """Scheduled after-close earnings jumps, J = scale*t(df), clipped at +/-clip."""

    def __init__(self, steps, scales, df=4, clip=0.45, mean=0.0):
        self.map = {int(s): float(c) for s, c in zip(steps, scales)}
        self.df, self.clip, self.mean = df, clip, mean
        self.comp = {s: _log_mgf_t_jump(mean, c, df, clip) for s, c in self.map.items()}

    def __call__(self, t, n, rng):
        if t not in self.map:
            return None
        j = np.clip(self.mean + self.map[t] * rng.standard_t(self.df, n), -self.clip, self.clip)
        return j - self.comp[t]


class GBM:
    name = "GBM"

    def __init__(self, mu, sigma, earnings: Earnings | None = None, label=None):
        self.mu, self.sigma, self.earn = mu, sigma, earnings
        if label:
            self.name = label

    def start(self, n, rng):
        self.n = n

    def step(self, t, rng):
        dt = 1 / TD
        r = (self.mu - 0.5 * self.sigma ** 2) * dt + self.sigma * np.sqrt(dt) * rng.standard_normal(self.n)
        if self.earn is not None:
            j = self.earn(t, self.n, rng)
            if j is not None:
                r += j
        return r


class Merton:
    name = "Merton jump-diffusion"

    def __init__(self, mu, sigma, lam, jm, js):
        self.mu, self.sigma, self.lam, self.jm, self.js = mu, sigma, lam, jm, js
        self.k = np.exp(jm + 0.5 * js ** 2) - 1

    def start(self, n, rng):
        self.n = n

    def step(self, t, rng):
        dt = 1 / TD
        N = rng.poisson(self.lam * dt, self.n)
        J = N * self.jm + np.sqrt(N) * self.js * rng.standard_normal(self.n)
        drift = (self.mu - self.lam * self.k - 0.5 * self.sigma ** 2) * dt
        return drift + self.sigma * np.sqrt(dt) * rng.standard_normal(self.n) + J


class RegimeSwitching:
    """2-state Markov-switching volatility, common expected return, + earnings jumps."""
    name = "Markov regime-switching"

    def __init__(self, mu, sig, P, p0, earnings: Earnings | None = None):
        self.mu = mu
        self.sig = np.asarray(sig)
        self.P = np.asarray(P)
        self.p0 = np.asarray(p0)
        self.earn = earnings

    def start(self, n, rng):
        self.n = n
        p1 = self.p0 @ self.P          # filtered prob. at t=0 -> predicted prob. for day 1
        self.s = (rng.random(n) < p1[1]).astype(np.int8)

    def step(self, t, rng):
        sd = self.sig[self.s]
        r = self.mu / TD - 0.5 * sd ** 2 + sd * rng.standard_normal(self.n)
        if self.earn is not None:
            j = self.earn(t, self.n, rng)
            if j is not None:
                r += j
        u = rng.random(self.n)
        stay = self.P[self.s, self.s]
        self.s = np.where(u < stay, self.s, 1 - self.s).astype(np.int8)
        return r


class FlagshipGARCHJump:
    """GJR-GARCH(1,1)-t diffusion + scheduled earnings jumps + three black-swan
    compound-Poisson processes (each with a decaying volatility after-shock)
    + drift uncertainty (one drift draw per path)
    + GARCH parameter uncertainty (one draw per path from the MLE covariance; v3)."""
    name = "Flagship: GJR-GARCH-t + earnings + black swans"

    def __init__(self, garch, mu_mean, mu_sd, earnings: Earnings, swans: dict, use_swans=True,
                 compensate_swans=True, label=None, mu_components=None, param_uncertainty=True):
        # mu_components: optional [(mean, sd, weight, ...), ...] -> per-path drift drawn from a mixture
        self.g, self.mu_mean, self.mu_sd, self.earn = garch, mu_mean, mu_sd, earnings
        self.mu_comp = mu_components
        self.use_swans, self.compensate = use_swans, compensate_swans
        self.param_unc = param_uncertainty and garch.get("cov") is not None
        self.swans = []
        for key, s in swans.items():
            if key.startswith("_"):
                continue
            lam_fn = (lambda t, s=s: s["lambda_first_90d"] if t <= 63 else s["lambda_after"]) if "lambda_first_90d" in s \
                else (lambda t, s=s: s["lambda"])
            self.swans.append(dict(key=key, lam=lam_fn, m=s["log_mean"], sd=s["log_sd"],
                                   var_excess=s["vol_multiplier"] ** 2 - 1.0, decay=0.5 ** (1.0 / s["vol_halflife_days"])))
        if label:
            self.name = label

    def start(self, n, rng):
        self.n = n
        self.h = np.full(n, self.g["h0"])
        if self.mu_comp and len(self.mu_comp) > 1:
            c = np.asarray([x[:3] for x in self.mu_comp], dtype=float)
            k = rng.choice(len(c), size=n, p=c[:, 2] / c[:, 2].sum())
            self.mu_i = c[k, 0] + c[k, 1] * rng.standard_normal(n)
        elif self.mu_sd > 0:
            self.mu_i = self.mu_mean + self.mu_sd * rng.standard_normal(n)
        else:
            self.mu_i = np.full(n, self.mu_mean)
        self.excess = np.zeros((len(self.swans), n))
        self.events = np.zeros(n, dtype=np.int16)
        self.events_k = np.zeros((len(self.swans), n), dtype=np.int16)
        g = self.g
        point = np.array([g["omega"], g["alpha"], g["gamma"], g["beta"], g["nu"]])
        if self.param_unc:
            th = self._draw_params(point, np.asarray(g["cov"]), n, rng)
        else:
            th = np.tile(point, (n, 1))
        self.om, self.al, self.ga, self.be, self.nu = (th[:, i] for i in range(5))
        self.tscale = np.sqrt((self.nu - 2.0) / self.nu)

    @staticmethod
    def _draw_params(point, cov, n, rng, max_iter=50):
        """Draw (omega, alpha, gamma, beta, nu) ~ MVN(MLE, cov); redraw invalid sets
        (omega<=0, negative ARCH terms, persistence>=0.995, nu<=3)."""
        th = rng.multivariate_normal(point, cov, size=n, method="eigh")

        def bad(x):
            return ((x[:, 0] <= 0) | (x[:, 1] < 0) | (x[:, 1] + x[:, 2] < 0) | (x[:, 3] < 0)
                    | (x[:, 1] + 0.5 * x[:, 2] + x[:, 3] >= 0.995) | (x[:, 4] <= 3.0))
        for _ in range(max_iter):
            b = bad(th)
            if not b.any():
                break
            th[b] = rng.multivariate_normal(point, cov, size=int(b.sum()), method="eigh")
        th[bad(th)] = point
        return th

    def step(self, t, rng):
        n = self.n
        mult = 1.0 + self.excess.sum(axis=0)
        h_eff = self.h * mult
        z = rng.standard_t(self.nu) * self.tscale
        eps = np.sqrt(h_eff) * z
        r = self.mu_i / TD - 0.5 * h_eff + eps
        # GARCH recursion on the *base* variance (after-shocks are multiplicative overlays)
        self.h = self.om + (self.al + self.ga * (z < 0)) * self.h * z * z + self.be * self.h
        j = self.earn(t, n, rng)
        if j is not None:
            r += j
        if self.use_swans:
            self.excess *= np.array([s["decay"] for s in self.swans])[:, None]
            for k, s in enumerate(self.swans):
                p = s["lam"](t) / TD
                hit = rng.random(n) < p
                if self.compensate:
                    r -= np.log1p(p * (np.exp(_log_mgf_normal(s["m"], s["sd"])) - 1))
                nh = int(hit.sum())
                if nh:
                    r[hit] += s["m"] + s["sd"] * rng.standard_normal(nh)
                    self.excess[k, hit] = np.maximum(self.excess[k, hit], s["var_excess"])
                    self.events[hit] += 1
                    self.events_k[k, hit] += 1
        return r


def run(model, n_paths, chunk, horizon, checkpoints, s0, seed, keep_daily=0, n_spaghetti=60):
    """Stream `n_paths` paths through `model`. Returns checkpoint prices for every path,
    path-wise min price & max drawdown, black-swan counts, and (optionally) the full daily
    log-price matrix for the first `keep_daily` paths (for fan charts)."""
    n_chunks = int(np.ceil(n_paths / chunk))
    seeds = np.random.SeedSequence(seed).spawn(n_chunks)
    cps = np.asarray(checkpoints)
    out_cp = np.empty((n_paths, len(cps)), dtype=np.float64)
    out_min = np.empty(n_paths)
    out_mdd = np.empty(n_paths)
    out_ev = np.zeros(n_paths, dtype=np.int16)
    out_evk = None
    daily = np.empty((min(keep_daily, n_paths), horizon), dtype=np.float32) if keep_daily else None
    lo = 0
    for c in range(n_chunks):
        rng = np.random.Generator(np.random.PCG64(seeds[c]))
        n = min(chunk, n_paths - lo)
        model.start(n, rng)
        x = np.full(n, np.log(s0))
        peak, mdd, mn = x.copy(), np.zeros(n), x.copy()
        k = 0
        for t in range(1, horizon + 1):
            x = x + model.step(t, rng)
            np.maximum(peak, x, out=peak)
            np.maximum(mdd, peak - x, out=mdd)
            np.minimum(mn, x, out=mn)
            if daily is not None and lo < daily.shape[0]:
                m = min(n, daily.shape[0] - lo)
                daily[lo:lo + m, t - 1] = x[:m]
            if k < len(cps) and t == cps[k]:
                out_cp[lo:lo + n, k] = np.exp(x)
                k += 1
        out_min[lo:lo + n] = np.exp(mn)
        out_mdd[lo:lo + n] = 1 - np.exp(-mdd)
        if hasattr(model, "events"):
            out_ev[lo:lo + n] = model.events
            if out_evk is None:
                out_evk = np.zeros((model.events_k.shape[0], n_paths), dtype=np.int16)
            out_evk[:, lo:lo + n] = model.events_k
        lo += n
    return dict(cp=out_cp, min=out_min, mdd=out_mdd, events=out_ev, events_k=out_evk,
                swan_keys=[s["key"] for s in getattr(model, "swans", [])], daily=daily, n_chunks=n_chunks, chunk=chunk)


QUANTS = [0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]


def summarise(res, s0, checkpoints, model_name):
    """Distribution summary per checkpoint, with batch-means Monte Carlo standard errors."""
    rows = []
    cp = res["cp"]
    nb, ch = res["n_chunks"], res["chunk"]
    for k, d in enumerate(checkpoints):
        x = cp[:, k]
        q = np.quantile(x, QUANTS)
        # batch-means MCSE: variability of chunk-level statistics / sqrt(#chunks)
        if nb >= 5:
            batches = [x[i * ch:(i + 1) * ch] for i in range(nb) if len(x[i * ch:(i + 1) * ch]) == ch]
            bq = np.array([np.quantile(b, [0.05, 0.5, 0.95]) for b in batches])
            bm = np.array([b.mean() for b in batches])
            se_q = bq.std(axis=0, ddof=1) / np.sqrt(len(batches))
            se_mean = bm.std(ddof=1) / np.sqrt(len(batches))
        else:
            se_q, se_mean = [np.nan] * 3, np.nan
        var5 = s0 - q[1]
        es5 = s0 - x[x <= q[1]].mean()
        row = dict(model=model_name, day=d, mean=x.mean(), mean_mcse=se_mean, sd=x.std(),
                   **{f"q{int(p * 100):02d}": v for p, v in zip(QUANTS, q)},
                   q05_mcse=se_q[0], q50_mcse=se_q[1], q95_mcse=se_q[2],
                   p_up=float((x > s0).mean()), p_down30=float((x < 0.7 * s0).mean()),
                   p_up50=float((x > 1.5 * s0).mean()), VaR95=var5, ES95=es5)
        rows.append(row)
    return rows
