################################################################################
# NVDA 1,000,000-path Monte Carlo -- independent R implementation
#
# Re-estimates every parameter natively in R (rugarch for GJR-GARCH-t) from the
# shared config/model_config.json, then simulates the flagship model and the
# legacy 2025 GBM. Results are compared with the Python engine as a
# cross-implementation integrity check.
#
# Run from project root:  Rscript R/nvda_mc_engine.R
################################################################################
suppressPackageStartupMessages({
  library(jsonlite); library(rugarch); library(dplyr); library(ggplot2)
})
t_start <- Sys.time()
cfg <- fromJSON("config/model_config.json", simplifyVector = TRUE)
dir.create("outputs/r", recursive = TRUE, showWarnings = FALSE)
logf <- function(...) cat(format(Sys.time(), "[%H:%M:%S] "), sprintf(...), "\n", sep = "")

# ---------------------------------------------------------------- data -------
read_yf <- function(path) {
  d <- read.csv(path, stringsAsFactors = FALSE)
  d$Date <- as.Date(substr(d$Date, 1, 10))          # exchange-local calendar date
  d <- d[!duplicated(d$Date, fromLast = TRUE) & !is.na(d$Close), ]   # drop blank-price rows
  d[order(d$Date), ]
}
px  <- read_yf("data/nvda_daily_yf.csv");  px  <- px[px$Date <= as.Date(cfg$valuation_date), ]
spy <- read_yf("data/SPY_daily_yf.csv");   spy <- spy[spy$Date <= as.Date(cfg$valuation_date), ]
S0  <- tail(px$Close, 1)
r   <- data.frame(Date = px$Date[-1], r = diff(log(px$Close)))

earn <- read.csv("data/nvda_earnings_dates_yf.csv", check.names = FALSE, stringsAsFactors = FALSE)
earn <- data.frame(report_date = as.Date(substr(earn[["Earnings Date"]], 1, 10)),
                   surprise = earn[["Surprise(%)"]])
earn <- earn[!duplicated(earn$report_date), ]
pos  <- match(earn$report_date, px$Date)
ok   <- !is.na(pos) & pos < nrow(px)
reac <- data.frame(report_date = earn$report_date[ok],
                   reaction_date = px$Date[pos[ok] + 1],
                   log_reaction = log(px$Close[pos[ok] + 1] / px$Close[pos[ok]]),
                   surprise = earn$surprise[ok])
reac <- reac[order(reac$report_date), ]
logf("S0 = %.2f, %d earnings reactions", S0, nrow(reac))

# ---------------------------------------------------------- calibration -----
r10 <- r[r$Date > tail(r$Date, 1) - round(365.25 * cfg$drift_history_years), ]
r_ne <- r10
is_e <- r_ne$Date %in% reac$reaction_date
r_ne$r[is_e] <- median(r_ne$r[!is_e])                # neutralise earnings days

spec <- ugarchspec(variance.model = list(model = "gjrGARCH", garchOrder = c(1, 1)),
                   mean.model = list(armaOrder = c(0, 0), include.mean = TRUE),
                   distribution.model = "std")
fit <- ugarchfit(spec, data = 100 * r_ne$r, solver = "hybrid")
cf  <- coef(fit)
h0  <- as.numeric(sigma(ugarchforecast(fit, n.ahead = 1)))^2 / 1e4
g <- list(omega = cf[["omega"]] / 1e4, alpha = cf[["alpha1"]], gamma = cf[["gamma1"]],
          beta = cf[["beta1"]], nu = cf[["shape"]], h0 = h0)
