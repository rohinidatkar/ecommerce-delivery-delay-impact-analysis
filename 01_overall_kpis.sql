-- Q1. What is the headline health of the marketplace?
SELECT COUNT(*)                                                    AS total_orders,
       COUNT(DISTINCT customer_id)                                 AS customers,
       ROUND(SUM(price), 0)                                        AS gmv_inr,
       ROUND(AVG(price), 0)                                        AS avg_order_value_inr,
       ROUND(100.0 * AVG(delay_days > 0), 1)                       AS late_order_pct,
       ROUND(AVG(r.review_score), 2)                               AS avg_review_score
FROM orders o JOIN reviews r USING (order_id)
WHERE o.order_status = 'delivered';
