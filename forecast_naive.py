"""
Milestone 2: weekly receipts, a naive forecast, and our first error number.

The idea: pretend "today" is a past date (AS_OF). Using ONLY what we would
have known on that date, forecast the next 13 weeks of cash receipts.
Then compare to what actually happened.

Naive forecast = "every open invoice will be paid on its due date."

Run:  python forecast_naive.py     (invoices.csv must be in the same folder)
"""

import pandas as pd
def make_naive_forecast(df, as_of):
    open_invoices = df[(df["issue_date"] <= as_of) & (df["paid_date"] > as_of)].copy()
    open_invoices["expected_date"] = open_invoices["due_date"].clip(lower=as_of)
    open_invoices["expected_week"] = open_invoices["expected_date"].dt.to_period("W").dt.start_time
    forecast_weekly = open_invoices.groupby("expected_week")["amount"].sum()
    return forecast_weekly
# ---------------------------------------------------------------
# SETTINGS
# ---------------------------------------------------------------
AS_OF = pd.Timestamp("2025-06-02")   # our pretend "today" (a Monday)
HORIZON_WEEKS = 13


# ---------------------------------------------------------------
# STEP 1: Load the data
# ---------------------------------------------------------------
# parse_dates tells pandas these columns are dates, not plain text.
df = pd.read_csv("invoices.csv", parse_dates=["issue_date", "due_date", "paid_date"])


# ---------------------------------------------------------------
# STEP 2: Actual weekly receipts (the truth we will compare against)
# ---------------------------------------------------------------
# This line gives each payment a "week" label = the Monday of its week.
# (We give you this one: it is a pandas trick that is hard to guess.)
df["paid_week"] = df["paid_date"].dt.to_period("W").dt.start_time

# TODO 1: add up the invoice amounts for each paid_week.
# Hint: df.groupby("paid_week")["amount"].sum()
actual_weekly = df.groupby("paid_week")["amount"].sum()

print("Actual weekly receipts (first 5 weeks):")
print(actual_weekly.head())
print()


forecast_weekly = make_naive_forecast(df, AS_OF)

# ---------------------------------------------------------------
# STEP 5: Put forecast and actual side by side for the 13 weeks
# ---------------------------------------------------------------
# These lines are given. Read them and make sure you can explain them:
#  - date_range builds the list of 13 Monday dates starting at AS_OF
#  - reindex lines both series up on those 13 weeks and puts 0 where a week is missing
weeks = pd.date_range(start=AS_OF, periods=HORIZON_WEEKS, freq="7D")

comparison = pd.DataFrame({
    "week_start": weeks,
    "forecast": forecast_weekly.reindex(weeks, fill_value=0).values,
    "actual": actual_weekly.reindex(weeks, fill_value=0).values,
})
comparison["error"] = comparison["forecast"] - comparison["actual"]   # positive = forecast too high

print(comparison)
print()


# ---------------------------------------------------------------
# STEP 6: Measure the error with ONE number
# ---------------------------------------------------------------
# WAPE = (sum of the absolute errors) / (sum of actual receipts)
# Example: 0.30 means "we were off by about 30% of the cash that really came in".
#
# TODO 5: calculate WAPE for the first 4 weeks only.
# Hint: first4 = comparison.head(4)
#       first4["error"].abs().sum() / first4["actual"].sum()
wape_4 = comparison.head(4)["error"].abs().sum() / comparison.head(4)["actual"].sum()

# TODO 6: calculate WAPE for all 13 weeks (same idea, using the full table).
wape_13 = comparison["error"].abs().sum() / comparison["actual"].sum()

print("WAPE, weeks 1-4: ", round(wape_4, 3))
print("WAPE, weeks 1-13:", round(wape_13, 3))

# TODO 7 (bonus): calculate BIAS for weeks 1-4:  first4["error"].sum() / first4["actual"].sum()
# (no .abs() this time). Positive = the forecast is too high on average,
# negative = too low.
bias_4 = comparison.head(4)["error"].sum() / comparison.head(4)["actual"].sum()
print("BIAS, weeks 1-4: ", round(bias_4, 3))

