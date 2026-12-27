# When should a retailer reorder?

[Open the upload tool](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [Sample files](example) · [Measured results](example/results)

![Simulated cost and inventory](results.png)

### Would I order more stock?

On these 1,120 synthetic records, I'd try the 95% policy first. It reduced simulated cost by **17.7%** while maintaining full demand coverage. The 90% setting had one stockout day. These figures describe a simulation on four products with fixed lead times.

| Policy | Total cost | Average units | Stockout days |
|---|---:|---:|---:|
| Baseline | 8,469.14 | 998.95 | 0 |
| 95% target | 6,966.58 | 918.47 | 0 |

Across four 28-day windows, copying sales from 28 days earlier gave 12.42% weighted absolute percentage error. Averaging four matching weekdays gave 10.07%. Only the last three windows inform the policy comparison. This run uses the weekly model only.

Upload the three CSVs directly inside example, or reproduce the results locally.

    python sample.py
    python src/run_pipeline.py example --weekly-only --output outputs
    python compare.py




Ordering early ties up cash. Waiting too long can mean losing sales. I built this project to compare those costs using daily sales, product details and a snapshot of current stock.

The dashboard compares four-week weekday averages, Holt-Winters and LightGBM when available. The lowest overall WAPE across four backtests determines the purchasing forecast. All eligible models appear in the daily table. The service slider changes inventory recommendations while simulations compare four fixed targets and a baseline. Downloads are optional.

## Start locally

From the project directory run

    python -m pip install -r requirements.txt
    python -m streamlit run app/streamlit_app.py

1. Drop one or more CSV, XLS, XLSX or ZIP files into the same uploader. Mix formats or use a single workbook with several sheets. Start with the [combined CSV](templates/combined.csv) or [separate templates](templates) if needed.
2. Recognized uploads open the dashboard automatically. If a table cannot be recognized, match its columns or ignore that table.
3. Optional for Power BI Desktop only: download the results ZIP and extract it into a dedicated folder for this dataset.
4. For the optional Desktop version, open [Retail.pbip](powerbi/Retail.pbip) in Power BI Desktop. [Set DataFolder and refresh](powerbi/POWERBI_GUIDE.md) to populate the four report pages.

To switch datasets, clear the upload and add the new files, run again and extract into a new folder. Changing a file clears the current app results. Power BI keeps its last imported data until you change DataFolder and refresh successfully. Keep input files, exports and local caches out of public repositories.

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

## Report questions

- **Executive overview** — Which categories generate revenue and how much stock is tied up?
- **Demand analysis** — How well did the model predict past sales? What demand is expected over the next 28 days?
- **Inventory actions** — Which products have reached their reorder point at the 95% service target?
- **Cost and service** — How do five stocking policies compare over 84 historical days?

The forecast uses four 28-day evaluation windows. Future promotion and holiday flags default to zero. The simulation assumes fixed lead times and lost sales. Its results are estimates, not realized savings.

## Command line

For the optional command line workflow, place the three separate CSVs with template headers in inputs and run

    python src/run_pipeline.py inputs --weekly-only --output powerbi/data
    python -m pytest tests

Remove --weekly-only to compare forecasting models. Use a separate output directory for each dataset. The optional --database flag replaces matching database tables in SQLite or the configured DATABASE_URL. The upload screen keeps results in session memory and does not write database tables.
