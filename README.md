# Demand forecasting and inventory planning with Power BI

Upload your own retail data to explore demand, decide when to reorder, and compare inventory costs. The project starts empty. No example sales, stock levels or precomputed results are loaded.

## Start locally

From the project directory run

    python -m pip install -r requirements.txt
    python -m streamlit run app/streamlit_app.py

1. Choose one [combined CSV](templates/combined.csv), a ZIP of CSVs, or the three separate [input templates](templates). Export spreadsheets as UTF-8 CSV with the exact headers.
2. Select the matching upload mode and supply your files. Choose **Prepare Power BI data**. Quick mode uses the average of four prior matching weekdays. Clear the checkbox to compare that baseline with ETS and LightGBM when training data allows.
3. Download the results ZIP and extract it into a dedicated folder for this dataset.
4. Open [Retail.pbip](powerbi/Retail.pbip) in Power BI Desktop. [Set DataFolder and refresh](powerbi/POWERBI_GUIDE.md) to populate the four report pages.

To switch datasets, replace the upload or all three inputs, run again and extract into a new folder. Changing a file clears the current app results. Power BI keeps its last imported data until you change DataFolder and refresh successfully. Keep input files, exports and local caches out of public repositories.

## One CSV or ZIP

For a single CSV use one row per product per day. Repeat stable product details on each row. Use price for the actual daily selling price and unit_price for the regular price. Stock is taken from the latest date across the file. Include every product on that date.

ZIP archives may contain a combined CSV or separate CSV tables, including files inside folders. Tables are recognized by headers. Filenames can vary. Use one dataset per archive, up to 30 CSVs and 50 MiB total before and after compression. Remove unrelated CSVs. Upload unencrypted ZIPs only.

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

Place the named files in inputs and run

    python src/run_pipeline.py inputs --weekly-only --output powerbi/data
    python -m pytest tests

Remove --weekly-only to compare forecasting models. Use a separate output directory for each dataset. The optional --database flag replaces matching database tables in SQLite or the configured DATABASE_URL. The upload screen keeps results in session memory and does not write database tables.
