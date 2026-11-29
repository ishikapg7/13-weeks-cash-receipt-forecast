"""
Milestone 4: learn each customer's payment habit from history.

Instead of assuming "everyone pays on the due date" (naive), we ask:
   "How late has THIS customer paid so far?"
and use that average delay to predict when their open invoices will be paid.

CRUCIAL RULE: on each pretend "today" (as_of) we may only learn from invoices
that were ALREADY PAID by that date. Using later payments would be cheating.

Run:  python delay_forecast.py     (invoices.csv must be in the same folder)
"""

import pandas as pd

# ---------------------------------------------------------------
# SETTINGS
# ---------------------------------------------------------------
FIRST_AS_OF = pd.Timestamp("2025-04-07")
NUM_WEEKS = 20
HORIZON_WEEKS = 13

# ---------------------------------------------------------------
# STEP 1: Load data (same as before)
# ---------------------------------------------------------------
df = pd.read_csv("invoices.csv", parse_dates=["issue_date", "due_date", "paid_date"])
df["paid_week"] = df["paid_date"].dt.to_period("W").dt.start_time
actual_weekly = df.groupby("paid_week")["amount"].sum()


# ---------------------------------------------------------------
# STEP 2: Paste your make_naive_forecast function here (from weekly_loop.py)
# ---------------------------------------------------------------
# def make_naive_forecast(df, as_of):
#     ...
def make_naive_forecast(df, as_of):
    open_invoices = df[(df["issue_date"] <= as_of) & (df["paid_date"] > as_of)].copy()
    open_invoices["expected_date"] = open_invoices["due_date"].clip(lower=as_of)
    open_invoices["expected_week"] = open_invoices["expected_date"].dt.to_period("W").dt.start_time
    forecast_weekly = open_invoices.groupby("expected_week")["amount"].sum()
    return forecast_weekly

# ---------------------------------------------------------------
# STEP 3: The NEW forecast -- uses each customer's learned delay
# ---------------------------------------------------------------
def make_delay_forecast(df, as_of):

    # TODO 1: the history we are allowed to learn from = invoices already paid
    # on or before as_of.
    # Hint: df[df["paid_date"] <= as_of]
    history = df[df["paid_date"] <= as_of]

    # TODO 2: each customer's AVERAGE delay_days in that history.
    # Hint: history.groupby("customer")["delay_days"].mean()
    # (the result is a Series: customer name -> average delay)
    delay_by_customer = history.groupby("customer")["delay_days"].mean()

    # Fallback for a customer with no paid invoices yet: use the average delay
    # across ALL customers (or 0 if nothing has been paid at all).
    # (Given -- read it and make sure you understand it.)
    if len(history) > 0:
        overall_delay = history["delay_days"].mean()
    else:
        overall_delay = 0

    # The open invoices: copy this line from your naive function
    # (issued on or before as_of, not yet paid on as_of; end with .copy())
    open_invoices = df[(df["issue_date"] <= as_of) & (df["paid_date"] > as_of)].copy()

    # TODO 3: give every open invoice its customer's learned delay.
    # Hint: open_invoices["customer"].map(delay_by_customer).fillna(overall_delay)
    #   .map() looks up each customer's name in delay_by_customer.
    #   .fillna() fills in the fallback where a customer wasn't found.
    open_invoices["customer_delay"] = open_invoices["customer"].map(delay_by_customer).fillna(overall_delay)

    # TODO 4: expected payment date = due_date + that customer's delay.
    # Hint: open_invoices["due_date"] + pd.to_timedelta(open_invoices["customer_delay"].round(), unit="D")
    open_invoices["expected_date"] = open_invoices["due_date"] + pd.to_timedelta(open_invoices["customer_delay"].round(), unit="D")

    # Never expect a payment in the past: push anything earlier than as_of to as_of.
    open_invoices["expected_date"] = open_invoices["expected_date"].clip(lower=as_of)

    open_invoices["expected_week"] = open_invoices["expected_date"].dt.to_period("W").dt.start_time
    return open_invoices.groupby("expected_week")["amount"].sum()


