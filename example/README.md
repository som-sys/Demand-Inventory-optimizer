# Sample shop and weekly benchmark

[Download the three inputs as a ZIP](retail-upload.zip) · [Return to the dashboard walkthrough](../README.md)

The sample shop sells Tea, Coffee, Cocoa and Chai. The [generator](../sample.py) uses a fixed seed so you get the same 280 days of sales each time. Upload the ZIP as it is. It contains the three input CSVs and leaves out the benchmark results.

## Reproduce the weekly comparison

Once you’ve installed the dependencies, run these commands from the project folder.

```bash
python src/run_pipeline.py example --weekly-only --output outputs
python compare.py
```

For a Monday forecast, should you copy sales from the Monday 28 days earlier or average four past Mondays? Across all days in the test, copying one day gave **12.29% WAPE**. Averaging four matching weekdays brought that down to **9.96%**.

![Cost and inventory comparison for the weekly baseline experiment](../results.png)

| Policy | Total cost | Average inventory in units | Product-days short |
|---|---:|---:|---:|
| Rule of thumb | 8,469.14 | 998.95 | 0 |
| Weekly forecast at 95% | 6,966.58 | 918.47 | 0 |

The weekly average cut simulated costs by 17.7% without running out of stock. You’ll see a different figure on the [live dashboard](../README.md) because it compares several models before choosing one. Leave out `--weekly-only` to run that comparison locally.

[Backtest predictions](results/backtest_predictions.csv) · [Forecast metrics](results/model_metrics.csv) · [Policy comparison](results/service_level_tradeoff.csv)
