# Forecasting UK online retail sales

[Online Retail](https://doi.org/10.24432/C5BW33) by Daqing Chen (2015), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The included [daily totals](daily.csv) are an aggregated adaptation.

I kept positive-price UK sales with positive quantities and five-digit stock codes with optional letter suffixes. I excluded cancellations and the incomplete final day. I chose the 20 products sold on the most distinct days before 19 August 2011. Days without transactions count as zero sales. This favours regularly sold items and cannot distinguish closures or stockouts from zero demand.

The panel covers 1 December 2010 through 8 December 2011. LightGBM won the 19 August to 15 September selection window with 73.83% WAPE. Refitting every 28 days from 16 September through 8 December gave 76.40% WAPE versus 85.32% for the weekly average. WAPE sums absolute errors across products and days and divides by total observed units. These results measure gross sales forecasting only.

## Where the forecast missed

Three stock codes account for 47.28% of absolute error across the 20 items. The largest contributors are 22197 (23.17%), 85099B (15.30%) and 84879 (8.81%). Check large orders and days without sales on these products first.

I compared settings on three rolling 28-day periods ending 15 September. The smaller LightGBM model uses Tweedie loss to accommodate zeros and large positive sales. Across those periods WAPE fell from 77.22% to 75.94% compared with the original Poisson model. On the previously published 84-day benchmark WAPE fell from 77.79% to 76.40%, but the shortfall in total predicted units grew from 19.94% to 23.92%. A fresh sales period is needed before relying on this change for purchasing.

From the repository root, install the [dependencies](../requirements.txt) and run `python validation/uci.py` to regenerate [metrics.csv](metrics.csv). To rebuild both files from scratch, download the [original ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip) and run `python validation/uci.py path/to/online.zip`. The script verifies the archive checksum first.
