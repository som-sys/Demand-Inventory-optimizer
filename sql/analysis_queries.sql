-- 1. Stock status overview
SELECT status, COUNT(*) AS products, ROUND(SUM(excess_value),0) AS excess_value
FROM inventory_recommendations GROUP BY status;

-- 2. Highest stockout risk right now
SELECT product_name, on_hand, ROUND(reorder_point,0) AS reorder_point,
       ROUND(stockout_prob_lead_time*100,1) AS stockout_pct, suggested_order_qty
FROM inventory_recommendations ORDER BY stockout_prob_lead_time DESC LIMIT 10;

-- 3. Monthly sales by category
SELECT SUBSTR(s.date,1,7) AS month, p.category, SUM(s.units_sold) AS units, ROUND(SUM(s.units_sold*s.price),0) AS revenue
FROM sales_daily s JOIN products p USING(product_id) GROUP BY month, p.category ORDER BY month;

-- 4. Promo lift per product (avg units on promo days vs non-promo days)
SELECT p.product_name,
       ROUND(AVG(CASE WHEN promo_flag=1 THEN units_sold END),1) AS promo_avg,
       ROUND(AVG(CASE WHEN promo_flag=0 THEN units_sold END),1) AS normal_avg,
       ROUND(AVG(CASE WHEN promo_flag=1 THEN units_sold END)/AVG(CASE WHEN promo_flag=0 THEN units_sold END)-1,3) AS lift
FROM sales_daily s JOIN products p USING(product_id) GROUP BY p.product_name ORDER BY lift DESC;

-- 5. Cost trade-off by policy
SELECT policy, fill_rate, unit_fill_pct, stockout_days, holding_cost, ordering_cost, stockout_cost, total_cost
FROM service_level_tradeoff ORDER BY total_cost;
