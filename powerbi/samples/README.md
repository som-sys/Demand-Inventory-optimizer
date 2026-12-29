# Refresh-ready report snapshots

These synthetic CSV result sets come directly from the existing pipeline, with its pinned forecasting libraries. They are separate from the original raw upload samples.

- [Retail](retail/): 4 drinks, 280 days. Original inputs in [example](../../example/).
- [Home essentials](home_essentials/): 3 products, 210 days; normalized from the existing combined CSV. The three normalized raw CSVs are in [sample_inputs/home_essentials](../sample_inputs/home_essentials/).

Regenerate from the root:

```bash
python src/run_pipeline.py example --output powerbi/samples/retail
python src/run_pipeline.py powerbi/sample_inputs/home_essentials --output powerbi/samples/home_essentials
```

Power BI uses six result CSVs; the remaining files are model metrics, validation, run details and simulation summaries for reconciliation. Point DataFolder at one result folder at a time.
