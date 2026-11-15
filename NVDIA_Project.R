################################################################################
#Read,View and Structure the CSV file
data = read.csv("NVIDIA_Stock_Price_VolumeNumeric.csv", sep=',', header=T)
View(data)
str(data)

#Installation of ggplot if required
if (!require(ggplot2)) install.packages("ggplot2", dependencies = TRUE)
library(ggplot2)

#Convert Date column to Date type
data$Date <- as.Date(data$Date, format = "%d/%m/%Y")

#Extract Year as a Factor
data$Year <- as.factor(format(data$Date, "%Y"))

#Declare the Dependent and Independent Variables
#Dependent Variable: Price (numeric)
#Independent Variable: Year (categorical factor)

#Run One-Way ANOVA Test
anova_result <- aov(Price ~ Year, data = data)

#Summary of ANOVA
summary(anova_result)
#Conclusion: Since p value is < 0.05 reject the null hypothesis — there is a statistically significant difference in NVIDIA’s average closing price between years.

#Box plot of One Way ANOVA test
ggplot(data, aes(x = Year, y = Price)) +
  geom_boxplot(fill = "lightblue", color = "darkblue", outlier.color = "red", outlier.shape = 16) +
  labs(
    title = "Distribution of NVIDIA Closing Prices by Year",
    x = "Year",
    y = "Closing Price (USD)"
  ) +
  theme_minimal() +
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1),
    plot.title = element_text(face = "bold", hjust = 0.5)
  )

#Run Tukey's Honest Significant Difference (HSD) post-hoc test
tukey_result <- TukeyHSD(anova_result)

# Display the result
print(tukey_result)

rm(list = ls())
dev.off()
cat("\014")
################################################################################
#Read,View and Structure the CSV file
data = read.csv("NVIDIA_Stock_Price_VolumeNumeric.csv", sep=',', header=T)
View(data)
str(data)

#Install if not already installed
if (!require(plotly)) install.packages("plotly")
if (!require(dplyr)) install.packages("dplyr")

#Load libraries
library(plotly)
library(dplyr)

#Declare variables as Factors
data$Date <- as.Date(data$Date, format = "%d/%m/%Y")
data$Year <- as.factor(format(data$Date, "%Y"))
data$Month <- as.factor(format(data$Date, "%m"))  # treat month as categorical

#Two-Way ANOVA
anova_2way <- aov(Price ~ Year * Month, data = data)

#View summary of the results
summary(anova_2way)

#Summarise average price by Year and Month
summary_data <- data %>%
  group_by(Year, Month) %>%
  summarise(Average_Price = mean(Price)) %>%
  ungroup()

#Create interactive plot
interactive_plot <- plot_ly(
  summary_data,
  x = ~Month,
  y = ~Average_Price,
  color = ~Year,
  type = 'scatter',
  mode = 'lines+markers',
  text = ~paste("Year:", Year, "<br>Month:", Month, "<br>Price:", round(Average_Price, 2)),
  hoverinfo = 'text'
) %>%
  layout(
    title = "Interactive Plot: NVIDIA Stock Price by Month and Year",
    xaxis = list(title = "Month"),
    yaxis = list(title = "Average Closing Price (USD)"),
    legend = list(title = list(text = "Year")),
    hovermode = "closest"
  )

#Display the plot
interactive_plot

rm(list = ls())
dev.off()
cat("\014")
################################################################################
#Load and prepare the data
data <- read.csv("NVIDIA_Stock_Price_VolumeNumeric.csv", header = TRUE)
data$Date <- as.Date(data$Date, format = "%d/%m/%Y")

#Extract year and month
data$Year <- as.numeric(format(data$Date, "%Y"))
data$Month <- as.numeric(format(data$Date, "%m"))

#Clean and convert additional predictors
data$Vol <- as.numeric(data$Vol)
data$Change <- as.numeric(gsub("%", "", data$Change_Percentage))

#Run multiple linear regression
model <- lm(Price ~ Year + Month + Vol + Change, data = data)

#Summarize the model
summary(model)

#Generate predictions
data$Predicted_Price <- predict(model, newdata = data)

#Plot actual vs predicted with line of best fit
ggplot(data, aes(x = Predicted_Price, y = Price)) +
  geom_point(alpha = 0.4, color = "steelblue") +
  geom_smooth(method = "lm", se = TRUE, color = "darkred", linewidth = 1.2) +
  labs(
    title = "Predicted vs Actual NVIDIA Stock Price",
    x = "Predicted Price (USD)",
    y = "Actual Price (USD)"
  ) +
  theme_minimal()

