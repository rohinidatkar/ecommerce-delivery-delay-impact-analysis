-- Q2. Is the delivery problem getting better or worse over time?
SELECT SUBSTR(purchase_ts, 1, 7)                 AS month,
       COUNT(*)                                  AS orders,
       ROUND(100.0 * AVG(delay_days > 0), 1)     AS late_pct,
       ROUND(AVG(delay_days), 2)                 AS avg_delay_days
FROM orders
WHERE order_status = 'delivered'
GROUP BY 1 ORDER BY 1;
