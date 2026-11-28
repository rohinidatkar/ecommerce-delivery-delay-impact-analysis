-- Q5. Is lateness spread evenly, or concentrated in a few sellers?
WITH s AS (
  SELECT seller_id, COUNT(*) AS orders, SUM(delay_days > 0) AS late_orders,
         ROUND(100.0 * AVG(delay_days > 0), 1) AS late_pct
  FROM orders WHERE order_status = 'delivered' GROUP BY seller_id HAVING COUNT(*) >= 15
)
SELECT seller_id, orders, late_orders, late_pct,
       ROUND(100.0 * SUM(late_orders) OVER (ORDER BY late_orders DESC, seller_id)
             / SUM(late_orders) OVER (), 1)                  AS cumulative_share_of_late_orders_pct
FROM s ORDER BY late_orders DESC, seller_id;
