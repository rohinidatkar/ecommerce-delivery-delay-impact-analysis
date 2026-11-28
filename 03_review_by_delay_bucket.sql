-- Q3. How much does lateness hurt customer satisfaction?
SELECT CASE WHEN delay_days = 0 THEN '1. On time'
            WHEN delay_days <= 3 THEN '2. 1-3 days late'
            WHEN delay_days <= 7 THEN '3. 4-7 days late'
            ELSE '4. 8+ days late' END           AS delay_bucket,
       COUNT(*)                                  AS orders,
       ROUND(AVG(r.review_score), 2)             AS avg_review,
       ROUND(100.0 * AVG(r.review_score <= 2), 1) AS pct_1_2_star
FROM orders o JOIN reviews r USING (order_id)
WHERE o.order_status = 'delivered'
GROUP BY 1 ORDER BY 1;
