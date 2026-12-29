# Retail Intelligence — Demand Forecasting & Inventory Planning with Power BI

[**Open the live dashboard**](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [**Download the sample ZIP**](https://raw.githubusercontent.com/som-sys/Demand-Inventory-optimizer/main/example/retail-upload.zip) · [Use your own data](GUIDE.md) · [Download the PBIX](powerbi/Demand-Inventory-Optimizer.pbix) · [Power BI guide](powerbi/POWERBI_GUIDE.md)

## Power BI business intelligence report

The main analytics deliverable is a six-page [Power BI Desktop report (.pbix)](powerbi/Demand-Inventory-Optimizer.pbix), with 43 visuals, a saved retail sample model and a version-controlled [PBIP project](powerbi/Retail.pbip). The existing Python engine supplies forecasts and simulation data; SQL validates business totals. The intended presentation emphasis is Power BI (75%), Python (15%) and SQL (10%) — a portfolio positioning target, not a measured code or runtime split.

| Report page | Business question |
|---|---|
| Executive overview | How are sales and stock performing? |
| Demand analysis | What demand should we expect next? |
| Inventory actions | What needs replenishment at the selected service target? |
| Product performance | Which products drive revenue and estimated margin? |
| Procurement planning | What should we buy given lead times and current inventory? |
| Cost and service | How do simulated policies compare on cost and service? |

The project contains a star-schema semantic model, Power Query, DAX measures, two ready-to-refresh sample result sets and offline design previews. [Setup and verification](powerbi/POWERBI_GUIDE.md) · [DAX](powerbi/MEASURES.dax) · [SQL checks](sql/powerbi_reconciliation.sql) · [Sample data](powerbi/samples/README.md).

### Power BI Desktop screenshots

Captured from the actual refreshed six-page Power BI Desktop report using the included synthetic retail data. The figures are sample results, not real business outcomes.

| Executive overview | Demand analysis |
|---|---|
| ![Executive overview](powerbi/desktop-01-executive-overview.webp) | ![Demand analysis](powerbi/desktop-02-demand-analysis.webp) |
| **Inventory actions** | **Product performance** |
| ![Inventory actions](powerbi/desktop-03-inventory-actions.webp) | ![Product performance](powerbi/desktop-04-product-performance.webp) |
| **Procurement planning** | **Cost and service** |
| ![Procurement planning](powerbi/desktop-05-procurement-planning.webp) | ![Cost and service](powerbi/desktop-06-cost-and-service.webp) |

**Sample findings:** historical revenue 3,310,900; 3,093 expected units over 28 days; 10.02% selected-model holdout WAPE; four products flagged for reorder at the 95% target; and 15.83% lower simulated inventory policy cost.

**Verification status:** the owner opened and refreshed the retail sample in Power BI Desktop and captured all six populated pages. The saved PBIX was inspected for package integrity, its embedded data model, six report pages and 43 visuals. Individual DAX calculations and slicer interactions have not been independently tested in Desktop; the home essentials refresh remains to be checked. To refresh on another PC, update the DataFolder parameter to the local sample export directory. The [offline previews](powerbi/previews/) and older four-page captures remain historical design references.

## Original forecasting and app workflow

A shop has 90 packs of tea left. Its supplier takes four days to deliver. Should the buyer order today?

The answer depends on how much risk the shop is willing to take. The dashboard uses past sales to estimate how much tea will sell before the next delivery, then adds a buffer for busier days.

With a 95% service target, the answer is **yes, order today**. Those 90 packs put the shop just below its reorder point of about 90.6. Choose **Try sample data** in the dashboard to see what the shop should order for all four products.

## Dashboard and input files

The public dashboard accepts a CSV, workbook or ZIP and offers the built-in four-product shop. The example consists of three linked synthetic tables:

| File | Role |
|---|---|
| [sales_daily.csv](example/sales_daily.csv) | 280 days of product-level sales |
| [products.csv](example/products.csv) | Product, supplier, price and cost parameters |
| [inventory_snapshot.csv](example/inventory_snapshot.csv) | Current stock and incoming stock |

Use the [sample ZIP](example/retail-upload.zip) to load all three tables together. After processing, filter by category and product, explore the 28-day forecast, adjust the service target and download the Excel report.

![Current public Streamlit dashboard and demand forecast](assets/screenshots/live-demand-forecast.jpg)

![Current inventory recommendations in the local app](assets/screenshots/inventory-actions.png)

![Current cost and service policy comparison in the local app](assets/screenshots/policy-comparison.png)

The first screenshot is from the live public application, and the remaining two show the current running local application using the same included synthetic data. The older screenshots remain in the repository for historical reference.

### Another sample: home essentials

[**Download the combined CSV**](https://raw.githubusercontent.com/som-sys/Demand-Inventory-optimizer/main/example/home_essentials_combined.csv) · [View the file](example/home_essentials_combined.csv)

This synthetic shop contains 630 product-day rows across 210 days for dishwashing liquid, laundry detergent and paper towels. Sales, prices, promotion flags, product costs, supplier lead times and the stock snapshot are included in one CSV. Upload this file by itself; the app separates the three input tables automatically.

The live dashboard produced 84 forecast rows (28 days for each of three products), forecast 1,390 units, recommended an immediate reorder for one product and showed a 24.4% simulated cost saving at the 95% service target. These are results for this synthetic example only, not real retail savings.

![Live home essentials CSV forecast and inventory dashboard](assets/screenshots/home-essentials-forecast.jpg)

## How well does it forecast?

The first 28 days of the backtest decide which model the shop will use. The app refits the models before each of the next three 28-day periods. The table covers only those last 84 days. WAPE measures total absolute error as a percentage of units sold. Lower is better.

| Sales history | Weekly average | Damped Holt-Winters | LightGBM |
|---|---:|---:|---:|
| [Synthetic shop](example/README.md) | **9.96%** | 10.34% | 10.02% |
| [UCI Online Retail](validation/README.md) | 85.32% | 119.02% | **76.40%** |

On real sales, LightGBM beat the weekly average by 8.92 percentage points. Even so, it predicted about 24% fewer units than customers actually bought. I’d double-check large orders before placing them.

## What happened to inventory?

In the sample shop, LightGBM narrowly beat the weekly average in the first period (10.31% versus 10.43% WAPE). The weekly average pulled ahead later. The simulation sticks with LightGBM because the buyer wouldn’t have known that when placing the orders.

Both approaches covered every sale in the simulation. At a 95% service target, the LightGBM plan cost 7,128.21 compared with 8,469.14 for the shop’s usual rule, a saving of 15.83%. The UCI dataset lacks the stock and supplier records needed to check whether a real shop would save that much.

![Historical four-page Power BI Desktop cost comparison at four service targets](docs/screenshots/desktop-cost.jpg)

The [weekly-only benchmark](example/README.md) saved even more on the same dates, cutting simulated costs by 17.7%.

## Reproduce the results

To keep forecasts consistent across machines, the project pins library versions, fixes the Holt-Winters coefficients and runs LightGBM in deterministic mode on one thread. The [checks](.github/workflows/tests.yml) run on Windows and Linux with Python 3.12 and 3.14. They require the same model choices and allow 0.01 percentage point of WAPE variation for floating-point differences.

After installing dependencies, run `python -m pip install pytest` and `python -m pytest -q -W error`.

## Run locally

Python 3.12 is one of the versions covered by [continuous integration](.github/workflows/tests.yml). Open the project folder, activate your virtual environment and run the following commands.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app/streamlit_app.py
```

You can check daily forecasts against past performance, review sales and compare the cost of different ordering rules in your browser. You can also download the Excel report or save daily forecasts as a CSV. The [Power BI Desktop project](powerbi/Retail.pbip) uses the same exported data for the primary six-page report.

## Explore the project

| Goal | Start here |
|---|---|
| Upload a CSV, Excel workbook or ZIP | [Input guide](GUIDE.md) and [blank templates](templates/) |
| Follow the numbers from upload to recommendation | [Pipeline](src/run_pipeline.py), [forecasts](src/forecast.py) and [inventory logic](src/inventory.py) |
| Change the web interface | [Upload page](app/streamlit_app.py) and [dashboard](src/dashboard.py) |
| Review the data model and DAX | [Power BI guide](powerbi/POWERBI_GUIDE.md) and [semantic model](powerbi/Retail.SemanticModel/model.bim) |
| Query the results | [SQL analysis](sql/analysis_queries.sql) and [database setup](GUIDE.md#command-line) |
| Reproduce the benchmark or run tests | [Sample walkthrough](example/README.md) and [test suite](tests/) |

Try the public demo with the sample shop. If your sales records are confidential, run the app locally in an approved environment.
