# Retail demand forecasting & inventory planning

[**Open the live dashboard**](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [**Download the sample ZIP**](https://raw.githubusercontent.com/som-sys/Demand-Inventory-optimizer/main/example/retail-upload.zip) · [Use your own data](GUIDE.md) · [Power BI report](powerbi/POWERBI_GUIDE.md)

A shop has 90 packs of tea left. Its supplier takes four days to deliver. Should the buyer order today?

I built this dashboard to see how much that decision depends on the risk a shop is willing to take. It compares demand forecasts, calculates a reorder point for each product and shows what different stocking policies would have cost against past sales.

![Live dashboard showing a 28-day forecast of 3,043 units and three products due for reorder](docs/screenshots/forecast.jpg)

*Captured from the deployed Streamlit app using 1,120 synthetic daily sales records for four products. The dates follow the sample history. All costs use the same currency as the input files.*

## Try the tea example

1. Download the [sample ZIP](https://raw.githubusercontent.com/som-sys/Demand-Inventory-optimizer/main/example/retail-upload.zip) and drop it into the [app](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/). Leave it zipped. The dashboard opens automatically.
2. Select **Tea** under Products. The live run forecast 539 packs over the next 28 days.
3. Under **Inventory actions**, move the service target from **95% to 99%**. Watch the reorder point cross the 90 packs on hand.

At 95%, the trigger was 87.05 packs, so the shop could wait. At 99%, it rose to 91.24 and the suggested order became **462 packs**. The larger buffer changes *when* to order. The order quantity comes from balancing the cost of placing an order against the cost of holding stock.

![Inventory actions at 95 percent showing Tea as healthy and Coffee, Cocoa and Chai due for reorder](docs/screenshots/inventory.jpg)

## What the live run found

The app tested three forecasting methods over four consecutive 28-day windows. It selected Holt-Winters for the purchase plan based on the lowest weighted absolute percentage error (WAPE). Lower is better.

| Model | WAPE |
|---|---:|
| Holt-Winters | 9.33% |
| LightGBM | 9.83% |
| Average of four matching weekdays | 10.07% |

The model choice was close. The bigger question was whether holding less stock would cause missed sales. Over 84 simulated days, the 95% policy cost **7,030.34**, down from **8,469.14** for the baseline. Both filled all demand. The 90% policy cost another 25 less, so this sample offers little evidence that the extra buffer paid for itself.

![Live cost comparison showing holding, ordering and lost-sales costs for five inventory policies](docs/screenshots/costs.jpg)

The **17.0% reduction** is a simulation result. The sample assumes fixed supplier lead times and treats unmet demand as lost sales. The [weekly-only benchmark](example/README.md) uses a different forecast and reports 17.7%. Model fitting and library versions can also change the numbers.

## Power BI Desktop

I checked all four pages in Desktop using the same synthetic sales history. The report shows 3,043 forecast units and **16.99% simulated savings**, which the web app rounds to 17.0%.

[Executive overview](docs/screenshots/desktop-overview.jpg) · [Demand analysis](docs/screenshots/desktop-demand.jpg) · [Inventory actions](docs/screenshots/desktop-inventory.jpg) · [Cost and service](docs/screenshots/desktop-cost.jpg)

![Power BI Desktop showing the 28-day forecast, actual and predicted demand, and errors for three models](docs/screenshots/desktop-demand.jpg)

[Open the setup guide](powerbi/POWERBI_GUIDE.md) to refresh the report with your own data.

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
