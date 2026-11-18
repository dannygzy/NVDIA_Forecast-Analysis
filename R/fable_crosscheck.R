################################################################################
# Independent cross-check of the Monte Carlo output with the `fable` framework
# (tidyverts: ARIMA, ETS, random walk with drift, and their combination).
#
# 1. Daily log-price models -> forecast distributions at 21/63/126/252 trading days
#    (analytic + residual-bootstrap), compared with the Monte Carlo flagship.
# 2. Walk-forward accuracy of the same model classes on month-end log prices,
#    scored with CRPS at a 6-month horizon -- directly comparable with the
#    Monte Carlo walk-forward CRPS (also on log price, 126 trading days).
#
# Run from project root:  Rscript R/fable_crosscheck.R
################################################################################
suppressPackageStartupMessages({
  library(jsonlite); library(dplyr); library(tidyr); library(tsibble)
  library(fable); library(fabletools); library(distributional); library(ggplot2)
})
set.seed(20261115)
cfg <- fromJSON("config/model_config.json")
dir.create("outputs/r", showWarnings = FALSE, recursive = TRUE)

px <- read.csv("data/nvda_daily_yf.csv", stringsAsFactors = FALSE)
px$Date <- as.Date(substr(px$Date, 1, 10))
px <- px[!duplicated(px$Date, fromLast = TRUE) & !is.na(px$Close) & px$Date <= as.Date(cfg$valuation_date), ]
px <- px[order(px$Date), ]
S0 <- tail(px$Close, 1)

# ---- 1. daily models on the last 10 years (trading-day index) ---------------
d <- px %>% filter(Date > max(Date) - 3653) %>% transmute(t = row_number(), lp = log(Close)) %>%
  as_tsibble(index = t)
fit <- d %>% model(
  RW_drift = RW(lp ~ drift()),
  ARIMA    = ARIMA(lp),
  ETS      = ETS(lp ~ error("A") + trend("Ad") + season("N"))
) %>% mutate(Combination = (RW_drift + ARIMA + ETS) / 3)
print(report(fit %>% select(ARIMA)))
H <- cfg$horizon_days
fc <- fit %>% forecast(h = H)
cp <- cfg$checkpoints_days
qtab <- fc %>% as_tibble() %>% mutate(h = t - max(d$t)) %>% filter(h %in% cp) %>%
  mutate(q05 = exp(quantile(lp, 0.05)), q50 = exp(quantile(lp, 0.5)), q95 = exp(quantile(lp, 0.95))) %>%
  select(model = .model, day = h, q05, q50, q95)

# residual bootstrap (non-Gaussian, fat-tailed innovations) for RW-drift and ARIMA
boot <- fit %>% select(RW_drift, ARIMA) %>% generate(h = H, times = 5000, bootstrap = TRUE) %>%
  as_tibble() %>% mutate(h = t - max(d$t)) %>% filter(h %in% cp) %>%
  group_by(model = paste0(.model, "_bootstrap"), day = h) %>%
  summarise(q05 = exp(quantile(.sim, .05)), q50 = exp(quantile(.sim, .5)), q95 = exp(quantile(.sim, .95)), .groups = "drop")

mc <- read.csv("outputs/python/summary_by_model.csv") %>% filter(model == "M4_flagship") %>%
  transmute(model = "MonteCarlo_M4_flagship", day, q05, q50, q95)
cmp <- bind_rows(mc, qtab, boot) %>% arrange(day, model) %>%
  mutate(width90_rel = (q95 - q05) / S0, median_vs_S0 = q50 / S0 - 1)
write.csv(cmp, "outputs/r/fable_vs_montecarlo.csv", row.names = FALSE)
print(as.data.frame(cmp), digits = 4)

# ---- 2. walk-forward CRPS on month-end prices, h = 6 months -----------------
m <- px %>% mutate(ym = yearmonth(Date)) %>% group_by(ym) %>% summarise(lp = log(last(Close)), .groups = "drop") %>%
  as_tsibble(index = ym)
first_origin <- yearmonth(as.Date(cfg$backtest$start))
cv <- m %>% filter(ym <= max(ym) - 6) %>% stretch_tsibble(.init = 36, .step = 1) %>%
  group_by(.id) %>% filter(max(ym) >= first_origin) %>% ungroup()
cv <- cv %>% group_by(.id) %>% filter(ym > max(ym) - 120) %>% ungroup()   # rolling 10-year window
cat("walk-forward folds:", n_distinct(cv$.id), "\n")
cvfit <- cv %>% model(RW_drift = RW(lp ~ drift()), ARIMA = ARIMA(lp),
                      ETS = ETS(lp ~ error("A") + trend("Ad") + season("N"))) %>%
  mutate(Combination = (RW_drift + ARIMA + ETS) / 3)
cvfc <- cvfit %>% forecast(h = 6) %>% group_by(.id, .model) %>% filter(row_number() == 6) %>% ungroup()
acc <- cvfc %>% accuracy(m, measures = list(CRPS = CRPS, MAE = MAE, winkler90 = winkler_score), level = 90)
write.csv(acc, "outputs/r/fable_walkforward_crps_h6m.csv", row.names = FALSE)
print(acc)

# 90% coverage of the 6-month-ahead fable intervals
cov <- cvfc %>% hilo(90) %>% unpack_hilo(`90%`) %>% as_tibble() %>%
  left_join(as_tibble(m) %>% rename(actual = lp), by = "ym") %>%
  group_by(.model) %>% summarise(cov90 = mean(actual >= `90%_lower` & actual <= `90%_upper`),
                                 mean_bias = mean(.mean - actual), n = n(), .groups = "drop")
write.csv(cov, "outputs/r/fable_walkforward_coverage.csv", row.names = FALSE)
print(cov)

# ---- figure -----------------------------------------------------------------
pd <- cmp %>% filter(!grepl("bootstrap", model)) %>% mutate(day = factor(day))
g <- ggplot(pd, aes(x = day, y = q50, colour = model)) +
  geom_pointrange(aes(ymin = q05, ymax = q95), position = position_dodge(width = 0.6)) +
  geom_hline(yintercept = S0, linetype = "dashed") +
  scale_y_log10(labels = scales::dollar) +
  labs(title = "fable cross-check vs Monte Carlo flagship: median and 90% interval",
       x = "Horizon (trading days)", y = "Price (log scale)", colour = NULL) +
  theme_minimal() + theme(legend.position = "bottom")
ggsave("outputs/figures/fig10_fable_crosscheck.png", g, width = 9, height = 4.8, dpi = 130)
cat("fable cross-check done\n")
