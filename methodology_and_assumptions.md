# Methodology, Assumptions and Limitations

## Definitions
- **Late order:** `delay_days > 0`, where delay = actual delivery days beyond the promised window.
- **Delivered orders only** are analysed (cancelled orders, 1.5%, excluded).
- **Repeat customer:** a customer with at least one further delivered order after their first.
- **Chronic seller:** ≥ 15 orders and late rate ≥ 40%.

## Cohort design for repeat-rate analysis
First orders placed on or before **2025-03-31**, so every customer has at least 90 days to return before the data ends. This avoids right-censoring bias.

## Statistical tests
- Chi-square test of independence: first order late (yes/no) vs returned (yes/no); p < 0.001.
- Bootstrap (500 resamples) 95% CI for the repeat-rate gap: 5.5-8.8 pp.
- Spearman rank correlation, delay days vs review score: ρ = -0.26.

## Revenue-at-risk model
`lost customers = late first-order customers × repeat-rate gap`
`lost revenue = lost customers × repeat orders per returning customer × average repeat order value`
Inputs: 3,000 × 7.3 pp ≈ 218 customers; 1.68 orders per returner; ₹1,795 per order.

## Seller remediation scenario
Chronic sellers' late rate is lowered to the rate of all other sellers (7.4%) at 50 / 75 / 100% effectiveness.
- Revenue gain applies the repeat-rate gap to prevented late **first orders only** (conservative).
- Support-cost saving applies to **all** prevented late orders.

| Assumption | Value | Source |
|---|---|---|
| Share of late orders that raise a "where is my order" ticket | 40% | Assumed, editable in `src/analysis.py` |
| Cost per ticket | ₹60 | Assumed |

## Limitations
1. Observational data: customers with late first orders may differ in other ways; a seller pilot or A/B test would confirm causality.
2. Repeat behaviour is measured over a short window; the long-run value of retained customers is not counted, so impact is understated.
3. Cost of running the seller programme is not included.
4. Data is synthetic: effect sizes were set by the simulation and should not be quoted as real-world benchmarks.

## Next steps
- Run on the real Olist dataset and compare the pattern.
- Pilot remediation on 10 chronic sellers; measure change in late rate and repeat rate.
- Add a survival model (time-to-next-order) instead of a fixed 90-day window.
