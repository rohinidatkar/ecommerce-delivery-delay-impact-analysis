"""Run the SQL analysis, build charts, and quantify revenue impact of late deliveries."""
import json, sqlite3
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
DATA, SQL, CH, OUT = ROOT/"data", ROOT/"sql", ROOT/"charts", ROOT/"outputs"
for d in (CH, OUT): d.mkdir(exist_ok=True)

plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "font.size": 10, "axes.titleweight": "bold"})
BLUE, RED, GREY, GREEN = "#2f5d8a", "#c0392b", "#9aa5b1", "#2e8b57"

# ---- 1. load CSVs into SQLite and run every .sql file
con = sqlite3.connect(":memory:")
for t in ["orders", "customers", "sellers", "reviews"]:
    pd.read_csv(DATA/f"{t}.csv").to_sql(t, con, index=False)
res = {}
for f in sorted(SQL.glob("*.sql")):
    res[f.stem] = pd.read_sql(f.read_text(), con)
    res[f.stem].to_csv(OUT/f"{f.stem}.csv", index=False)

kpi = res["01_overall_kpis"].iloc[0]
months, bucket_r, bucket_rep = res["02_late_rate_by_month"], res["03_review_by_delay_bucket"], res["04_repeat_rate_by_first_order_delay"]
pareto, cat, state, rv = res["05_seller_pareto"], res["06_late_rate_by_category"], res["07_late_rate_by_state"], res["08_repeat_order_value"].iloc[0]

