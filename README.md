# 13-weeks-cash-receipts-forecast

A learning project that replays a 13-week cash receipts forecast week by week, saves every forecast, measures its accuracy honestly, and tests whether learning each customer's payment habits improves it. The main comparison is repeated across 30 different synthetic datasets, not just one.

**All data is synthetic.** Real company data would be messier. Commercial treasury tools already do versions of this; this project is my attempt to understand the problem and measure which methods actually help.

## The problem

Finance teams often build 13-week cash forecasts by hand in spreadsheets and rebuild them every week. About 6 in 10 mid-market finance leaders say cash flow forecasting has been difficult to manage or scale (PYMNTS Intelligence, 2026 survey of 60 US mid-market CFOs). The slowest and least reliable part is **when customers will actually pay**. I wanted to know:

1. How wrong is a simple forecast, and where?
2. Does learning from past payments make it better, and by how much?
3. Does the answer hold up across different datasets and when customer behavior changes?
4. When the forecast misses, can the miss be explained?

## What I built

| File | What it does |
|---|---|
| `generate_invoices.py` | Creates 500 synthetic invoices (5 customers, each with a known payment habit) |
| `forecast_naive.py` | Baseline: every open invoice is paid on its due date; error from one "pretend today" |
| `weekly_loop.py` | Repeats the forecast from 20 different Mondays, saves every forecast, measures error by horizon |
| `delay_forecast.py` | Learns each customer's average payment delay, compares to the baseline, explains misses (variance bridge) |
| `stress_tests.py` | Adds a company-wide-average baseline and a "customer changes behavior" test on the original dataset |
| `multi_seed_test.py` | Repeats the method comparison across 30 generated datasets in three scenarios |

**Key rule:** on each pretend "today" the forecast only uses information available that day (invoices issued and payments received by then). No peeking at the future.

## Methods compared

| Method | Expected payment date |
|---|---|
| Naive | Due date |
| Company average | Due date + average delay across all customers |
| Customer average | Due date + this customer's average delay over all paid invoices |
| Customer recent | Due date + this customer's average delay over their last 10 paid invoices |

## Results

WAPE = total absolute error / total cash actually received (lower is better). Scored on weeks 1-4 ahead.

### Across 30 datasets

| Scenario | Naive | Company avg | Customer avg | Customer recent |
|---|---|---|---|---|
| A: same habits, different random draws | 0.501 | 0.364 | **0.272** | 0.273 |
| B: random customer habits in each dataset | 0.599 | 0.382 | **0.294** | 0.298 |
| C: one customer changes behavior mid-way | 0.574 | 0.421 | 0.315 | **0.290** |

(Mean WAPE over 30 datasets.)

- Customer average beat the company-wide average in 29/30 datasets in A and B, and 30/30 in C (typical gain about 0.09-0.11).
- Company average beat naive in 29/30 (A), 28/30 (B) and 30/30 (C).
- When customer behavior is stable, customer recent and customer average are about equal (wins split 14/16 in A, 15/15 in B).
- When one customer changes behavior (C), customer recent beat customer average in 22/30 datasets (average gain 0.025).

### Single dataset (seed 42), by forecast horizon

This was my first dataset. See "What I found" for why I stopped relying on it.

| Horizon (weeks ahead) | Naive | Learned delay |
|---|---|---|
| 1 | 1.228 | 0.204 |
| 2 | 0.290 | 0.223 |
| 3 | 0.232 | 0.214 |
| 4 | 0.226 | 0.221 |
| 5 | 0.589 | 0.367 |
| 6 | 1.000 | 0.572 |
| 7 | 1.000 | 0.755 |
| 8 | 1.000 | 0.788 |
| 9-13 | 1.000 | 1.000 |

### How fast each method learns a behavior change (single dataset)

Beta Ltd starts paying 15 days later. True delay: about 10 days before the change, about 25 after.

| As of | Customer average (all history) | Customer recent (last 10) |
|---|---|---|
| 2025-06-30 | 10.4 | 11.1 |
| 2025-07-28 | 13.7 | 26.2 |
| 2025-08-25 | 15.5 | 24.4 |
| 2025-09-22 | 16.9 | 26.8 |

### Variance bridge (example)

Forecast made on 2025-06-02, next 4 weeks, learned-delay method:

| | Amount |
|---|---|
| Forecast total | 1,228,700 |
| minus: paid later than expected | 132,000 |
| plus: paid earlier than expected | 42,600 |
| plus: invoices not yet issued | 24,300 |
| **Actual total** | **1,163,600** |
| Miss (forecast - actual) | 65,100 |

## What I found

1. **Learning each customer's delay helps consistently.** Across 30 datasets, weeks 1-4 error fell from about 0.50 (naive) and 0.36 (company-wide average) to about 0.27.
2. **My first dataset overstated the effect.** On it, per-customer learning scored 0.212 and the company-wide average scored 0.450, both slightly outside the range of the 30 datasets. Running a single dataset made the gap look about 2.5 times larger than it typically is. I corrected my own earlier conclusion after the multi-seed test.
3. **A simple company-wide average already captures a good part of the gain** over assuming everyone pays on the due date. Per-customer learning adds a smaller but repeatable improvement on top.
4. **Small samples mislead.** With 10 invoices per customer, an erratic payer's average delay was 17.7 days instead of the true 5, and another customer looked late when they were actually early.
5. **Recent-window learning adapts faster to behavior changes** and, in this data, costs almost nothing when behavior is stable.
6. **Beyond about 8 weeks, the forecast has nothing to work with.** It only knows about invoices that already exist, so error is exactly 1.0 from horizon 9 onward.
7. **Most remaining error is timing:** in the variance bridge, "paid later than expected" is the largest component.

## Limitations (honest list)

- **Synthetic data.** The data is generated from the same kind of idea the model uses (each customer has a typical delay), which favors the method. Real customers pay in batches, dispute invoices, short-pay and change behavior in messier ways.
- **Customers differ a lot in these datasets.** Even with random habits (scenario B), average delays are drawn from a wide range (-10 to +30 days). I have not tested a world where all customers behave similarly, where per-customer learning would probably help less.
- **Only five customers**, each with 100 invoices. Real companies have many customers, a few dominating, and new customers with no history.
- **The behavior-change test covers one customer and one kind of change** (a permanent +15 day shift).
- **Horizons 9-13 are not solved.** That needs a forecast of future billings.
- **No partial payments, credit notes, or unpaid invoices.**
- **The model relearns from scratch each week.** "Learning" here means its estimates update as new payments arrive, not that it stores or retrains anything.
- **The "last 10 invoices" window was chosen by me and not tuned or tested at other sizes.**
- **Possible bias in learning from paid invoices only (not measured):** very late payers may look better than they are early on.

## What I would do next

- Test scenarios where customers behave similarly, and where new customers have no history.
- Blend a customer's own average with the company average when they have few invoices.
- Add partial payments and unpaid invoices to the data.
- Forecast future billings to improve horizons 9-13.
- Measure the "only learn from paid invoices" bias.

## How to run

```
pip install pandas
python generate_invoices.py
python forecast_naive.py
python weekly_loop.py
python delay_forecast.py
python stress_tests.py
python multi_seed_test.py     # about 40 seconds
```
