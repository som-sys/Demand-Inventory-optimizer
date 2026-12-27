# 📦 Demand Forecasting & Inventory Optimizer

End-to-end project: **forecast SKU-level demand → turn forecast error into safety stock, reorder points and order
quantities → prove the policy in a simulation → serve it through MySQL, Power BI and a Streamlit app.**

## Problem
A retailer holds too much stock on slow items and runs out of fast ones. Given 3 years of daily sales for
32 products, answer: *how much will we sell in the next 28 days, when should each product be reordered, and
what does that do to cost and service level?*

## Architecture
```
 sales_daily.csv ─┐                      ┌── MySQL / SQLite ──► Power BI dashboard
 products.csv     ├─► features ─► 3 models ─► backtest ─► safety stock / ROP / EOQ ─┤
 stock snapshot  ─┘   (no leakage)  (rolling origin)          └── policy simulation └── Streamlit app
```

## Methods
| Step | What was done |
|---|---|
| Data | 32 SKUs × 1,096 days, synthetic: trend, weekly + yearly seasonality, festivals, promotions, negative-binomial noise |
| Features | lags 28/35/42/49/364, rolling mean/std (all shifted ≥ 28 days → leakage-safe), calendar, promo, holiday |
| Models | Seasonal-naive baseline · Holt-Winters ETS · LightGBM (Poisson objective) |
| Evaluation | Rolling-origin backtest, 4 folds × 28 days. Metrics: WAPE, MAPE, RMSE, Bias |
| Inventory | `SS = Z·σ·√L`, `ROP = d·L + SS`, `EOQ = √(2DS/H)`, stockout probability over lead time |
| Simulation | 84-day day-by-day (s,Q) simulation on out-of-sample demand: rule-of-thumb policy vs forecast-driven policy at 90/95/97.5/99% service levels |

## Results (this run, synthetic data)
| Metric | Result |
|---|---|
| Best model | LightGBM, WAPE **27.4%** (seasonal-naive 34.7%, ETS 31.3%) → ~21% lower error than baseline |
| Policy at 95% service level | total cost **−7.0%** vs rule-of-thumb, fill rate 99.0% vs 98.9% |
| Policy at 99% service level | total cost **−18.4%**, stockout days 18 vs 35 |
| Stock status | 7 products need reordering, 12 are overstocked, 13 healthy |

Caveats stated honestly: data is synthetic; the stock snapshot is simulated; the simulation assumes lost sales and
fixed lead times over 84 days. Treat the percentages as a demonstration of the method, not a real-world claim.
Re-run on real shop data to get numbers you can quote.

## Run it
```bash
pip install -r requirements.txt
python src/run_pipeline.py          # ~25 s: data → models → inventory → simulation → DB + CSVs
streamlit run app/streamlit_app.py  # interactive demo
pytest tests                        # formulas, leakage check, simulator
```
**MySQL:** `export DATABASE_URL="mysql+pymysql://user:password@localhost:3306/inventory"` before running
(SQLite is used by default; MySQL loading was not tested in this environment).
**Power BI:** follow `powerbi/POWERBI_GUIDE.md` (CSV exports + DAX measures provided).
**Real data:** replace `data/sales_daily.csv`, `data/products.csv` and `data/inventory_snapshot.csv` using the same columns.

## Project layout
```
src/  config.py generate_data.py forecast.py inventory.py db.py run_pipeline.py
sql/  schema_mysql.sql analysis_queries.sql
powerbi/  POWERBI_GUIDE.md  data/*.csv
app/  streamlit_app.py       tests/  test_core.py       outputs/  *.csv
```

## Ideas to extend
Prophet/N-BEATS comparison · probabilistic (quantile) forecasts · variable lead times · multi-echelon stock ·
promo-planning what-if · Airflow schedule for weekly re-forecasts.
