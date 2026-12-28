# Using your own sales and inventory data

[Project overview](README.md) · [Live app](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [Sample walkthrough](example/README.md)

Start with the [blank combined CSV](templates/combined.csv) if you keep everything in one sheet. If you already track sales, product costs and stock separately, keep those tables separate and upload them together.

## From upload to dashboard

1. Add your files to the uploader. Recognized tables start processing automatically. If a header is unfamiliar, match it to a field or ignore the unrelated sheet.
2. Check the dates and totals. The forecast starts the day after the last sale date in the dataset. A history ending last year will produce a forecast for that period.
3. Filter by product or category. The sales date picker changes historical revenue and volume only. The model selection and forecast horizon stay fixed.
4. Move the service slider to explore the purchase plan. The overview stays at 95% and the cost comparison uses four predefined targets plus a baseline.

The daily CSV follows the product filters. The Excel workbook also reflects the slider. The full ZIP exports all products at the default 95% target and can feed [Power BI Desktop](powerbi/POWERBI_GUIDE.md). Clear the uploader before switching stores.

## File formats and matching

For a combined table use one row per product per day. Repeat stable product details on each row. Use price for the actual daily selling price and unit_price for the regular price. Stock is taken from the latest date across the file. Include every product on that date.

ZIP archives can contain CSV and Excel files in subfolders. Use unencrypted files. Nested ZIPs are ignored. Use up to 30 tables and 50 MiB total, including expanded workbook contents. Use UTF-8 CSV, one header row per table and one dataset per batch. Each table must cover at least one complete input group. Sales files can cover separate periods without overlapping product dates. Avoid combining a dated stock history with a separate undated snapshot.

Headers ignore case, spaces and hyphens. Supported aliases include SKU for numeric product_id, sales_date for date, quantity_sold for units_sold and stock_on_hand for on_hand. Sales alone cannot establish supplier costs or current stock. Add the missing fields before running inventory analysis.

## Input rules

| File | Required data |
|---|---|
| [products.csv](templates/products.csv) | One row per product. Include name, category, unit cost, selling price, supplier lead time in whole days, fixed cost per order and annual holding rate as a decimal (0.20 means 20%). |
| [sales_daily.csv](templates/sales_daily.csv) | One row per product per day for the same 161 or more consecutive days. Use YYYY-MM-DD, whole units sold, daily unit price, promotion and holiday flags (0 or 1). Include zero-sales days. |
| [inventory_snapshot.csv](templates/inventory_snapshot.csv) | One row per product with current stock and outstanding orders in whole units. |

Use the same numeric product IDs across all files, one currency and consistent units. Unit cost, ordering cost, lead time and holding rate must be positive. The simulation assumes a nonnegative margin. Aggregate transaction logs to daily product totals before importing. The app checks IDs and dates but cannot detect two unrelated stores using identical IDs.

## How the calculations work

- **Forecast selection.** The app holds out four consecutive 28-day periods. It compares the weekly average, Holt-Winters and LightGBM across the same dates. WAPE divides the sum of absolute errors by total actual demand. The lowest first-window WAPE selects one model for all products. If demand is zero, the weekly average wins by default. Reported errors use only the three later windows. A product filter can show a different local ranking.
- **Forecast range.** The selected forecast plus or minus 1.28 times the product’s historical error standard deviation gives an approximate 80% range. The lower bound stops at zero. Actual coverage can differ, particularly for intermittent sales.
- **Purchase trigger.** Expected daily demand times delivery days gives expected lead-time demand. Add safety stock to get the reorder point. When stock on hand plus open orders reaches or falls below that point, the app suggests an economic order quantity or a multiple of it.
- **Cost comparison.** The baseline uses the previous 28 days of demand, three days of buffer and a two-week order. The selection window supplies error estimates. The final three windows simulate holding costs, ordering costs and margins lost on unmet demand over 84 days.

Forecasts assume no planned future promotions or holidays. The simulation assumes fixed lead times and uses historical sales as a proxy for demand. Past stockouts can hide demand. The product fill rate averages percentages for products with demand. Unit fill divides total units served by total units requested.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Missing product IDs | Match the same numeric IDs in sales, stock and products. Include every product on the last stock date. |
| Duplicate or missing dates | Aggregate transactions to one row per product per date. Distinguish missing records from genuine zero sales before filling gaps. |
| A model is missing | LightGBM needs positive training demand. Only models with all four test periods and a future forecast are compared. |
| Sales history alone will not run | Supply supplier lead times, product costs and current inventory using the separate templates. These values are needed for the purchase plan. |

## Command line

Run the full pipeline on the included example or replace the folder with your own three named CSVs.

```bash
python src/run_pipeline.py example --output outputs
python -m pip install pytest
python -m pytest -q
```

Add `--weekly-only` for the [weekly benchmark](example/README.md). Use a separate output folder for each dataset.

### Database export

The optional `--database` flag **replaces tables with matching names**. Use a dedicated database. The default is SQLite at `data/inventory.db`. For MySQL, configure `DATABASE_URL` in the environment before running the pipeline. Keep credentials out of source control. The browser uploader processes results in session memory and does not invoke this database export.

The [analysis queries](sql/analysis_queries.sql) use SQLite or MySQL 8+ window functions. Monthly trends compare revenue per observed day so partial months are comparable. The last query ranks products by their contribution to total absolute forecast error.
