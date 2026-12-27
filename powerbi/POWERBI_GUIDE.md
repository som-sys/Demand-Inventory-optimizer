# Power BI Build Guide (≈ 2–3 hours)

The pipeline already exports clean CSVs to `powerbi/data/`. A `.pbix` file can't be generated from code,
so you build the report in Power BI Desktop by following these steps.

## 1. Load data
**Get Data → Text/CSV** for each file in `powerbi/data/`:
`products, sales_daily, forecasts, backtest_predictions, model_metrics, inventory_recommendations,
simulation_results, service_level_tradeoff, impact_summary`.
(Or **Get Data → MySQL database** if you loaded the data into MySQL.)
In Power Query make sure `date` columns are **Date** type.

## 2. Model
- Create a Date table:  `Date = CALENDARAUTO()` → mark as date table.
- Relationships (all one-to-many, single direction):
  - `products[product_id]` → `sales_daily`, `forecasts`, `backtest_predictions`, `inventory_recommendations`, `simulation_results`
  - `Date[Date]` → `sales_daily[date]`, `forecasts[date]`, `backtest_predictions[date]`
- Filter `backtest_predictions[model]` with a page-level filter = best model (or add a slicer).

## 3. What-if parameter
Modeling → New parameter → Numeric range: **Service Level**, 0.90 to 0.99, increment 0.005, default 0.95.
This creates `Service Level Value`.

## 4. DAX measures
```DAX
Units Sold = SUM(sales_daily[units_sold])
Revenue = SUMX(sales_daily, sales_daily[units_sold] * sales_daily[price])

-- Forecast accuracy (backtest)
Actual (Backtest)   = SUM(backtest_predictions[actual])
Forecast (Backtest) = SUM(backtest_predictions[forecast])
WAPE % =
DIVIDE(
    SUMX(backtest_predictions, ABS(backtest_predictions[actual] - backtest_predictions[forecast])),
    [Actual (Backtest)]
) * 100
Forecast Bias % = DIVIDE([Forecast (Backtest)] - [Actual (Backtest)], [Actual (Backtest)]) * 100

-- Next 28 days
Forecast Next 28d = SUM(forecasts[forecast])
Forecast Lower = SUM(forecasts[forecast_lower])
Forecast Upper = SUM(forecasts[forecast_upper])

-- Inventory (recomputed live from the service-level slider)
Z Value = NORM.S.INV([Service Level Value])
Safety Stock (Live) =
SUMX(inventory_recommendations,
     [Z Value] * inventory_recommendations[sigma_daily] * SQRT(inventory_recommendations[lead_time_days]))
Reorder Point (Live) =
SUMX(inventory_recommendations,
     inventory_recommendations[avg_daily_forecast] * inventory_recommendations[lead_time_days]
     + [Z Value] * inventory_recommendations[sigma_daily] * SQRT(inventory_recommendations[lead_time_days]))
Products To Reorder =
COUNTROWS(FILTER(inventory_recommendations,
    inventory_recommendations[inventory_position] <=
    inventory_recommendations[avg_daily_forecast] * inventory_recommendations[lead_time_days]
    + [Z Value] * inventory_recommendations[sigma_daily] * SQRT(inventory_recommendations[lead_time_days])))
Overstock Value = SUM(inventory_recommendations[excess_value])
Avg Days of Cover = AVERAGE(inventory_recommendations[days_of_cover])
Stockout Risk % = AVERAGE(inventory_recommendations[stockout_prob_lead_time])

-- Simulation / impact
Total Cost = SUM(simulation_results[total_cost])
Fill Rate % = AVERAGE(simulation_results[fill_rate])
Cost Saving vs Baseline % =
VAR base = CALCULATE([Total Cost], simulation_results[policy] = "baseline")
VAR opt  = CALCULATE([Total Cost], simulation_results[policy] = "optimized_0.950")
RETURN DIVIDE(base - opt, base)
```
> Note: measures like `Products To Reorder` use row-level conditions, so keep them in a visual that
> filters by product (card or table) — they will not need a relationship to the parameter.

## 5. Report pages
| Page | Visuals |
|---|---|
| **1. Executive Summary** | KPI cards: WAPE %, Fill Rate %, Cost Saving %, Products To Reorder, Overstock Value · bar chart of status counts · top-10 stockout-risk table |
| **2. Forecast Explorer** | Product slicer · line chart (Actual vs Backtest forecast) · line + band chart for next-28-day forecast with Lower/Upper · model comparison bar (WAPE by model from `model_metrics`) |
| **3. Inventory Actions** | Table: product, on_hand, reorder_point, safety_stock, eoq, days_of_cover, status (conditional formatting: red = Reorder now, amber = Overstock) · **Service Level slider** · scatter: days_of_cover vs stockout probability |
| **4. Cost Trade-off** | Stacked column (holding / ordering / stockout cost) by policy from `service_level_tradeoff` · line: fill rate vs total cost · text box with the 3 key insights |

## 6. Polish
- Drill-through from a category to its products.
- Tooltips showing the forecast band.
- Consistent theme; a title bar; "How to read this" text box on each page.
- Publish to Power BI Service → screenshot each page for your README.
