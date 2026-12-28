# Forecasting UK online retail sales

[Online Retail](https://doi.org/10.24432/C5BW33) by Daqing Chen (2015), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The included [daily totals](daily.csv) are an aggregated adaptation.

The sample covers the 20 products that sold on the most days before 19 August 2011. That favours products that sell regularly. Only UK sales with a positive price and quantity count. Stock codes must have five digits, optionally followed by letters. The sample excludes cancellations and the incomplete final day. A day without a transaction counts as zero sales, even if the shop was closed or out of stock.

The sales history runs from 1 December 2010 through 8 December 2011. LightGBM won the 19 August to 15 September selection window with 73.83% WAPE. With a fresh fit every 28 days from 16 September through 8 December, LightGBM scored 76.40% WAPE versus 85.32% for the weekly average. WAPE sums absolute errors across products and days and divides by total observed units. These results measure gross sales forecasting only.

## Where the forecast missed

Just three of the 20 products accounted for nearly half the absolute error (47.28%). Stock code 22197 accounted for 23.17%, followed by 85099B (15.30%) and 84879 (8.81%). I’d start by checking those products for unusually large orders and stretches without sales.

The comparison used three rolling 28-day periods ending 15 September. The smaller LightGBM model uses Tweedie loss to accommodate zeros and large positive sales. Across those periods WAPE fell from 77.22% to 75.94% compared with the original Poisson model. On the previously published 84-day benchmark WAPE fell from 77.79% to 76.40%, but the shortfall in total predicted units grew from 19.94% to 23.92%. That larger shortfall could leave a buyer short of stock. I’d test the model on a new period of sales before using it to place orders.

From the repository root, install the [dependencies](../requirements.txt) and run `python validation/uci.py` to regenerate [metrics.csv](metrics.csv). To rebuild both files from scratch, download the [original ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and run `python validation/uci.py path/to/online.zip`. The script verifies the archive checksum first.
