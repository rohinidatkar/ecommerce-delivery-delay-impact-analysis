-- Q6. Which categories are most exposed?
SELECT category, COUNT(*) AS orders, ROUND(100.0 * AVG(delay_days > 0), 1) AS late_pct,
       ROUND(AVG(price), 0) AS avg_price_inr
FROM orders WHERE order_status = 'delivered'
GROUP BY category ORDER BY late_pct DESC;
