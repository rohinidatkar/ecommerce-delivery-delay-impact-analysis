# E-commerce Delivery Delay Impact Analysis

> **Quantifying what late deliveries cost a marketplace, and which sellers to fix first.**
> SQL + Python business analysis that ends in a recommendation and a rupee figure.

![Seller Pareto](charts/04_seller_pareto.png)

## Business problem

BazaarBox (a fictional Indian online marketplace) has a 10.8% late-delivery rate and a flat repeat-purchase rate.
Leadership asks: **Is late delivery actually hurting the business, is it everywhere or concentrated, and what is fixing it worth?**

## TL;DR: key findings

| # | Finding | Evidence |
|---|---------|----------|
| 1 | Late delivery wrecks satisfaction | Avg review: **4.26** on time -> **2.16** when 8+ days late. 1-2 star reviews: **4.9% -> 67.7%** |
| 2 | Late first orders cut repeat purchase | Repeat rate **35.2% vs 27.9%** (gap **7.3 pp**, 95% CI 5.5-8.8, p < 0.001) |
| 3 | It's a *seller* problem, not a category or region problem | Top 10% of sellers = **55%** of late orders. Category late rates only 10.1-11.4%; state 9.9-11.9% |
| 4 | 26 chronically late sellers drive the damage | Late rate **59.9% vs 7.4%** for everyone else, yet only **6.5% of GMV** |
| 5 | Fixing them is worth money | Up to **₹2.4 lakh per 18 months** (≈ ₹1.6 lakh/yr) at 100% fix; **₹1.2 lakh** at 50% (conservative) |

Late first orders cost ≈ **218 lost repeat customers / ₹6.6 lakh (0.78% of GMV)** over the period.

## Recommendation

1. **Tier the 26 chronic sellers** (late rate ≥ 40%, ≥ 15 orders): coach -> restrict "Fast Delivery" badge and search ranking -> delist after 60 days without improvement.
2. **Show realistic delivery promises** for flagged sellers, so customers are not disappointed by a 5-day promise that takes 10.
3. **Track a seller scorecard** (late %, avg delay, review score) weekly. Success metric: platform late rate 10.8% -> under 8%.
4. Do *not* spend on category- or region-specific logistics fixes; the data shows no meaningful variation there.

See [`docs/executive_summary.md`](docs/executive_summary.md) for the one-page version for a manager.

## Charts

| | |
|---|---|
| ![](charts/02_review_by_delay.png) | ![](charts/03_repeat_by_delay.png) |
| ![](charts/01_late_rate_trend.png) | ![](charts/05_category_late.png) |
| ![](charts/06_revenue_recovery.png) | |

## Approach

1. **Generate / load data** (`src/generate_data.py`): 30k customers, 300 sellers, ~47k orders, Jan 2024 - Jun 2025.
2. **Answer 8 business questions in SQL** (`sql/01..08`), run on SQLite. Each file starts with the question it answers.
3. **Test significance** (`src/analysis.py`): chi-square test and bootstrap CI for the repeat-rate gap; Spearman correlation of delay vs review (ρ = -0.26).
4. **Quantify impact**: revenue at risk, then scenario model of remediating chronic sellers at 50 / 75 / 100% effectiveness.
5. **Recommend**, with assumptions and limitations stated openly in [`docs/methodology_and_assumptions.md`](docs/methodology_and_assumptions.md).

## SQL questions answered

| File | Business question |
|------|-------------------|
| `01_overall_kpis.sql` | Headline marketplace health |
| `02_late_rate_by_month.sql` | Getting better or worse over time? |
| `03_review_by_delay_bucket.sql` | How much does lateness hurt satisfaction? |
| `04_repeat_rate_by_first_order_delay.sql` | Do customers with a late first order come back less? (window functions + CTEs) |
| `05_seller_pareto.sql` | Is lateness concentrated in a few sellers? |
| `06_late_rate_by_category.sql` | Category exposure |
| `07_late_rate_by_state.sql` | Geography vs seller problem |
| `08_repeat_order_value.sql` | Value of a returning order (feeds the model) |

## Repo structure

```
├── README.md
├── requirements.txt
├── data/                 orders, customers, sellers, reviews (CSV)
├── sql/                  8 business-question queries
├── src/
│   ├── generate_data.py  reproducible synthetic data (seed=42)
│   └── analysis.py       runs SQL, stats, charts, impact model
├── charts/               PNG outputs
├── outputs/              query results (CSV) + findings.json
└── docs/                 executive summary + methodology
```

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py   # optional; CSVs are already included
python src/analysis.py        # regenerates charts/ and outputs/
```

## Data note (please read)

The data is **synthetic**, generated with an Olist-style schema and a fixed seed. Relationships (e.g. late delivery lowering reviews and repeat rate) were built into the simulation, so the *numbers* demonstrate the **method**, not real-world evidence. To run on real data, load the public
[Olist Brazilian E-commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into the same four tables (`orders`, `customers`, `sellers`, `reviews`); the SQL is written for that shape, and the findings should then be rewritten from the real output.

## Tools

SQL (SQLite, CTEs, window functions) · Python (pandas, SciPy, matplotlib) · Statistical testing · Scenario modelling
