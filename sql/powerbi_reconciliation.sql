-- Read-only validation against pipeline output tables (SQLite / MySQL 8).
-- Currency follows input. COGS uses current product cost, not historical invoices.
SELECT p.category, SUM(s.units_sold*s.price) AS revenue,
       SUM(s.units_sold*p.unit_cost) AS estimated_cogs,
       SUM(s.units_sold*(s.price-p.unit_cost)) AS estimated_gross_profit
FROM sales_daily s JOIN products p USING(product_id)
GROUP BY p.category;

SELECT p.product_id, p.product_name, r.status, r.lead_time_days,
       r.avg_daily_forecast*r.lead_time_days AS lead_time_demand,
       r.suggested_order_qty, r.suggested_order_qty*p.unit_cost AS estimated_purchase_value
FROM inventory_recommendations r JOIN products p USING(product_id)
ORDER BY estimated_purchase_value DESC;

-- One row per policy; never combine repeated demand across policies.
SELECT policy, SUM(total_cost) AS total_cost, SUM(stockout_days) AS shortage_product_days,
       SUM(units_sold)/NULLIF(SUM(units_sold+units_lost),0) AS unit_fill_rate
FROM simulation_results GROUP BY policy;

-- Reconciliation of the selected-model holdout WAPE and bias.
SELECT SUM(ABS(actual-forecast))/NULLIF(SUM(actual),0) AS wape,
       SUM(forecast-actual)/NULLIF(SUM(actual),0) AS bias
FROM backtest_predictions WHERE selected_model=1;