rm(list = ls())
dev.off()
cat("\014")
################################################################################
#Install Prophet (if not installed)
if (!require(prophet)) {
  install.packages('prophet', dependencies = TRUE)
}
library(prophet)
library(ggplot2)

#Additional libraries
library(dplyr)
library(readr)

#Read and Prepare the Data
data <- read.csv("NVIDIA_Stock_Price_VolumeNumeric.csv", header = TRUE)
data$Date <- as.Date(data$Date, format = "%d/%m/%Y")

#Aggregate to Monthly Average Closing Prices
monthly_data <- data %>%
  mutate(YearMonth = format(Date, "%Y-%m")) %>%
  group_by(YearMonth) %>%
  summarise(Avg_Price = mean(Price)) %>%
  ungroup()

#Convert to Prophet format
prophet_data <- monthly_data %>%
  mutate(ds = as.Date(paste0(YearMonth, "-01")), y = Avg_Price) %>%
  select(ds, y)

#Fit the Prophet Model
model <- prophet(prophet_data)

#Make Future DataFrame for 6 months ahead
future <- make_future_dataframe(model, periods = 6, freq = 'month')

#Forecast
forecast <- predict(model, future)

#Plot using ggplot2 instead of base R
forecast_plot <- ggplot(forecast, aes(x = ds, y = yhat)) +
  geom_line(color = "darkblue", linewidth = 1) +
  geom_ribbon(aes(ymin = yhat_lower, ymax = yhat_upper), fill = "lightblue", alpha = 0.3) +
  labs(
    title = "NVIDIA Stock Price Forecast (Next 6 Months)",
    x = "Date",
    y = "Forecasted Price (USD)"
  ) +
  theme_minimal()

#Print the ggplot forecast
print(forecast_plot)

#Visualize Components (Trend + Seasonality)
prophet_plot_components(model, forecast)

#View Forecasted Values
tail(forecast[, c("ds", "yhat", "yhat_lower", "yhat_upper")], 6)

rm(list = ls())
dev.off()
cat("\014")
################################################################################
# --- PARAMETERS ---
set.seed(42)  # Randomness control
n_sim <- 1000000
n_days <- 126  # ~6 months
mu <- 0.40     # Estimated annual return
sigma <- 0.60  # Estimated annual volatility
start_price <- 152.07  # From Prophet July 1, 2025 forecast

# --- SIMULATE RETURNS ---
dt <- 1 / 252
returns <- matrix(rnorm(n_sim * n_days, mean = (mu - 0.5 * sigma^2) * dt, sd = sigma * sqrt(dt)),
                  nrow = n_days, ncol = n_sim)

# --- PRICE PATHS ---
sim_prices <- apply(returns, 2, function(x) start_price * exp(cumsum(x)))

# --- FINAL PRICES AFTER 6 MONTHS ---
final_prices <- sim_prices[n_days, ]

# --- SUMMARY ---
summary(final_prices)
quantile(final_prices, probs = c(0.05, 0.5, 0.95))

# --- VISUALIZE ---
hist(final_prices, breaks = 50, col = "lightgreen", main = "NVIDIA Monte Carlo Price Forecast",
     xlab = "Price in 6 Months", border = "white")
abline(v = mean(final_prices), col = "red", lwd = 2, lty = 2)

rm(list = ls())
dev.off()
cat("\014")
################################################################################
#Load required libraries
library(dplyr)
library(ggplot2)
library(lubridate)
library(zoo)

#Load Earnings Data
earnings <- read.csv("NVIDIA_Earnings_2020_2025_Updated.csv")
earnings$`Report Date` <- as.Date(earnings$`Report_Date`)
earnings <- earnings %>% mutate(Surprise = `EPS_Actual` - `EPS_Forecast`)

#Simulate stock price data (replace with actual NVDA price history if available)
set.seed(42)
stock_dates <- seq(as.Date("2020-01-01"), as.Date("2025-06-30"), by = "day")
stock_prices <- data.frame(Date = stock_dates)
stock_prices$Price <- 150 + cumsum(rnorm(length(stock_dates), 0, 5))

#Merge earnings with stock prices using rolling join
merged_data <- stock_prices %>%
  arrange(Date) %>%
  left_join(earnings %>% select(`Report Date`, Surprise), by = c("Date" = "Report Date"))

merged_data <- merged_data %>% 
  mutate(Surprise = zoo::na.locf(Surprise, na.rm = FALSE, fromLast = FALSE)) %>%
  mutate(Surprise = ifelse(is.na(Surprise), 0, Surprise))

#Smooth stock price
merged_data <- merged_data %>% 
  mutate(Price_7d_avg = zoo::rollapply(Price, width = 7, mean, fill = NA, align = "right"))

