-- Q7. Is this a geography problem (customer state) or a seller problem?
SELECT c.customer_state, COUNT(*) AS orders, ROUND(100.0 * AVG(o.delay_days > 0), 1) AS late_pct
FROM orders o JOIN customers c USING (customer_id)
WHERE o.order_status = 'delivered'
GROUP BY 1 ORDER BY late_pct DESC;
