"""
Milestone 1: generate a small synthetic dataset of invoices and payments.

Goal: each customer has a built-in payment habit (their "true" behavior).
Later, our forecast will try to discover these habits from the data.
Because WE create the habits, we can check if the forecast gets them right.

Run:  python generate_invoices.py
"""

import random
from datetime import date, timedelta

import pandas as pd

random.seed(42)  # makes the "random" numbers repeatable, so your results match every run


# ---------------------------------------------------------------
# STEP 1: Define customers and their payment habits
# ---------------------------------------------------------------
# avg_delay = typical days LATE versus the due date (0 = pays on time, negative = early)
# spread    = how much the delay varies from invoice to invoice (bigger = less predictable)
customers = {
    "Acme Corp":  {"avg_delay": 0,  "spread": 2},    # reliable, pays on time
    "Beta Ltd":   {"avg_delay": 10, "spread": 3},    # consistently ~10 days late
    "Gamma Inc":  {"avg_delay": 25, "spread": 5},    # very slow payer
    "Delta GmbH": {"avg_delay": 5,  "spread": 15},   # erratic: average is fine, but unpredictable
    "Tyson Corp": {"avg_delay": -5,  "spread": 10},   # early payer, but sometimes late
    # TODO 1: add a fifth customer with a habit of your own choosing.
    # Hint: copy one line above, change the name and the two numbers.
}

PAYMENT_TERMS_DAYS = 30            # invoices are due 30 days after they are issued
START_DATE = date(2025, 1, 6)      # first possible invoice date
INVOICES_PER_CUSTOMER = 100


# ---------------------------------------------------------------
# STEP 2: Create the invoices
# ---------------------------------------------------------------
invoices = []      # we will collect one dictionary per invoice in this list
invoice_id = 1

for name, habit in customers.items():
    for i in range(INVOICES_PER_CUSTOMER):

        # TODO 2: pick a random issue date between START_DATE and 300 days later.
        # Hint: START_DATE + timedelta(days=random.randint(0, 300))
        issue_date = START_DATE + timedelta(days=random.randint(0, 300))

        due_date = issue_date + timedelta(days=PAYMENT_TERMS_DAYS)

        # a random invoice amount, rounded to the nearest hundred
        amount = round(random.uniform(5000, 50000), -2)

        # TODO 3: work out how many days late this invoice is paid.
        # Hint: random.gauss(mean, spread) gives a random number centered on the mean.
        # Use habit["avg_delay"] and habit["spread"], then wrap it in int(round(...))
        # so you get whole days.
        delay_days = int(round(random.gauss(habit["avg_delay"], habit["spread"])))

        # TODO 4: work out the date the customer actually paid.
        # Hint: it is the due date plus the delay (use timedelta like above).
        paid_date = due_date + timedelta(days=delay_days)

        invoices.append({
            "invoice_id": invoice_id,
            "customer": name,
            "issue_date": issue_date,
            "due_date": due_date,
            "amount": amount,
            "delay_days": delay_days,
            "paid_date": paid_date,
        })
        invoice_id += 1


# ---------------------------------------------------------------
# STEP 3: Turn the list into a table (a pandas DataFrame) and save it
# ---------------------------------------------------------------
df = pd.DataFrame(invoices)

print("First 5 rows:")
print(df.head())
print()
print("Total invoices:", len(df))

df.to_csv("invoices.csv", index=False)
print("Saved invoices.csv")


# ---------------------------------------------------------------
# STEP 4: Sanity check -- did the generator do what we intended?
# ---------------------------------------------------------------
# TODO 5: print the AVERAGE delay_days for each customer.
# Hint: df.groupby("customer")["delay_days"].mean()
# Expectation: each average should be close to that customer's avg_delay
# (not exact -- with only 10 invoices there is random noise).
df.groupby("customer")["delay_days"].mean()
print(df.groupby("customer")["delay_days"].mean())

# TODO 6 (bonus): also print the standard deviation per customer
# (hint: .std() instead of .mean()). Is Delta GmbH the most spread out?
df.groupby("customer")["delay_days"].std()
print(df.groupby("customer")["delay_days"].std())
