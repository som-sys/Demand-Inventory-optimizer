# Forecasting UK online retail sales

[Online Retail](https://doi.org/10.24432/C5BW33) by Daqing Chen (2015), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The included [daily totals](daily.csv) are an aggregated adaptation.

I kept positive-price UK sales with positive quantities and five-digit stock codes with optional letter suffixes. I excluded cancellations and the incomplete final day. I chose the 20 products sold on the most distinct days before 19 August 2011. Days without transactions count as zero sales. This favours regularly sold items and cannot distinguish closures or stockouts from zero demand.

The panel covers 1 December 2010 through 8 December 2011. LightGBM won the 19 August to 15 September selection window with 73.62% WAPE. Refitting every 28 days from 16 September through 8 December gave 77.79% WAPE versus 85.32% for the weekly average. WAPE sums absolute errors across products and days and divides by total observed units. These results measure gross sales forecasting only.

From the repository root, install the [dependencies](../requirements.txt) and run `python validation/uci.py` to regenerate [metrics.csv](metrics.csv). To rebuild both files from scratch, download the [original ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and run `python validation/uci.py path/to/online.zip`. The script verifies the archive checksum first.