# v3: parameter uncertainty -- MLE covariance of (omega, alpha, gamma, beta, nu), decimal units
pn <- c("omega", "alpha1", "gamma1", "beta1", "shape")
V <- vcov(fit); dimnames(V) <- list(names(cf), names(cf))   # rugarch returns it unnamed
V <- V[pn, pn]
sc <- c(1e-4, 1, 1, 1, 1); V <- V * outer(sc, sc)
g_point <- c(g$omega, g$alpha, g$gamma, g$beta, g$nu)
draw_garch <- function(n) {
  bad <- function(x) x[, 1] <= 0 | x[, 2] < 0 | x[, 2] + x[, 3] < 0 | x[, 4] < 0 |
    x[, 2] + 0.5 * x[, 3] + x[, 4] >= 0.995 | x[, 5] <= 3
  th <- MASS::mvrnorm(n, g_point, V)
  for (i in 1:50) { b <- bad(th); if (!any(b)) break; th[b, ] <- MASS::mvrnorm(sum(b), g_point, V) }
  th[bad(th), ] <- matrix(g_point, sum(bad(th)), 5, byrow = TRUE)
  th
}
logf("GJR-GARCH-t (rugarch): alpha=%.4f gamma=%.4f beta=%.4f nu=%.2f  h0 vol=%.3f",
     g$alpha, g$gamma, g$beta, g$nu, sqrt(h0 * 252))

# CAPM beta on weekly returns (3y)
rs <- r[r$Date > tail(r$Date, 1) - 3 * 365, ]
rm_ <- data.frame(Date = spy$Date[-1], m = diff(log(spy$Close)))
w <- inner_join(rs, rm_, by = "Date") %>% mutate(wk = format(Date, "%G-%V")) %>%
  group_by(wk) %>% summarise(s = sum(r), m = sum(m), .groups = "drop")
beta_spy <- cov(w$s, w$m) / var(w$m)

yrs <- nrow(r10) / 252
sig_ann <- sd(r10$r) * sqrt(252)
m_hat <- mean(r10$r) * 252 + 0.5 * sig_ann^2
se <- sig_ann / sqrt(yrs)
prior <- cfg$risk_free_rate + beta_spy * cfg$equity_risk_premium
comps <- lapply(seq_along(cfg$drift_prior_sd), function(i) {
  psd <- cfg$drift_prior_sd[i]; wd <- 1 / se^2; wp <- 1 / psd^2
  c(mean = (wd * m_hat + wp * prior) / (wd + wp), sd = sqrt(1 / (wd + wp)), w = cfg$drift_prior_weights[i])
})
comps <- do.call(rbind, comps)
mix_mean <- sum(comps[, "mean"] * comps[, "w"])
logf("Drift: sample=%.3f (se %.3f) CAPM prior=%.3f (beta %.2f) -> BMA posterior mean %.3f",
     m_hat, se, prior, beta_spy, mix_mean)

# earnings jump scales (t(4): scale == E|J|)
hist_scale <- mean(abs(tail(reac$log_reaction, 12)))
# v3: solve E| clip(s*t4) + sqrt(h0)*Z | = implied move numerically (fixed draws)
hol <- as.Date(cfg$nyse_holidays)
days <- seq(as.Date(cfg$valuation_date) + 1, by = "day", length.out = 500)
days <- days[!(weekdays(days) %in% c("Saturday", "Sunday")) & !(days %in% hol)][1:cfg$horizon_days]
# v3: after-close report on a trading day -> reaction next day; on a non-trading day -> first trading day
rd <- as.Date(cfg$earnings$report_dates); rd <- rd[rd >= as.Date(cfg$valuation_date)]
rep_steps <- sapply(rd, function(d) { i <- which(days >= d)[1]; if (is.na(i)) NA else if (days[i] == d) i + 1 else i })
rep_steps <- rep_steps[!is.na(rep_steps) & rep_steps <= cfg$horizon_days]
# the options-implied move applies only to the report named in implied_move_report_date (if it is still ahead)
imp_for <- cfg$earnings$implied_move_report_date
implied_used <- length(rd) > 0 && !is.null(cfg$earnings$next_report_implied_abs_move) &&
  (is.null(imp_for) || as.Date(imp_for) == min(rd))
if (implied_used) {
  set.seed(11); T4 <- rt(2e6, cfg$earnings$jump_t_df); Z <- rnorm(2e6)
  next_scale <- uniroot(function(s) mean(abs(pmin(pmax(s * T4, -0.45), 0.45) + sqrt(h0) * Z)) -
                          cfg$earnings$next_report_implied_abs_move, c(1e-4, 0.5))$root
  rm(T4, Z)
} else next_scale <- hist_scale
e_scale <- c(next_scale, rep(hist_scale, length(rep_steps) - 1))
logf("Earnings steps: %s  scales: %s", paste(rep_steps, collapse = ","), paste(round(e_scale, 4), collapse = ","))

