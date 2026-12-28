-- 1. Stock status overview
SELECT status, COUNT(*) AS products, ROUND(SUM(excess_value),0) AS excess_value
FROM inventory_recommendations GROUP BY status;

-- 2. Highest stockout risk right now
SELECT product_name, on_hand, ROUND(reorder_point,0) AS reorder_point,
       ROUND(stockout_prob_lead_time*100,1) AS stockout_pct, suggested_order_qty
FROM inventory_recommendations ORDER BY stockout_prob_lead_time DESC LIMIT 10;

-- 3. Compare daily revenue across months, including partial months
WITH monthly AS (
    SELECT SUBSTR(s.date, 1, 7) AS sales_month, p.category,
           COUNT(DISTINCT s.date) AS observed_days, SUM(s.units_sold) AS units,
           SUM(s.units_sold * s.price) AS revenue
    FROM sales_daily s JOIN products p USING (product_id)
    GROUP BY SUBSTR(s.date, 1, 7), p.category
), rates AS (
    SELECT monthly.*, 1.0 * revenue / observed_days AS daily_revenue
    FROM monthly
), trend AS (
    SELECT rates.*, LAG(daily_revenue) OVER (
        PARTITION BY category ORDER BY sales_month
    ) AS previous_daily
    FROM rates
)
SELECT sales_month, category, observed_days, units, ROUND(revenue, 2) AS revenue,
       ROUND(daily_revenue, 2) AS daily_revenue,
       ROUND(100.0 * (daily_revenue - previous_daily) / NULLIF(previous_daily, 0), 2) AS change_pct
FROM trend ORDER BY category, sales_month;

-- 4. Promo lift per product (avg units on promo days vs non-promo days)
SELECT p.product_id, p.product_name,
       ROUND(AVG(CASE WHEN promo_flag=1 THEN units_sold END),1) AS promo_avg,
       ROUND(AVG(CASE WHEN promo_flag=0 THEN units_sold END),1) AS normal_avg,
       ROUND(AVG(CASE WHEN promo_flag=1 THEN units_sold END)/NULLIF(AVG(CASE WHEN promo_flag=0 THEN units_sold END), 0)-1,3) AS lift
FROM sales_daily s JOIN products p USING(product_id) GROUP BY p.product_id, p.product_name ORDER BY lift DESC;

-- 5. Cost trade-off by policy
SELECT policy, fill_rate, unit_fill_pct, stockout_days, holding_cost, ordering_cost, stockout_cost, total_cost
FROM service_level_tradeoff ORDER BY total_cost;

-- 6. Which products account for the selected model's error on held-out days?
WITH errors AS (
    SELECT product_id, SUM(actual) AS demand,
           SUM(ABS(forecast - actual)) AS absolute_error,
           SUM(forecast - actual) AS net_error
    FROM backtest_predictions
    WHERE selected_model = 1
    GROUP BY product_id
)
SELECT DENSE_RANK() OVER (ORDER BY absolute_error DESC) AS error_rank,
       product_id, p.product_name, ROUND(absolute_error, 2) AS missed_units,
       ROUND(100.0 * absolute_error / NULLIF(SUM(absolute_error) OVER (), 0), 2) AS error_share_pct,
       ROUND(100.0 * absolute_error / NULLIF(demand, 0), 2) AS wape_pct,
       ROUND(100.0 * net_error / NULLIF(demand, 0), 2) AS bias_pct
FROM errors JOIN products p USING (product_id)
ORDER BY error_rank, product_id;
