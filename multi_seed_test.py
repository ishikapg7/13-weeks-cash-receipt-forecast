"""
Multi-seed test: does the ranking of forecasting methods hold across many datasets?

Instead of one synthetic dataset, we generate NUM_SEEDS different ones, run all
four methods on each, and look at the SPREAD of results (not just one number).

Three scenarios:
  A  same customer habits as before, different random draws
  B  customer habits are ALSO random in each dataset (so customers can be similar
     or very different) -- this removes "I built the data to suit my model"
  C  same as A, but one customer (Beta) changes behavior mid-way

Run:  python multi_seed_test.py      (needs pandas; takes about a minute)
"""

import random
from datetime import date, timedelta

import pandas as pd

# ---------------------------------------------------------------
# SETTINGS
# ---------------------------------------------------------------
NUM_SEEDS = 30
INVOICES_PER_CUSTOMER = 100
PAYMENT_TERMS_DAYS = 30
DATA_START = date(2025, 1, 6)

FIRST_AS_OF = pd.Timestamp("2025-04-07")
NUM_WEEKS = 26
MAX_HORIZON = 4          # we score weeks 1-4 pooled
RECENT_N = 10

# Fixed habits for scenarios A and C: name -> (average days late, spread)
FIXED_HABITS = {
    "Acme Corp": (0, 2),
    "Beta Ltd": (10, 3),
    "Gamma Inc": (25, 5),
    "Delta GmbH": (5, 15),
    "Tyson Corp": (-5, 10),
}

# Behavior change for scenario C
DRIFT_CUSTOMER = "Beta Ltd"
DRIFT_FROM = pd.Timestamp("2025-05-05")
DRIFT_EXTRA_DAYS = 15

METHODS = ["naive", "company_avg", "customer_avg", "customer_recent"]


# ---------------------------------------------------------------
# DATA GENERATION (one dataset per seed)
# ---------------------------------------------------------------
def generate_data(seed, random_habits):
    rng = random.Random(seed)       # its own random generator, so seeds don't interfere

    if random_habits:
        # each customer gets a random average delay (-10 to +30 days) and spread (2 to 15)
        habits = {name: (rng.uniform(-10, 30), rng.uniform(2, 15)) for name in FIXED_HABITS}
    else:
        habits = FIXED_HABITS

    rows = []
    for name, (avg_delay, spread) in habits.items():
        for _ in range(INVOICES_PER_CUSTOMER):
            issue = DATA_START + timedelta(days=rng.randint(0, 300))
            due = issue + timedelta(days=PAYMENT_TERMS_DAYS)
            amount = round(rng.uniform(5000, 50000), -2)
            delay = int(round(rng.gauss(avg_delay, spread)))
            rows.append({
                "customer": name, "issue_date": issue, "due_date": due,
                "amount": amount, "delay_days": delay,
                "paid_date": due + timedelta(days=delay),
            })
    df = pd.DataFrame(rows)
    for col in ["issue_date", "due_date", "paid_date"]:
        df[col] = pd.to_datetime(df[col])
    return df


def add_drift(df):
    d = df.copy()
    affected = (d["customer"] == DRIFT_CUSTOMER) & (d["issue_date"] >= DRIFT_FROM)
    d.loc[affected, "delay_days"] += DRIFT_EXTRA_DAYS
    d.loc[affected, "paid_date"] += pd.Timedelta(days=DRIFT_EXTRA_DAYS)
    return d


# ---------------------------------------------------------------
# FORECAST + EVALUATION (same logic as stress_tests.py)
# ---------------------------------------------------------------
def make_forecast(df, as_of, method):
    open_inv = df[(df["issue_date"] <= as_of) & (df["paid_date"] > as_of)].copy()
    history = df[df["paid_date"] <= as_of]
    overall_delay = history["delay_days"].mean() if len(history) > 0 else 0

    if method == "naive":
        open_inv["delay"] = 0
    elif method == "company_avg":
        open_inv["delay"] = overall_delay
    elif method == "customer_avg":
        d = history.groupby("customer")["delay_days"].mean()
        open_inv["delay"] = open_inv["customer"].map(d).fillna(overall_delay)
    else:  # customer_recent
        recent = history.sort_values("paid_date").groupby("customer").tail(RECENT_N)
        d = recent.groupby("customer")["delay_days"].mean()
        open_inv["delay"] = open_inv["customer"].map(d).fillna(overall_delay)

    open_inv["expected_date"] = open_inv["due_date"] + pd.to_timedelta(open_inv["delay"].round(), unit="D")
    open_inv["expected_date"] = open_inv["expected_date"].clip(lower=as_of)
    open_inv["expected_week"] = open_inv["expected_date"].dt.to_period("W").dt.start_time
    return open_inv.groupby("expected_week")["amount"].sum()


def wape_weeks_1_to_4(df, method):
    paid_week = df["paid_date"].dt.to_period("W").dt.start_time
    actual_weekly = df.groupby(paid_week)["amount"].sum()

    abs_err, actual_sum = 0.0, 0.0
    for as_of in pd.date_range(start=FIRST_AS_OF, periods=NUM_WEEKS, freq="7D"):
        forecast_weekly = make_forecast(df, as_of, method)
        for horizon in range(1, MAX_HORIZON + 1):
            week = as_of + pd.Timedelta(weeks=horizon - 1)
            f = forecast_weekly.get(week, 0)
            a = actual_weekly.get(week, 0)
            abs_err += abs(f - a)
            actual_sum += a
    return abs_err / actual_sum


# ---------------------------------------------------------------
# RUN A SCENARIO ACROSS MANY SEEDS
# ---------------------------------------------------------------
def run_scenario(title, random_habits, drift):
    results = []
    for seed in range(NUM_SEEDS):
        df = generate_data(seed, random_habits)
        if drift:
            df = add_drift(df)
        results.append({m: wape_weeks_1_to_4(df, m) for m in METHODS})
    res = pd.DataFrame(results)      # one row per dataset, one column per method

    print("=" * 66)
    print(title)
    print("=" * 66)

    summary = pd.DataFrame({
        "mean": res.mean(), "std": res.std(), "min": res.min(), "max": res.max(),
        "wins": res.idxmin(axis=1).value_counts().reindex(METHODS).fillna(0).astype(int),
    }).round(3)
    print(f"WAPE for weeks 1-4 across {NUM_SEEDS} datasets (lower is better)")
    print("'wins' = number of datasets where that method was the best")
    print(summary)
    print()

    # Head-to-head comparisons on the SAME datasets
    def versus(a, b):
        better = int((res[a] < res[b]).sum())
        diff = (res[b] - res[a]).mean()
        print(f"  {a} beat {b} in {better}/{NUM_SEEDS} datasets (average WAPE gain: {diff:+.3f})")

    print("Head to head:")
    versus("company_avg", "naive")
    versus("customer_avg", "company_avg")
    versus("customer_recent", "customer_avg")
    print()
    return res


res_a = run_scenario("SCENARIO A: fixed habits, different random draws", random_habits=False, drift=False)
res_b = run_scenario("SCENARIO B: random customer habits in every dataset", random_habits=True, drift=False)
res_c = run_scenario("SCENARIO C: fixed habits + Beta changes behavior mid-way", random_habits=False, drift=True)

pd.concat({"A": res_a, "B": res_b, "C": res_c}, names=["scenario", "seed"]).to_csv("multi_seed_results.csv")
print("Saved per-dataset results to multi_seed_results.csv")
