# Retail Intelligence | Power BI Desktop

This six-page Power BI Project is the primary analyst-facing deliverable. Python still runs the original forecast and simulation; SQL helps reconcile the output. This upgrade adds report definitions and a semantic model, **not a verified Desktop render or PBIX**. The existing four-page Desktop screenshots are historical, not evidence that the six-page version has been opened.

## Open and refresh

1. Extract the entire repo to a short path such as `C:\Retail`. Install current Power BI Desktop on Windows.
2. Open [Retail.pbip](Retail.pbip). If prompted, enable the Power BI Project preview feature; leave model.bim format unchanged if asked to convert to TMDL.
3. Home → Transform data → Edit parameters: set **DataFolder** to the full path to [samples/retail](samples/retail/) or [samples/home_essentials](samples/home_essentials/), without a trailing backslash. Both contain actual pipeline exports.
4. Apply changes and Refresh. If desired, View → Themes → Browse for themes → [RetailTheme.json](RetailTheme.json). The theme is provided for manual import, not claimed to be embedded.
5. If needed, mark Calendar as the date table using Calendar[Date]. Verify the measures using the checkpoints below. Use Ctrl+S to save the project, then File → Save as → Power BI report (.pbix), where offered by Desktop. Capture screenshots after refresh and compare to the offline previews.
6. For your own data, run the original Python pipeline or use the full CSV download from the existing [Streamlit app](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/). Change DataFolder to the extracted results folder. Do not point Power BI at the raw input folder.

## Six report pages

| Page | Decision | Main analysis |
|---|---|---|
| Executive overview | What needs attention? | Historical revenue, stock at cost, reorder count, monthly revenue, status and category scorecard |
| Demand analysis | How much demand and how uncertain? | 28-day selected forecast, summed bounds, actual vs prediction, holdout WAPE and bias |
| Inventory actions | What should we replenish? | Disconnected service target selector, dynamic safety stock, reorder point and order units |
| Product performance | Which products drive revenue? | Product sales, estimated gross profit/margin, promo share and revenue ABC |
| Procurement planning | What do we need to buy? | Purchase value, incoming stock, lead-time demand and order quantities at 95% |
| Cost and service | What did alternative policies cost? | Five fixed simulated scenarios, cost breakdown, unit/product fill and shortage product-days |

## Semantic model

[model.bim](Retail.SemanticModel/model.bim) stores the actual relationships, imported tables, M partitions and DAX. [Power Query sources](queries/) and [DAX measures](MEASURES.dax) are readable counterparts.

```mermaid
flowchart LR
  P[products: unique product_id] --> S[sales_daily]
  P --> F[forecasts]
  P --> B[backtest_predictions]
  P --> I[inventory_recommendations]
  P --> T[simulation_results]
  C[Calendar: unique Date] --> S
  C --> F
  C --> B
  H[Service target: disconnected] -. DAX only .-> I
```

- Products is the shared dimension; one-to-many, single-direction filters. Each date-bearing fact also joins the contiguous calendar generated in Power Query from sales, backtest and forecast dates.
- Inventory is a snapshot per product, not a time series. Simulation grain is SKU × policy over 84 days; there is no calendar relationship. Backtest grain is SKU × date × model. Forecasts are the selected model only, SKU × future date. Sales grain is SKU × historical date.
- Use product/category dimension fields to filter all fact tables. Redundant fact labels are hidden; import columns stay compatible with existing exports.
- No supplier ID, shipment date, order history or delivery score exists in the source. Procurement analysis uses product-level lead time, incoming stock and purchase estimates. It cannot establish supplier rankings or on-time performance.
- DataFolder is a required M parameter. Each CSV is promoted and explicitly typed using en-US. Calendar and Service target are generated tables, not files.
- [SQL reconciliation](../sql/powerbi_reconciliation.sql) separately checks product economics, procurement, fixed policies and holdout accuracy.

## DAX behavior and limitations

Revenue = units × recorded selling price. Estimated COGS uses the current product cost, so margins are estimates, excluding overhead, freight, discount allocation and historical cost changes. ABC groups products by cumulative revenue **before** each tied revenue group (A below 80%, B below 95%, C otherwise) within the selected universe. Promo share is descriptive, not causal lift.

Forecast WAPE divides absolute error by real holdout units for one model; selected WAPE and bias filter the validation-selected model. Bounds add up the individual SKU bounds, not a calibrated portfolio prediction interval.

Select **one** service target in the inventory slicer (90–99% in 0.5 pp steps); no/multiple selections default to 95%. DAX recomputes safety stock and reorder point from the pipeline's rounded demand and uncertainty estimates. The DAX order plan mirrors the original formula; rounding can shift borderline quantities/status. Fixed snapshot status and fixed policy savings are unchanged by this slicer. EOQ is retained from the original pipeline. Live metrics are not new simulation results.

Procurement values use fixed 95% recommendations × current unit cost. Stock value uses on-hand stock only. Cost comparisons are **synthetic simulated** lost-sale, holding and ordering costs, not verified company savings. Product fill is the simple mean among products with demand; unit fill weights by demand. Shortage days count product-days rather than calendar days. Avoid summing policy results across scenarios.

## Validation and screenshots

| Check | Retail sample | Home essentials sample |
|---|---:|---:|
| Selected model | LightGBM | Weekly average |
| Holdout WAPE | 10.02% | 14.14% |
| Baseline simulated cost | 8,469.14 | 4,594.45 |
| 95% simulated cost | 7,128.21 | 3,473.42 |
| 95% savings (approx.) | 15.83% | 24.40% |

Both output sets were generated using the pinned original forecasting dependencies. CSVs are synthetic samples. Verify product filters, both data sets, all six pages, service-target changes, and export to PBIX in Desktop before representing this upgrade as Desktop-verified.

**Offline data-based design previews (not Desktop screenshots):** [Executive](previews/01-executive.png) · [Demand](previews/02-demand.png) · [Inventory](previews/03-inventory.png) · [Products](previews/04-products.png) · [Procurement](previews/05-procurement.png) · [Cost](previews/06-cost.png).

Existing previously captured four-page Desktop screenshots remain in [docs/screenshots](../docs/screenshots/). Do not substitute previews for new screenshots during a portfolio review.
