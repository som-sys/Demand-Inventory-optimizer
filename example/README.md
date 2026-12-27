# Sample shop and weekly benchmark

[Download the three inputs as a ZIP](retail-upload.zip) · [Return to the dashboard walkthrough](../README.md)

The [generator](../sample.py) uses a fixed random seed to create 280 days of sales for Tea, Coffee, Cocoa and Chai. The ZIP contains exactly the three input CSVs in this folder. The results directory contains a separate benchmark and should stay out of uploads.

## Reproduce the weekly comparison

From the repository root, with the project dependencies installed, run

```bash
python src/run_pipeline.py example --weekly-only --output outputs
python compare.py
```

The script compares two forecasts on the same dates. Copying the sales figure from 28 days earlier gave **12.42% WAPE**. Averaging four matching weekdays gave **10.07%**.

![Cost and inventory comparison for the weekly baseline experiment](../results.png)

| Policy | Total cost | Average inventory in units | Product-days short |
|---|---:|---:|---:|
| Rule of thumb | 8,469.14 | 998.95 | 0 |
| Weekly forecast at 95% | 6,966.58 | 918.47 | 0 |

This experiment cut simulated costs by 17.7%. The [live dashboard](../README.md) compares multiple models before deciding which forecast to use. Omit `--weekly-only` to run that comparison locally.

[Backtest predictions](results/backtest_predictions.csv) · [Forecast metrics](results/model_metrics.csv) · [Policy comparison](results/service_level_tradeoff.csv)
