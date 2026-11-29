"""
Milestone 3: the weekly loop.

Instead of forecasting from ONE pretend "today", we forecast from 20 different
Mondays. For every forecast we SAVE it (a "snapshot"), then compare it to what
actually happened. This gives us a table of forecast-vs-actual, which lets us ask:
  - How accurate is a forecast 1 week ahead vs 8 weeks ahead?
  - Is accuracy stable over time or does it jump around?

Run:  python weekly_loop.py     (invoices.csv must be in the same folder)
"""

import pandas as pd

# ---------------------------------------------------------------
# SETTINGS
# ---------------------------------------------------------------
FIRST_AS_OF = pd.Timestamp("2025-04-07")   # first pretend "today" (a Monday)
NUM_WEEKS = 20                             # how many Mondays we forecast from
HORIZON_WEEKS = 13


# ---------------------------------------------------------------
# STEP 1: Load data and compute the actual weekly receipts (same as before)
# ---------------------------------------------------------------
df = pd.read_csv("invoices.csv", parse_dates=["issue_date", "due_date", "paid_date"])
df["paid_week"] = df["paid_date"].dt.to_period("W").dt.start_time
actual_weekly = df.groupby("paid_week")["amount"].sum()


# ---------------------------------------------------------------
# STEP 2: Paste your make_naive_forecast function here
# ---------------------------------------------------------------
# Copy it from forecast_naive.py. It takes (df, as_of) and returns forecast_weekly.
#
# def make_naive_forecast(df, as_of):
#     ...
def make_naive_forecast(df, as_of):
    open_invoices = df[(df["issue_date"] <= as_of) & (df["paid_date"] > as_of)].copy()
    open_invoices["expected_date"] = open_invoices["due_date"].clip(lower=as_of)
    open_invoices["expected_week"] = open_invoices["expected_date"].dt.to_period("W").dt.start_time
    forecast_weekly = open_invoices.groupby("expected_week")["amount"].sum()
    return forecast_weekly

# ---------------------------------------------------------------
# STEP 3: The loop -- one forecast per Monday, saved as snapshots
# ---------------------------------------------------------------
# date_range builds the list of 20 Mondays, one week apart.
as_of_dates = pd.date_range(start=FIRST_AS_OF, periods=NUM_WEEKS, freq="7D")

forecast_log = []   # we will add one dictionary per (as_of date, target week)

for as_of in as_of_dates:

    # TODO 1: call your function to get the forecast made on this as_of date.
    forecast_weekly = make_naive_forecast(df, as_of)

    # Now go through each of the 13 weeks that forecast covers.
    # horizon 1 = the week starting on as_of, horizon 2 = the next week, etc.
    for horizon in range(1, HORIZON_WEEKS + 1):

        # the Monday of the week we are looking at
        target_week = as_of + pd.Timedelta(weeks=horizon - 1)

        # TODO 2: what did the forecast predict for target_week?
        # Hint: forecast_weekly.get(target_week, 0)
        #       (.get(key, 0) returns 0 if that week is missing)
        forecast_amount = forecast_weekly.get(target_week, 0)
        

        # TODO 3: what actually arrived in target_week?
        # Hint: same idea, but with actual_weekly
        actual_amount = actual_weekly.get(target_week, 0)

        forecast_log.append({
            "as_of": as_of,
            "target_week": target_week,
            "horizon": horizon,
            "forecast": forecast_amount,
            "actual": actual_amount,
        })


# ---------------------------------------------------------------
# STEP 4: Turn the saved snapshots into a table
# ---------------------------------------------------------------
log = pd.DataFrame(forecast_log)
log["error"] = log["forecast"] - log["actual"]      # positive = forecast too high
log["abs_error"] = log["error"].abs()

log.to_csv("forecast_log.csv", index=False)
print("Rows in log:", len(log))       # you should get 20 x 13 = 260
print(log.head(15))
print()


# ---------------------------------------------------------------
# STEP 5: How does accuracy depend on how far ahead we forecast?
# ---------------------------------------------------------------
# TODO 4: WAPE for each horizon (1 to 13).
# Hint: step by step
#   sums = log.groupby("horizon")[["abs_error", "actual"]].sum()
#   wape_by_horizon = sums["abs_error"] / sums["actual"]
wape_by_horizon = log.groupby("horizon")[["abs_error", "actual"]].sum()
wape_by_horizon = wape_by_horizon["abs_error"] / wape_by_horizon["actual"]
print("WAPE by horizon:")
print(wape_by_horizon.round(3))
print()


# ---------------------------------------------------------------
# STEP 6: Is accuracy stable over time? (weeks 1-4 only)
# ---------------------------------------------------------------
# TODO 5: for each as_of date, calculate WAPE using only horizons 1 to 4.
# Hint: first keep the rows you want:   short = log[log["horizon"] <= 4]
#       then group by "as_of" and do the same abs_error / actual calculation.
short = log[log["horizon"] <= 4]

sums = short.groupby("as_of")[["abs_error", "actual"]].sum()
wape_by_as_of = sums["abs_error"] / sums["actual"]

print("WAPE (weeks 1-4) by as_of date:")
print(wape_by_as_of.round(3))

# TODO 6 (bonus): BIAS by horizon. Same as TODO 4, but use "error" instead of
# "abs_error". Which horizons are forecast too HIGH (positive)? Too LOW (negative)?
bias_by_horizon = log.groupby("horizon")[["error", "actual"]].sum()
bias_by_horizon = bias_by_horizon["error"] / bias_by_horizon["actual"]
print("BIAS by horizon:")
print(bias_by_horizon.round(3)) 