#Linear Regression Analysis
fit <- lm(Price_7d_avg ~ Surprise, data = merged_data, na.action = na.exclude)
summary_fit <- summary(fit)

#Display summary
(summary_fit)

#Plot
ggplot(merged_data, aes(x = Surprise, y = Price_7d_avg)) +
  geom_point(alpha = 0.4, color = "blue") +
  geom_smooth(method = "lm", se = TRUE, color = "red") +
  labs(title = "Effect of Earnings Surprise on NVIDIA Stock Price",
       x = "Earnings Surprise (EPS Actual - Forecast)",
       y = "7-Day Average Stock Price") +
  theme_minimal()

#Full 1,000,000-path histogram plot for better frequency representation
set.seed(42)
n_sim <- 1000000
n_days <- 365
mu_base <- 0.40
sigma <- 0.60
start_price <- 152.07

# Dummy example earnings dataset (replace with your actual data)
avg_surprise <- mean(earnings$Surprise, na.rm = TRUE)
adjustment <- ifelse(avg_surprise > 0, 0.05, -0.05)
mu <- mu_base + adjustment

dt <- 1 / 252
returns <- matrix(rnorm(n_sim * n_days,
                        mean = (mu - 0.5 * sigma^2) * dt,
                        sd = sigma * sqrt(dt)),
                  nrow = n_days, ncol = n_sim)

sim_prices <- apply(returns, 2, function(x) start_price * exp(cumsum(x)))
final_prices <- sim_prices[n_days, ]

summary_stats <- data.frame(
  Mean = mean(final_prices),
  Median = median(final_prices),
  SD = sd(final_prices),
  Min = min(final_prices),
  Max = max(final_prices),
  P5 = quantile(final_prices, 0.05),
  P95 = quantile(final_prices, 0.95)
)

print(summary_stats)

#Use base R hist to diagnose binning issue
hist(final_prices, breaks = 50)

#Use ggplot with binwidth control instead
library(ggplot2)
ggplot(data.frame(Final = final_prices), aes(x = Final)) +
  geom_histogram(binwidth = 5, fill = "skyblue", color = "white") +
  geom_vline(aes(xintercept = mean(Final)), color = "red", linetype = "dashed") +
  labs(title = "Full Monte Carlo Simulation with Earnings Influence",
       x = "Simulated Final Price (USD)",
       y = "Frequency (Number of Paths)") +
  theme_minimal()

#Parameters for Monte Carlo
set.seed(42)
n_sim <- 10000000  # 10,000,000 paths
n_days <- 126  # 6 months (approx 21 trading days/month)
mu_base <- 0.40
sigma <- 0.60
start_price <- 152.07

#Adjust drift (mu) based on average earnings surprise
avg_surprise <- mean(earnings$Surprise, na.rm = TRUE)
adjustment <- ifelse(avg_surprise > 0, 0.05, -0.05)
mu <- mu_base + adjustment

#Run Monte Carlo Simulation
dt <- 1 / 252
returns <- matrix(rnorm(n_sim * n_days,
                        mean = (mu - 0.5 * sigma^2) * dt,
                        sd = sigma * sqrt(dt)),
                  nrow = n_days, ncol = n_sim)
sim_prices <- apply(returns, 2, function(x) start_price * exp(cumsum(x)))

#Extract monthly prices (every ~21 trading days)
monthly_indices <- c(21, 42, 63, 84, 105, 126)
monthly_prices <- sim_prices[monthly_indices, ]

#Summarise monthly forecast
library(dplyr)
monthly_summary <- data.frame(
  Month = paste0("Month ", 1:6),
  Mean = apply(monthly_prices, 1, mean),
  Median = apply(monthly_prices, 1, median),
  SD = apply(monthly_prices, 1, sd),
  P5 = apply(monthly_prices, 1, function(x) quantile(x, 0.05)),
  P95 = apply(monthly_prices, 1, function(x) quantile(x, 0.95))
)

#Plot monthly evolution
library(ggplot2)
monthly_summary$Month <- factor(monthly_summary$Month, levels = paste0("Month ", 1:6))

ggplot(monthly_summary, aes(x = Month, y = Mean, group = 1)) +
  geom_line(color = "blue", size = 1.2) +
  geom_ribbon(aes(ymin = P5, ymax = P95), alpha = 0.2, fill = "lightblue") +
  geom_point(color = "blue", size = 2) +
  labs(title = "Monthly Monte Carlo Forecast (NVIDIA with Earnings Influence)",
       x = "Month", y = "Simulated Price (USD)") +
  theme_minimal()

#Print summary
print(monthly_summary)

rm(list = ls())
dev.off()
cat("\014")
################################################################################
