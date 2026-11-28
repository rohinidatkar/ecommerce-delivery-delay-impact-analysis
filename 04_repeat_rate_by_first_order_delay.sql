-- Q4. Do customers whose FIRST order was late come back less often?
-- Cohort: first orders placed on/before 2025-03-31 so every customer has a 90-day window to return.
WITH ranked AS (
  SELECT o.*, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY purchase_ts) AS rn
  FROM orders o WHERE order_status = 'delivered'
), first_orders AS (
  SELECT customer_id, delay_days, price, purchase_ts FROM ranked
  WHERE rn = 1 AND purchase_ts <= '2025-03-31'
), repeaters AS (
  SELECT DISTINCT customer_id FROM ranked WHERE rn >= 2
)
SELECT CASE WHEN f.delay_days = 0 THEN '1. On time'
            WHEN f.delay_days <= 3 THEN '2. 1-3 days late'
            WHEN f.delay_days <= 7 THEN '3. 4-7 days late'
            ELSE '4. 8+ days late' END                       AS first_order_bucket,
       COUNT(*)                                              AS customers,
       SUM(r.customer_id IS NOT NULL)                        AS returned,
       ROUND(100.0 * AVG(r.customer_id IS NOT NULL), 1)      AS repeat_rate_pct
FROM first_orders f LEFT JOIN repeaters r USING (customer_id)
GROUP BY 1 ORDER BY 1;
