# Open the retail report

You can use the web dashboard without Power BI. For the four-page Desktop report, choose **Try sample data** or upload your own files to the [live app](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/). Scroll to **Optional · Download all CSVs** and extract inventory-report.zip into a new folder. Power BI needs the forecasts and simulation results in this download. The three original input files only contain the shop’s records.

1. Download and extract the entire repository to a short local path, for example C:\Retail. Keep the report and semantic model folders together.
2. Open **powerbi/Retail.pbip** in Power BI Desktop. If your version shows a Power BI Project preview setting, enable it and restart Desktop.
3. Choose **Home → Transform data → Edit parameters**. Set **DataFolder** to the full path to your extracted results directory, without a trailing backslash. The default is C:\Retail\powerbi\data.
4. Apply the change and select **Refresh**. If prompted for file access, check that the path points to your local CSV folder. It’s normal for charts to be blank until the first refresh.
5. Check the reorder count against inventory_recommendations.csv. On Inventory actions, pick a product you know and check its stock count. Clear the filter to see the whole shop again.

If Desktop shows a pending query banner, choose **Apply changes**. When saving, choose **Don't upgrade** if offered the optional TMDL conversion to retain the repository's model.bim format. If you open the project from a long Downloads path and see a path error, move the whole repository to a shorter folder.

## Verified in Power BI Desktop

These screenshots use the four-product sample at a 95% service target. Refresh the model after setting DataFolder because the repository excludes the local Desktop cache.

| Page | What to check |
|---|---|
| [Executive overview](../docs/screenshots/desktop-overview.jpg) | All four products need an order. Stock at cost rounds to 46K. |
| [Demand analysis](../docs/screenshots/desktop-demand.jpg) | LightGBM forecasts 3,093 units. The weekly average had slightly lower error after selection. |
| [Inventory actions](../docs/screenshots/desktop-inventory.jpg) | Suggested orders are 479 Chai, 485 Cocoa, 480 Coffee and 468 Tea. |
| [Cost and service](../docs/screenshots/desktop-cost.jpg) | Simulated cost falls from 8,469.14 to 7,128.21, saving 15.83%. |

All four products are drinks, so the category chart has just one bar. Unit fill gives each unit the same weight. Product fill gives each product with demand the same weight, whether it sold one pack or a thousand.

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

Use the remaining CSVs to check your totals. Adding those summaries to the same charts can count sales twice. The data model contains the Power Query imports and all DAX measures in [model.bim](Retail.SemanticModel/model.bim).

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

The slider only changes this measure. Your simulated costs and purchase list stay the same. At 95%, you may see a small difference because the CSV rounds the inputs.
