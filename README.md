# 13-weeks-cash-receipts-forecast

A learning project that replays a 13-week cash receipts forecast week by week, saves every forecast, measures its accuracy honestly, and tests whether learning each customer's payment habits improves it.

**All data is synthetic.** Real company data would be messier. Commercial treasury tools already do versions of this; this project is my attempt to understand the problem and measure which methods actually help.

## The problem

Finance teams often build 13-week cash forecasts by hand in spreadsheets and rebuild them every week. The slowest and least reliable part is **when customers will actually pay**. I wanted to know:

1. How wrong is a simple forecast, and where?
2. Does learning from past payments make it better, and by how much?
3. When the forecast misses, can the miss be explained?

## What I built

| File | What it does |
|---|---|
| `generate_invoices.py` | Creates 500 synthetic invoices (5 customers, each with a known payment habit) |
| `forecast_naive.py` | Baseline: every open invoice is paid on its due date; measures error from one "pretend today" |
| `weekly_loop.py` | Repeats the forecast from 20 different Mondays, saves every forecast, measures error by horizon |
| `delay_forecast.py` | Learns each customer's average payment delay, compares to the baseline, and explains misses (variance bridge) |

**Key rule:** on each pretend "today" the forecast only uses information available that day (invoices issued and payments received by then). No peeking at the future.

## Results

WAPE = total absolute error / total cash actually received (lower is better). Horizon 1 = the current week.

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

**Pooled WAPE, weeks 1-4:** naive 0.495, learned delay 0.216.

### Variance bridge (example)

For the forecast made on 2025-06-02, covering the next 4 weeks, with the learned-delay method:

| | Amount |
|---|---|
| Forecast total | 1,228,700 |
| minus: paid later than expected | 132,000 |
| plus: paid earlier than expected | 42,600 |
| plus: invoices not yet issued | 24,300 |
| **Actual total** | **1,163,600** |
| Miss (forecast - actual) | 65,100 |

## What I found

> *Rewrite each point in your own words. Delete any you cannot explain.*

1. **Learning customer delays helps most in the first week.** Horizon-1 error fell from 1.228 to 0.204. The naive method treated all overdue invoices as arriving immediately, which badly over-forecast week 1.
2. **Small samples mislead.** With 10 invoices per customer, an erratic payer's average delay was 17.7 days instead of the true 5, and another customer's looked late when they were actually early. With 100 invoices per customer, the learned averages matched the true habits.
3. **Beyond about 8 weeks, the forecast has nothing to work with.** It only knows about invoices that already exist, so cash from future invoices is invisible, and error is exactly 1.0 from horizon 9 onward.
4. **Most remaining error is timing.** In the variance bridge, "paid later than expected" is the largest component, especially for unpredictable customers.

## Limitations (honest list)

- **Synthetic data, one random seed.** Results may not generalize to a real business.
- **Horizons 9-13 are not solved.** That needs a forecast of future billings, which this project does not attempt.
- **The model relearns from scratch each week.** It does not store or retrain anything, so "self-improving" is only true in the sense that its estimates update as new payments arrive.
- **Possible bias in the learning method (not yet measured):** it only learns from invoices already paid, so very late payers may look better than they are early on.
- **Customers have a fixed habit in the data.** Real customers change behavior, pay in batches, dispute invoices and short-pay.
- **20 forecast dates only**, so week-to-week differences in accuracy are noisy.

## What I would do next

- Measure the "only learn from paid invoices" bias and test a fix.
- Blend a customer's own average with the overall average when they have few invoices.
- Forecast future billings to improve horizons 9-13.
- Test on messier data: partial payments, disputes, customers whose habits change.

## How to run

```
pip install pandas
python generate_invoices.py
python forecast_naive.py
python weekly_loop.py
python delay_forecast.py
```
