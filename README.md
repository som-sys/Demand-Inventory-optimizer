# Retail inventory and demand planning in Power BI

**Which products should a buyer reorder today, and what would it cost to keep more stock available?**

This Power BI project uses three years of synthetic daily sales for 32 grocery products. The report connects a purchasing list to a 28-day demand forecast and compares five stocking policies over an 84-day simulation.

[Open the setup guide](powerbi/POWERBI_GUIDE.md) · [Report files](powerbi/Retail.Report/definition/pages) · [Data model and DAX](powerbi/Retail.SemanticModel/model.bim) · [CSV data](powerbi/data)

## A buying decision

The simulated store has **29 bags of sugar** left. At 10.27 bags per day, that covers less than three days. The supplier needs ten days. The suggested order of **165 bags** helps replenish stock, but a buyer should also check whether an earlier delivery is possible.

| Product | Available | Days of cover | Reorder point | Suggested purchase |
|---|---:|---:|---:|---:|
| Sugar 5kg | 29 | 2.82 | 127.07 | 165 |
| Salt 1kg | 129 | 3.31 | 261.96 | 515 |
| Basmati Rice 5kg | 360 | 28.25 | 118.47 | 0 |

## Explore the report

| Page | Question to investigate |
|---|---|
| 01 · Executive overview | Which categories drive revenue? How much money is tied up in inventory? |
| 02 · Demand analysis | Where did predictions miss actual sales? What demand is forecast for January 1–28, 2026? |
| 03 · Inventory actions | Which 7 products need orders? Which 12 have excess stock? |
| 04 · Cost and service | Does carrying more stock reduce the combined cost of storage, ordering and missed sales? |

## What the simulation shows

| Policy | Total cost (model units) | Mean fill rate | Product-days with shortages |
|---|---:|---:|---:|
| Baseline | 244,877.30 | 98.88% | 35 |
| 90% target | 239,335.17 | 98.81% | 47 |
| 95% target | 227,846.32 | 99.00% | 36 |
| 97.5% target | 215,488.86 | 99.35% | 25 |
| 99% target | 199,914.36 | 99.56% | 18 |

The default 95% target cut simulated costs by **7.0%** while adding one product-day with a shortage. The 99% policy had the lowest total cost in this run. Lower lost-sales costs outweighed additional holding costs. These results depend on fixed supplier lead times and assumed lost sales. They do not establish savings for a real retailer.

## Run the project

Download the full repository and follow the [Power BI setup](powerbi/POWERBI_GUIDE.md). The editable starter report uses the PBIP format. It ships with CSVs and requires a local refresh. Its structure and field references have been checked. Desktop rendering and refresh still need verification.

### Supporting analysis

Python generates the data and compares weekly seasonal naive, exponential smoothing and LightGBM over four successive 28-day test windows. LightGBM achieved the lowest weighted absolute percentage error (27.36%, compared with 34.69% and 31.25%). Forecast errors inform safety stock. Expected demand during delivery plus that buffer sets the reorder point. Economic order quantity balances ordering and holding costs.

- [Forecasting](src/forecast.py) · [Inventory simulation](src/inventory.py) · [SQL analysis](sql/analysis_queries.sql)
- SQLite is the default database. MySQL is optional through the DATABASE_URL environment variable.
- The [Streamlit app](app/streamlit_app.py) is an optional way to explore the results.

Run the report checks from the repository root with Python 3. No additional packages are needed.

    python tests/test_report.py

To regenerate the synthetic data and results, use a separate working copy. The pipeline writes new exports and database tables.

    python -m pip install -r requirements.txt
    python src/run_pipeline.py
    python -m pip install pytest
    python -m pytest tests
    python -m streamlit run app/streamlit_app.py
