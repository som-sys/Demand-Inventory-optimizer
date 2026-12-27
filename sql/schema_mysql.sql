-- Optional: create the schema yourself in MySQL (the pipeline can also create tables automatically).
CREATE DATABASE IF NOT EXISTS inventory;
USE inventory;

CREATE TABLE products (
  product_id INT PRIMARY KEY, product_name VARCHAR(100), category VARCHAR(50),
  unit_cost DECIMAL(10,2), unit_price DECIMAL(10,2), lead_time_days INT,
  order_cost DECIMAL(10,2), holding_rate DECIMAL(5,3)
);
CREATE TABLE sales_daily (
  date DATE, product_id INT, units_sold INT, price DECIMAL(10,2),
  promo_flag TINYINT, holiday_flag TINYINT,
  PRIMARY KEY (date, product_id), FOREIGN KEY (product_id) REFERENCES products(product_id)
);
CREATE TABLE forecasts (
  date DATE, product_id INT, forecast DOUBLE, forecast_lower DOUBLE, forecast_upper DOUBLE,
  PRIMARY KEY (date, product_id)
);
CREATE TABLE inventory_recommendations (
  product_id INT PRIMARY KEY, product_name VARCHAR(100), category VARCHAR(50), service_level DOUBLE,
  avg_daily_forecast DOUBLE, sigma_daily DOUBLE, lead_time_days INT, safety_stock DOUBLE,
  reorder_point DOUBLE, eoq DOUBLE, on_hand INT, on_order INT, inventory_position INT,
  days_of_cover DOUBLE, stockout_prob_lead_time DOUBLE, status VARCHAR(20),
  suggested_order_qty DOUBLE, excess_value DOUBLE
);
-- backtest_predictions, model_metrics, simulation_results, service_level_tradeoff,
-- impact_summary are created by pandas.to_sql in src/db.py.
-- Use:  export DATABASE_URL="mysql+pymysql://user:password@localhost:3306/inventory"