# ---------------------------------------------------------------
# STEP 4: A reusable loop (GIVEN -- read it, it is the Milestone 3 loop in a function)
# ---------------------------------------------------------------
# It takes a forecast FUNCTION as input, so we can run the same loop
# for the naive method and the new method and compare them fairly.
def run_loop(forecast_function):
    rows = []
    for as_of in pd.date_range(start=FIRST_AS_OF, periods=NUM_WEEKS, freq="7D"):
        forecast_weekly = forecast_function(df, as_of)
        for horizon in range(1, HORIZON_WEEKS + 1):
            target_week = as_of + pd.Timedelta(weeks=horizon - 1)
            rows.append({
                "as_of": as_of,
                "horizon": horizon,
                "forecast": forecast_weekly.get(target_week, 0),
                "actual": actual_weekly.get(target_week, 0),
            })
    log = pd.DataFrame(rows)
    log["error"] = log["forecast"] - log["actual"]
    log["abs_error"] = log["error"].abs()
    return log


log_naive = run_loop(make_naive_forecast)
log_delay = run_loop(make_delay_forecast)


# ---------------------------------------------------------------
# STEP 5: Compare the two methods, horizon by horizon
# ---------------------------------------------------------------
# TODO 5: WAPE by horizon for each log (same pattern as Milestone 3):
#   sums = log_naive.groupby("horizon")[["abs_error", "actual"]].sum()
#   wape_naive = sums["abs_error"] / sums["actual"]
# Then do the same for log_delay.
wape_naive = log_naive.groupby("horizon")[["abs_error", "actual"]].sum()
wape_delay = log_delay.groupby("horizon")[["abs_error", "actual"]].sum()
wape_naive = wape_naive["abs_error"] / wape_naive["actual"]
wape_delay = wape_delay["abs_error"] / wape_delay["actual"]

comparison = pd.DataFrame({"naive": wape_naive, "learned_delay": wape_delay})
print(comparison.round(3))
print()

# TODO 6: pooled WAPE for horizons 1-4, for BOTH methods (one number each).
def explain_variance(df, as_of, weeks=4):
    end = as_of + pd.Timedelta(weeks=weeks)

    # same learned-delay logic as make_delay_forecast
    history = df[df["paid_date"] <= as_of]
    delay_by_customer = history.groupby("customer")["delay_days"].mean()
    overall_delay = history["delay_days"].mean() if len(history) > 0 else 0

    open_invoices = df[(df["issue_date"] <= as_of) & (df["paid_date"] > as_of)].copy()
    open_invoices["customer_delay"] = open_invoices["customer"].map(delay_by_customer).fillna(overall_delay)
    open_invoices["expected_date"] = open_invoices["due_date"] + pd.to_timedelta(open_invoices["customer_delay"].round(), unit="D")
    open_invoices["expected_date"] = open_invoices["expected_date"].clip(lower=as_of)

    # Was each invoice EXPECTED inside the window? Was it actually PAID inside it?
    expected_in_window = (open_invoices["expected_date"] >= as_of) & (open_invoices["expected_date"] < end)
    paid_in_window = (open_invoices["paid_date"] >= as_of) & (open_invoices["paid_date"] < end)

    on_track = open_invoices.loc[expected_in_window & paid_in_window, "amount"].sum()
    late = open_invoices.loc[expected_in_window & ~paid_in_window, "amount"].sum()
    early = open_invoices.loc[~expected_in_window & paid_in_window, "amount"].sum()
    new = df.loc[(df["issue_date"] > as_of) & (df["paid_date"] >= as_of) & (df["paid_date"] < end), "amount"].sum()

    forecast_total = on_track + late
    actual_total = on_track + early + new

    print("Variance bridge for forecast made on", as_of.date(), "(next", weeks, "weeks)")
    print("  Forecast total:                   ", round(forecast_total))
    print("  minus paid LATER than expected:   ", round(late))
    print("  plus paid EARLIER than expected:  ", round(early))
    print("  plus invoices not yet issued:     ", round(new))
    print("  Actual total:                     ", round(actual_total))
    print("  Miss (forecast - actual):         ", round(forecast_total - actual_total))
    print()


explain_variance(df, pd.Timestamp("2025-06-02"))
explain_variance(df, pd.Timestamp("2025-06-30"))