# ------------------------------------------------------------ simulation ----
set.seed(cfg$seed)
clip <- 0.45; df_e <- cfg$earnings$jump_t_df
e_comp <- sapply(e_scale, function(s) log(mean(exp(pmin(pmax(s * rt(4e6, df_e), -clip), clip)))))
sw <- cfg$black_swans
swans <- lapply(names(sw)[!startsWith(names(sw), "_")], function(k) {
  s <- sw[[k]]
  list(lam = if (!is.null(s$lambda_first_90d)) function(t) ifelse(t <= 63, s$lambda_first_90d, s$lambda_after)
             else function(t) s$lambda,
       m = s$log_mean, sd = s$log_sd, var_excess = s$vol_multiplier^2 - 1,  # v3: multiplies VOL
       decay = 0.5^(1 / s$vol_halflife_days))
})

sim_flagship <- function(n) {
  k <- sample.int(nrow(comps), n, replace = TRUE, prob = comps[, "w"])
  mu_i <- comps[k, "mean"] + comps[k, "sd"] * rnorm(n)
  th <- draw_garch(n)
  om <- th[, 1]; al <- th[, 2]; ga <- th[, 3]; be <- th[, 4]; nu <- th[, 5]; sc <- sqrt((nu - 2) / nu)
  h <- rep(g$h0, n); x <- rep(log(S0), n)
  ex <- matrix(0, length(swans), n); ev <- integer(n); evk <- matrix(0L, length(swans), n)
  peak <- x; mdd <- numeric(n)
  out <- matrix(NA_real_, n, length(cfg$checkpoints_days))
  for (t in 1:cfg$horizon_days) {
    he <- h * (1 + colSums(ex))
    z <- rt(n, nu) * sc
    eps <- sqrt(he) * z
    rr <- mu_i / 252 - 0.5 * he + eps
    h <- om + (al + ga * (z < 0)) * h * z^2 + be * h
    j <- match(t, rep_steps)
    if (!is.na(j)) rr <- rr + pmin(pmax(e_scale[j] * rt(n, df_e), -clip), clip) - e_comp[j]
    for (q in seq_along(swans)) {
      s <- swans[[q]]; ex[q, ] <- ex[q, ] * s$decay
      p <- s$lam(t) / 252
      rr <- rr - log1p(p * (exp(s$m + 0.5 * s$sd^2) - 1))
      hit <- runif(n) < p
      if (any(hit)) {
        rr[hit] <- rr[hit] + rnorm(sum(hit), s$m, s$sd)
        ex[q, hit] <- pmax(ex[q, hit], s$var_excess); ev[hit] <- ev[hit] + 1L; evk[q, hit] <- evk[q, hit] + 1L
      }
    }
    x <- x + rr; peak <- pmax(peak, x); mdd <- pmax(mdd, peak - x)
    cpi <- match(t, cfg$checkpoints_days)
    if (!is.na(cpi)) out[, cpi] <- exp(x)
  }
  list(cp = out, mdd = 1 - exp(-mdd), ev = ev, evk = evk)
}

sim_gbm <- function(n, mu, sig) {
  x <- rep(log(S0), n); out <- matrix(NA_real_, n, length(cfg$checkpoints_days))
  for (t in 1:cfg$horizon_days) {
    x <- x + (mu - 0.5 * sig^2) / 252 + sig / sqrt(252) * rnorm(n)
    cpi <- match(t, cfg$checkpoints_days); if (!is.na(cpi)) out[, cpi] <- exp(x)
  }
  list(cp = out)
}

run_chunks <- function(fun, N, chunk = 100000, ...) {
  res <- lapply(seq_len(ceiling(N / chunk)), function(i) fun(min(chunk, N - (i - 1) * chunk), ...))
  list(cp = do.call(rbind, lapply(res, `[[`, "cp")),
       mdd = unlist(lapply(res, `[[`, "mdd")), ev = unlist(lapply(res, `[[`, "ev")),
       evk = do.call(cbind, lapply(res, `[[`, "evk")))
}

