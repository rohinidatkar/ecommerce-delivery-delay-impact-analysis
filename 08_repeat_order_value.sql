-- Q8. What is a returning order actually worth? (used in the revenue-at-risk model)
SELECT ROUND(AVG(price), 0) AS avg_repeat_order_value_inr,
       ROUND(AVG(price + freight), 0) AS avg_repeat_basket_incl_freight_inr,
       COUNT(*) AS repeat_orders
FROM orders WHERE is_repeat_order = 1 AND order_status = 'delivered';
