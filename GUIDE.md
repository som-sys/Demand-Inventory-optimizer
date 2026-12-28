# Using your own sales and inventory data

[Project overview](README.md) · [Live app](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [Sample walkthrough](example/README.md)

If you keep everything in one spreadsheet, start with the [blank combined CSV](templates/combined.csv). Already have separate files for sales, product costs and stock? Upload them together without merging them.

## From upload to dashboard

1. Drop your files into the uploader. The app reads tables it recognises straight away. If it can’t match a column name, choose the right field or skip the sheet if it’s unrelated.
2. Check the dates and totals in your sales file. The forecast starts the day after the last date in the file, even if you upload it months later.
3. Choose a product or category to take a closer look. Changing the sales dates only affects past revenue and units sold. The model and forecast dates stay the same.
4. Move the service slider to see how much to order at different targets. The overview stays at 95%. The cost comparison always shows the same four targets alongside the baseline.

The daily CSV includes the products you selected. The Excel report also uses your slider setting. For all products at the default 95% target, download the full ZIP. You can open those files in [Power BI Desktop](powerbi/POWERBI_GUIDE.md). Clear the uploader before switching stores.

## File formats and matching

In a combined file, give each product one row per day and repeat its details on every row. If you ran a discount, put the discounted price in `price` and the regular price in `unit_price`. The app reads stock from the last date in the file, so include every product on that day.

You can put CSV and Excel files in subfolders inside a ZIP. Leave files unencrypted and avoid ZIPs inside ZIPs, which the app skips. Each upload can contain up to 30 tables and 50 MiB of data, including the expanded workbook contents. Save CSVs as UTF-8 and give each table one header row. Upload one dataset at a time. Each table needs all the fields for at least one input group. You can split sales across files as long as no product appears twice for the same date. Use either a dated stock history or an undated snapshot.

When matching column names, the app ignores capitalisation, spaces and hyphens. Supported aliases include SKU for numeric product_id, sales_date for date, quantity_sold for units_sold and stock_on_hand for on_hand. You’ll also need supplier costs and current stock to work out what to order.

## Input rules

| File | Required data |
|---|---|
| [products.csv](templates/products.csv) | One row per product. Include name, category, unit cost, selling price, supplier lead time in whole days, fixed cost per order and annual holding rate as a decimal (0.20 means 20%). |
| [sales_daily.csv](templates/sales_daily.csv) | One row per product per day for the same 161 or more consecutive days. Use YYYY-MM-DD, whole units sold, daily unit price, promotion and holiday flags (0 or 1). Include zero-sales days. |
| [inventory_snapshot.csv](templates/inventory_snapshot.csv) | One row per product with current stock and outstanding orders in whole units. |

Use the same numeric product IDs across all files, one currency and consistent units. Unit cost, ordering cost, lead time and holding rate must be positive. The simulation assumes a nonnegative margin. Aggregate transaction logs to daily product totals before importing. The app checks IDs and dates but cannot detect two unrelated stores using identical IDs.

## How the calculations work

- **Forecast selection.** The app holds out four consecutive 28-day periods. It compares the weekly average, Holt-Winters and LightGBM across the same dates. WAPE divides the sum of absolute errors by total actual demand. The app picks the model with the lowest WAPE in the first period and uses it for every product. If demand is zero, the weekly average wins by default. Reported errors use only the three later windows. A different model may do better for an individual product.
- **Forecast range.** The selected forecast plus or minus 1.28 times the product’s historical error standard deviation gives an approximate 80% range. The lower bound stops at zero. Actual coverage can differ, particularly for intermittent sales.
- **Purchase trigger.** Multiply expected daily demand by the number of days delivery takes. Add safety stock to get the reorder point. When stock on hand plus open orders reaches or falls below that point, the app suggests an economic order quantity or a multiple of it.
- **Cost comparison.** The baseline uses the previous 28 days of demand, three days of buffer and a two-week order. The selection window supplies error estimates. The final three windows simulate holding costs, ordering costs and margins lost on unmet demand over 84 days.

Forecasts assume no planned future promotions or holidays. The simulation assumes fixed lead times and uses historical sales as a proxy for demand. If an item sold out, the sales history won’t show how many more customers wanted it. The product fill rate averages percentages for products with demand. Unit fill divides total units served by total units requested.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Missing product IDs | Match the same numeric IDs in sales, stock and products. Include every product on the last stock date. |
| Duplicate or missing dates | Aggregate transactions to one row per product per date. Distinguish missing records from genuine zero sales before filling gaps. |
| A model is missing | LightGBM needs positive training demand. Only models with all four test periods and a future forecast are compared. |
| Sales history alone will not run | Enter supplier lead times, product costs and current inventory using the separate templates. These values are needed for the purchase plan. |

## Command line

Run these commands from the project folder. To use your own data, replace the example folder in the command with the path to your three CSVs.

```bash
python src/run_pipeline.py example --output outputs
python -m pip install pytest
python -m pytest -q
```

Add `--weekly-only` for the [weekly benchmark](example/README.md). Use a separate output folder for each dataset.

### Database export

The optional `--database` flag **replaces tables with matching names**. Use a dedicated database. The default is SQLite at `data/inventory.db`. For MySQL, configure `DATABASE_URL` in the environment before running the pipeline. Keep credentials out of source control. The browser uploader processes results in session memory and does not invoke this database export.

The [analysis queries](sql/analysis_queries.sql) use SQLite or MySQL 8+ window functions. Monthly trends compare revenue per observed day so partial months are comparable. The last query ranks products by their contribution to total absolute forecast error.