# ---- 2. charts
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(months.month, months.late_pct, marker="o", color=RED)
ax.set_title("Late-delivery rate by month"); ax.set_ylabel("% of orders delivered late"); ax.tick_params(axis="x", rotation=60)
ax.set_ylim(0, months.late_pct.max() * 1.3); fig.tight_layout(); fig.savefig(CH/"01_late_rate_trend.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
b = ax.bar(bucket_r.delay_bucket.str[3:], bucket_r.avg_review, color=[GREEN, "#e1b12c", "#e67e22", RED])
ax.bar_label(b, fmt="%.2f"); ax.set_ylim(0, 5); ax.set_ylabel("Average review score (1-5)")
ax.set_title("Late delivery sharply lowers review scores"); fig.tight_layout(); fig.savefig(CH/"02_review_by_delay.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
b = ax.bar(bucket_rep.first_order_bucket.str[3:], bucket_rep.repeat_rate_pct, color=[GREEN, "#e1b12c", "#e67e22", RED])
ax.bar_label(b, fmt="%.1f%%"); ax.set_ylabel("% of customers who ordered again")
ax.set_title("Repeat purchase rate by first-order delivery experience"); fig.tight_layout(); fig.savefig(CH/"03_repeat_by_delay.png"); plt.close(fig)

pareto = pareto.reset_index(drop=True)
pareto["seller_rank_pct"] = 100 * (pareto.index + 1) / len(pareto)
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(pareto.seller_rank_pct, pareto.cumulative_share_of_late_orders_pct, color=BLUE, lw=2)
ax.plot([0, 100], [0, 100], "--", color=GREY, label="Even spread")
ax.axvline(10, color=RED, ls=":"); top10 = float(np.interp(10, pareto.seller_rank_pct, pareto.cumulative_share_of_late_orders_pct))
ax.annotate(f"Top 10% of sellers\n= {top10:.0f}% of late orders", (10, top10), (28, top10 - 22), arrowprops=dict(arrowstyle="->"))
ax.set_xlabel("% of sellers (ranked by late orders)"); ax.set_ylabel("Cumulative % of late orders")
ax.set_title("Late deliveries are concentrated in a few sellers"); ax.legend(loc="lower right")
fig.tight_layout(); fig.savefig(CH/"04_seller_pareto.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
c = cat.sort_values("late_pct"); ax.barh(c.category, c.late_pct, color=BLUE)
ax.set_xlabel("% late"); ax.set_title("Late rate by category (small spread => not a category problem)")
fig.tight_layout(); fig.savefig(CH/"05_category_late.png"); plt.close(fig)

# ---- 3. statistics on the first-order cohort
orders = pd.read_csv(DATA/"orders.csv"); orders = orders[orders.order_status == "delivered"]
orders = orders.sort_values("purchase_ts"); orders["rn"] = orders.groupby("customer_id").cumcount() + 1
fo = orders[(orders.rn == 1) & (orders.purchase_ts <= "2025-03-31")].copy()
fo["late"] = fo.delay_days > 0
fo["returned"] = fo.customer_id.isin(orders[orders.rn >= 2].customer_id)
r_late, r_on = fo[fo.late].returned.mean(), fo[~fo.late].returned.mean()
gap = r_on - r_late
chi2, p, *_ = stats.chi2_contingency(pd.crosstab(fo.late, fo.returned))
rng = np.random.default_rng(1)
boot = [ (lambda s: s[~s.late].returned.mean() - s[s.late].returned.mean())(fo.sample(len(fo), replace=True, random_state=int(rng.integers(1e9)))) for _ in range(500)]
ci = np.percentile(boot, [2.5, 97.5])
rev = pd.read_csv(DATA/"reviews.csv").merge(orders[["order_id", "delay_days"]], on="order_id")
rho, _ = stats.spearmanr(rev.delay_days, rev.review_score)

# ---- 4. revenue-at-risk and seller-remediation scenarios
n_late = int(fo.late.sum())
n_returning = orders[orders.rn >= 2].customer_id.nunique()
orders_per_returner = (orders.rn >= 2).sum() / n_returning
value_per_order = float(rv.avg_repeat_order_value_inr)
lost_customers = n_late * gap
lost_revenue = lost_customers * orders_per_returner * value_per_order

sel = orders.groupby("seller_id").agg(n=("order_id", "count"), late=("delay_days", lambda s: (s > 0).mean())).reset_index()
chronic = sel[(sel.n >= 15) & (sel.late >= 0.40)].seller_id
fo["chronic"] = fo.seller_id.isin(chronic)
rate_chronic, rate_other = fo[fo.chronic].late.mean(), fo[~fo.chronic].late.mean()
prevented_full = fo.chronic.sum() * (rate_chronic - rate_other)
scen = []
# ASSUMPTIONS (editable): 40% of late orders raise a 'where is my order' ticket costing INR 60 to resolve
TICKET_RATE, TICKET_COST = 0.40, 60
for eff in (0.5, 0.75, 1.0):
    cust = prevented_full * eff * gap
    all_chronic = orders[orders.seller_id.isin(chronic)]
    late_prevented_all = len(all_chronic) * (rate_chronic - rate_other) * eff
    support_saving = late_prevented_all * TICKET_RATE * TICKET_COST
    rev_gain = cust * orders_per_returner * value_per_order
    scen.append({"fix_effectiveness_pct": int(eff * 100), "late_first_orders_prevented": round(prevented_full * eff),
                 "repeat_customers_recovered": round(cust), "recovered_revenue_inr": round(rev_gain),
                 "late_orders_prevented_all": round(late_prevented_all), "support_cost_saved_inr": round(support_saving),
                 "total_benefit_inr": round(rev_gain + support_saving)})
scen = pd.DataFrame(scen); scen.to_csv(OUT/"revenue_recovery_scenarios.csv", index=False)

fig, ax = plt.subplots(figsize=(7, 4))
x = np.arange(len(scen)); w = .38
b1 = ax.bar(x - w/2, scen.recovered_revenue_inr / 1e5, w, color=GREEN, label="Repeat revenue recovered")
b2 = ax.bar(x + w/2, scen.support_cost_saved_inr / 1e5, w, color=BLUE, label="Support cost saved (assumption)")
ax.bar_label(b1, fmt="₹%.2fL"); ax.bar_label(b2, fmt="₹%.2fL"); ax.set_xticks(x, scen.fix_effectiveness_pct.astype(str) + "% fixed"); ax.legend()
ax.set_ylabel("₹ lakh over 18 months")
ax.set_title("Revenue recovered by remediating chronically late sellers"); fig.tight_layout()
fig.savefig(CH/"06_revenue_recovery.png"); plt.close(fig)

findings = {
    "orders": int(kpi.total_orders), "customers": int(kpi.customers), "gmv_inr": float(kpi.gmv_inr),
    "aov_inr": float(kpi.avg_order_value_inr), "late_pct": float(kpi.late_order_pct), "avg_review": float(kpi.avg_review_score),
    "review_on_time": float(bucket_r.avg_review.iloc[0]), "review_8plus": float(bucket_r.avg_review.iloc[-1]),
    "review_1_3": float(bucket_r.avg_review.iloc[1]), "review_4_7": float(bucket_r.avg_review.iloc[2]),
    "pct_low_on_time": float(bucket_r.pct_1_2_star.iloc[0]), "pct_low_8plus": float(bucket_r.pct_1_2_star.iloc[-1]),
    "spearman_delay_review": round(float(rho), 3),
    "repeat_on_time_pct": round(100 * r_on, 1), "repeat_late_pct": round(100 * r_late, 1), "gap_pp": round(100 * gap, 1),
    "gap_ci_low_pp": round(100 * ci[0], 1), "gap_ci_high_pp": round(100 * ci[1], 1), "chi2_p": float(p),
    "cohort_size": len(fo), "late_first_order_customers": n_late,
    "orders_per_returner": round(orders_per_returner, 2), "repeat_order_value_inr": value_per_order,
    "lost_customers": round(lost_customers), "lost_revenue_inr": round(lost_revenue),
    "top10_sellers_share_late_pct": round(top10, 1), "n_chronic_sellers": int(len(chronic)), "n_sellers_total": int(len(sel)),
    "chronic_late_rate_pct": round(100 * rate_chronic, 1), "other_late_rate_pct": round(100 * rate_other, 1),
    "chronic_share_of_gmv_pct": round(100 * orders[orders.seller_id.isin(chronic)].price.sum() / orders.price.sum(), 1),
    "cat_late_min": float(cat.late_pct.min()), "cat_late_max": float(cat.late_pct.max()),
    "state_late_min": float(state.late_pct.min()), "state_late_max": float(state.late_pct.max()),
    "gmv_share_lost_pct": round(100 * lost_revenue / float(kpi.gmv_inr), 2), "assumptions": {"ticket_rate": TICKET_RATE, "ticket_cost_inr": TICKET_COST},
    "scenarios": scen.to_dict("records"),
}
(OUT/"findings.json").write_text(json.dumps(findings, indent=2))
print(json.dumps(findings, indent=2))
