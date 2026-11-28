"""Generate a synthetic marketplace dataset (BazaarBox) with an Olist-style schema.
All data is synthetic. Fixed seed => reproducible."""
import numpy as np, pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)

STATES = ["Maharashtra","Karnataka","Delhi","Tamil Nadu","Telangana","Gujarat","West Bengal","Uttar Pradesh","Rajasthan","Kerala"]
STATE_P = np.array([.22,.14,.12,.10,.09,.08,.07,.08,.05,.05])
CATS = {"Electronics":4500,"Fashion":1200,"Home & Kitchen":1800,"Beauty":700,
        "Books":350,"Sports":1600,"Toys":900,"Grocery":500}
cat_names = list(CATS); cat_p = np.array([.2,.22,.16,.12,.07,.08,.05,.10]); cat_p /= cat_p.sum()

N_SELLERS = 300
sellers = pd.DataFrame({
    "seller_id": [f"S{i:04d}" for i in range(N_SELLERS)],
    "seller_state": rng.choice(STATES, N_SELLERS, p=STATE_P / STATE_P.sum()),
    "seller_since": pd.to_datetime("2022-01-01") + pd.to_timedelta(rng.integers(0, 900, N_SELLERS), unit="D"),
})
delay_prob = np.clip(rng.beta(0.8, 9, N_SELLERS), 0.01, 0.9)
bad = rng.choice(N_SELLERS, 24, replace=False)            # ~8% of sellers are chronically late
delay_prob[bad] = rng.uniform(0.45, 0.8, len(bad))
sellers["_delay_prob"] = delay_prob
vol = rng.lognormal(0, 0.9, N_SELLERS); vol /= vol.sum()  # sellers differ in order volume
DP = dict(zip(sellers.seller_id, delay_prob))

N_CUST = 30000
customers = pd.DataFrame({
    "customer_id": [f"C{i:05d}" for i in range(N_CUST)],
    "customer_state": rng.choice(STATES, N_CUST, p=STATE_P / STATE_P.sum()),
})
START, END = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-06-30")

def make_orders(cust_ids, earliest, latest):
    n = len(cust_ids)
    secs = rng.random(n) * (latest - earliest).total_seconds()
    ts = earliest + pd.to_timedelta(secs, unit="s")
    sid = rng.choice(sellers.seller_id.values, n, p=vol)
    cat = rng.choice(cat_names, n, p=cat_p)
    price = np.array([max(99, rng.normal(CATS[c], CATS[c] * .35)) for c in cat]).round(0)
    promised = rng.integers(4, 9, n)
    dp = np.array([DP[s] for s in sid])
    is_late = rng.random(n) < dp
    delay = np.where(is_late, np.clip(np.round(rng.gamma(2.2, 2.0, n)), 1, 21), 0).astype(int)
    actual = np.maximum(promised - rng.integers(0, 3, n) * (~is_late) + delay, 1)
    freight = (price * 0.06 + rng.normal(40, 10, n)).clip(0).round(0)
    return pd.DataFrame({"customer_id": cust_ids, "seller_id": sid, "category": cat, "purchase_ts": ts,
                         "promised_days": promised, "actual_days": actual, "delay_days": delay,
                         "price": price, "freight": freight})

def review_score(delay):
    n = len(delay)
    base = rng.normal(4.5, 0.85, n) - 0.20 * np.minimum(delay, 12) - (delay > 7) * 0.4
    noise = rng.random(n) < 0.04                       # unrelated bad experiences (product, packaging...)
    base = np.where(noise, rng.integers(1, 3, n), base)
    return np.clip(np.round(base), 1, 5).astype(int)

first = make_orders(customers.customer_id.values, START, END - pd.Timedelta(days=60))
first["is_repeat_order"] = False
first["review_score"] = review_score(first.delay_days.values)

p_rep = (0.34 - 0.012 * np.minimum(first.delay_days, 14) - 0.055 * (first.review_score <= 2) + 0.03 * (first.review_score == 5)).values
p_rep = np.clip(p_rep, 0.04, 0.5)
rep_src = first[rng.random(len(first)) < p_rep].reset_index(drop=True)
n_extra = 1 + rng.poisson(0.7, len(rep_src))              # returning customers place 1+ extra orders
rep_src = rep_src.loc[rep_src.index.repeat(n_extra)].reset_index(drop=True)
rep = make_orders(rep_src.customer_id.values, START, END)
gap = pd.to_timedelta(rng.integers(14, 90, len(rep_src)), unit="D")
rep["purchase_ts"] = (rep_src.purchase_ts + gap).clip(upper=END)
rep["is_repeat_order"] = True
rep["review_score"] = review_score(rep.delay_days.values)

orders = pd.concat([first, rep], ignore_index=True).sort_values("purchase_ts").reset_index(drop=True)
orders.insert(0, "order_id", [f"O{i:06d}" for i in range(len(orders))])
orders["promised_ts"] = orders.purchase_ts + pd.to_timedelta(orders.promised_days, unit="D")
orders["delivered_ts"] = orders.purchase_ts + pd.to_timedelta(orders.actual_days, unit="D")
orders["order_status"] = np.where(rng.random(len(orders)) < 0.015, "cancelled", "delivered")
for c in ["purchase_ts", "promised_ts", "delivered_ts"]:
    orders[c] = orders[c].dt.strftime("%Y-%m-%d %H:%M:%S")

reviews = orders[["order_id", "review_score"]].copy()
orders = orders.drop(columns=["review_score"])
sellers["seller_since"] = sellers.seller_since.dt.strftime("%Y-%m-%d")
sellers.drop(columns=["_delay_prob"]).to_csv(OUT / "sellers.csv", index=False)
customers.to_csv(OUT / "customers.csv", index=False)
orders.to_csv(OUT / "orders.csv", index=False)
reviews.to_csv(OUT / "reviews.csv", index=False)
print({"orders": len(orders), "customers": len(customers), "sellers": len(sellers)})
