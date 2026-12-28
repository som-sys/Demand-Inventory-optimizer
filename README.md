# Retail demand forecasting & inventory planning

[**Open the live dashboard**](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [**Download the sample ZIP**](https://raw.githubusercontent.com/som-sys/Demand-Inventory-optimizer/main/example/retail-upload.zip) · [Use your own data](GUIDE.md) · [Power BI report](powerbi/POWERBI_GUIDE.md)

A shop has 90 packs of tea left. Its supplier takes four days to deliver. Should the buyer order today?

I built this dashboard to see how much that decision depends on the risk a shop is willing to take. It compares demand forecasts, calculates a reorder point for each product and shows what different stocking policies would have cost against past sales.

At a 95% service target, order today. The shop has 90 packs and the reorder point is 90.61. Open the dashboard and click **Try sample data** to see the purchase list for all four products.

## How well does it forecast?

The first 28-day window selects one model for the shop. I then refit it before each of three later 28-day windows. The table shows errors on those 84 days only. Lower WAPE is better.

| Sales history | Weekly average | Damped Holt-Winters | LightGBM |
|---|---:|---:|---:|
| [Synthetic shop](example/README.md) | **9.96%** | 10.34% | 10.02% |
| [UCI Online Retail](validation/README.md) | 85.32% | 119.02% | **76.40%** |

LightGBM improved on the weekly average by 8.92 percentage points on real sales, but it still underpredicted total sales by about 24%. I would review large orders manually before using these forecasts for purchasing.

## What happened to inventory?

For the synthetic shop, LightGBM won the selection window (10.31% versus 10.43% WAPE). The weekly average did slightly better on the later dates. I kept the original decision so the simulation reflects what the buyer knew at the time.

At a 95% target the LightGBM plan reduced simulated cost from 8,469.14 to 7,128.21 (15.83%). Both policies filled all units requested. UCI has no inventory or supplier records to verify these savings.

![Power BI cost comparison at four service targets](docs/screenshots/desktop-cost.jpg)

The [weekly-only benchmark](example/README.md) saved 17.7% on the same dates. In this case the simpler approach was cheaper.

## Reproduce the results

The forecasting libraries are pinned. Every environment uses the same fixed coefficients for Holt-Winters and deterministic single-threaded LightGBM. The [checks](.github/workflows/tests.yml) run on Windows and Linux with Python 3.12 and 3.14. They require the same model choices and allow 0.01 percentage point of WAPE variation for floating-point differences.

After installing dependencies, run `python -m pip install pytest` and `python -m pytest -q -W error`.

## Run locally

Use Python 3.12, the version used in [continuous integration](.github/workflows/tests.yml). From the repository root, activate a virtual environment and run

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/streamlit_app.py
```

The browser dashboard includes daily predictions, historical accuracy, sales, stock recommendations and policy costs. Excel and CSV downloads are optional. The [Power BI Desktop project](powerbi/Retail.pbip) uses the same exported data for a separate four-page report.

## Explore the project

| Goal | Start here |
|---|---|
| Bring a CSV, Excel workbook or ZIP | [Input guide](GUIDE.md) and [blank templates](templates/) |
| Follow the numbers from upload to recommendation | [Pipeline](src/run_pipeline.py), [forecasts](src/forecast.py) and [inventory logic](src/inventory.py) |
| Change the web interface | [Upload page](app/streamlit_app.py) and [dashboard](src/dashboard.py) |
| Review the data model and DAX | [Power BI guide](powerbi/POWERBI_GUIDE.md) and [semantic model](powerbi/Retail.SemanticModel/model.bim) |
| Query the results | [SQL analysis](sql/analysis_queries.sql) and [database setup](GUIDE.md#command-line) |
| Reproduce the benchmark or run tests | [Sample walkthrough](example/README.md) and [test suite](tests/) |

Use the synthetic sample on the public demo. For confidential business data, run the project locally in an environment approved for that data.