N <- cfg$n_paths
t0 <- Sys.time(); F4 <- run_chunks(sim_flagship, N)
logf("Flagship: %s paths x %d days in %.1fs", format(N, big.mark = ","), cfg$horizon_days, as.numeric(Sys.time() - t0, units = "secs"))
t0 <- Sys.time(); F0 <- run_chunks(sim_gbm, N, mu = cfg$legacy_gbm$mu, sig = cfg$legacy_gbm$sigma)
logf("Legacy GBM: %s paths in %.1fs", format(N, big.mark = ","), as.numeric(Sys.time() - t0, units = "secs"))

qs <- c(.01, .05, .10, .25, .50, .75, .90, .95, .99)
summ <- function(res, name) do.call(rbind, lapply(seq_along(cfg$checkpoints_days), function(k) {
  x <- res$cp[, k]; q <- quantile(x, qs, names = FALSE)
  data.frame(model = name, day = cfg$checkpoints_days[k], mean = mean(x), sd = sd(x),
             q01 = q[1], q05 = q[2], q10 = q[3], q25 = q[4], q50 = q[5], q75 = q[6], q90 = q[7], q95 = q[8], q99 = q[9],
             p_up = mean(x > S0), p_down30 = mean(x < 0.7 * S0), VaR95 = S0 - q[2], ES95 = S0 - mean(x[x <= q[2]]))
}))
S <- rbind(summ(F0, "M0_legacy_GBM"), summ(F4, "M4_flagship"))
write.csv(S, "outputs/r/summary_r.csv", row.names = FALSE)
write_json(list(S0 = S0, garch = g, beta = beta_spy, drift_sample = m_hat, drift_se = se, capm_prior = prior,
                drift_components = comps, drift_bma_mean = mix_mean, earnings_steps = rep_steps,
                earnings_scales = e_scale, surprise_ols = coef(summary(lm(log_reaction ~ surprise, reac))),
                p_any_black_swan = mean(F4$ev > 0),
                p_any_by_type = setNames(as.list(rowMeans(F4$evk > 0)), names(sw)[!startsWith(names(sw), "_")]),
                mdd_median = median(F4$mdd)),
           "outputs/r/calibration_r.json", auto_unbox = TRUE, pretty = TRUE, digits = 8)

# ------------------------------------------ cross-implementation comparison --
py <- read.csv("outputs/python/summary_by_model.csv")
cmp <- inner_join(S %>% select(model, day, mean, q05, q50, q95, p_up),
                  py %>% select(model, day, mean, q05, q50, q95, p_up),
                  by = c("model", "day"), suffix = c("_R", "_Py")) %>%
  mutate(rel_diff_q50 = q50_R / q50_Py - 1, rel_diff_q05 = q05_R / q05_Py - 1, rel_diff_q95 = q95_R / q95_Py - 1)
write.csv(cmp, "outputs/r/python_vs_r.csv", row.names = FALSE)
print(cmp, digits = 4)

# figure: overlay of Python and R flagship 6-month distributions
d6 <- data.frame(price = F4$cp[, 3])
p <- ggplot(d6, aes(price)) +
  geom_density(aes(y = after_stat(density)), fill = "#c44e52", alpha = 0.35, colour = "#c44e52", adjust = 0.6) +
  geom_vline(xintercept = S0, linetype = "dashed") +
  scale_x_log10(limits = c(40, 700), labels = scales::dollar) +
  labs(title = "R engine: flagship 6-month price distribution (1,000,000 paths)",
       subtitle = sprintf("median $%.0f | 5%%-95%%: $%.0f - $%.0f | Python median $%.0f",
                          median(F4$cp[, 3]), quantile(F4$cp[, 3], .05), quantile(F4$cp[, 3], .95),
                          py$q50[py$model == "M4_flagship" & py$day == 126]),
       x = "Price (USD, log scale)", y = "Density of log10 price") + theme_minimal()
ggsave("outputs/figures/fig09_R_flagship_6m.png", p, width = 9, height = 4.2, dpi = 130)
logf("R engine done in %.1f min", as.numeric(Sys.time() - t_start, units = "mins"))
