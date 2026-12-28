# Open the retail report

The web dashboard works independently. To use the four-page Desktop report, upload the [sample ZIP](../example/retail-upload.zip) or your own files to the [live app](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/). Select **Optional · Download all CSVs** at the bottom and extract the resulting inventory-report.zip into a new directory. Use the results ZIP here. The three raw input files alone do not contain forecasts or simulation results.

1. Download and extract the entire repository to a short local path, for example C:\Retail. Keep the report and semantic model folders together.
2. Open **powerbi/Retail.pbip** in Power BI Desktop. If your version shows a Power BI Project preview setting, enable it and restart Desktop.
3. Choose **Home → Transform data → Edit parameters**. Set **DataFolder** to the full path to your extracted results directory, without a trailing backslash. The default is C:\Retail\powerbi\data.
4. Apply the change and select **Refresh**. If prompted for file access, check that the path points to your local CSV folder. Blank visuals before the first refresh are expected.
5. Check the reorder count against inventory_recommendations.csv. Filter Inventory actions to a product you recognize and verify its stock quantity. Clear the filter before comparing the full portfolio.

If Desktop shows a pending query banner, choose **Apply changes**. When saving, choose **Don't upgrade** if offered the optional TMDL conversion to retain the repository's model.bim format. If you open the project from a long Downloads path and see a path error, move the whole repository to a shorter folder.

## Verified in Power BI Desktop

The screenshots below show a previous version. The current sample selects the weekly average and forecasts 3,014.5 units. Unit fill weights each unit equally, while product fill weights each active product equally. Refresh with fresh exports to see the current results.

For the earlier version I refreshed six tables and checked all 21 visuals in Power BI Desktop 2.161.851.0 on Windows. These screenshots use the web app’s full model comparison on the synthetic sample. The GitHub project leaves out the local cache, so set DataFolder and refresh before comparing your numbers.

| Page | What to check |
|---|---|
| [Executive overview](../docs/screenshots/desktop-overview.jpg) | Three products need an order and one is healthy. Desktop rounds the stock value of 45,600 to 46K. |
| [Demand analysis](../docs/screenshots/desktop-demand.jpg) | The four products have a combined 28-day forecast of 3,043 units. Holt-Winters (ets) has the lowest error. |
| [Inventory actions](../docs/screenshots/desktop-inventory.jpg) | Suggested quantities are 476 for Chai, 475 for Cocoa, 485 for Coffee and zero for Tea. |
| [Cost and service](../docs/screenshots/desktop-cost.jpg) | The 95% policy costs 7,030.34 versus 8,469.14 for the baseline. The savings card shows 16.99%. |

The sample contains only one category, Drinks. A single revenue bar is expected. The browser rounds savings to 17.0%.

## How the model works

The products table filters five tables through product_id. Each relationship runs from the unique product key to the matching rows. Choose category and product filters from products so they reach every related table.

| Table | One row represents | Use |
|---|---|---|
| products | A product | Names, categories and costs |
| sales_daily | A product on a historical date | Revenue and sales volume |
| forecasts | A product on a future date | Expected units |
| backtest_predictions | A product, test date and model | Forecast errors |
| inventory_recommendations | A product in the current snapshot | Stock value, coverage and purchase quantities |
| simulation_results | A product under one policy | Costs, fulfillment and shortage days |

The other CSV files are summaries for cross-checking. Loading them into the same visuals could double-count totals. The data model contains the Power Query imports and all DAX measures in [model.bim](Retail.SemanticModel/model.bim).

## Reading the measures

- **Revenue** sums daily units times daily selling price. **Stock value** uses units on hand times unit cost. These cover different time periods.
- **Forecast error** divides the sum of absolute errors by total actual demand for a single model. Format as a percentage. The historical comparison lines use the selected model for this dataset. Future dates are relative to the end of the saved sales history.
- **Savings at 95%** compares the fixed 95% policy with baseline under the same product filters. The inventory purchase list also uses a fixed 95% target.
- **Mean fill rate** averages the percentage of demand fulfilled for each product. A target is the planned probability of avoiding a shortage during replenishment. It differs from the fraction of units actually supplied.
- **Shortage days** counts product-days. Two products with shortages on one date count twice.
- **Policy comparisons** use five precomputed scenarios. Read optimized_0.975 as a 97.5% target. Costs and fill rates are blank when multiple policies would otherwise be combined into one total.

## Optional next exercise

Try changing the buffer for one product. Create a numeric parameter named Service Level from 0.90 to 0.99 in increments of 0.005. Set the default to 0.95. Add the following measure to a table alongside product name and the existing reorder point.

~~~DAX
Scenario reorder point =
SUMX(
    inventory_recommendations,
    inventory_recommendations[avg_daily_forecast] * inventory_recommendations[lead_time_days]
    + NORM.S.INV([Service Level Value]) * inventory_recommendations[sigma_daily]
      * SQRT(inventory_recommendations[lead_time_days])
)
~~~

The slider changes this measure only. The simulation and purchase list remain fixed. Small differences at 95% can arise because the CSV contains rounded inputs.
