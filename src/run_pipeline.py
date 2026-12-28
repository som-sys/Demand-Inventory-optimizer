"""Validate a dataset and prepare Power BI tables."""
from pathlib import Path
import argparse
import platform
from importlib.metadata import version
import pandas as pd
import forecast as F
import inventory as I
from inputs import NAMES, read_inputs
from config import PBI_DIR, DEFAULT_SERVICE_LEVEL, SIM_FOLDS


def analyze(files, weekly_only=False):
    products, sales, snap = read_inputs(files)
    print("[2] features + rolling-origin backtest")
    df = F.make_features(sales, products)
    df.attrs["weekly_only"] = weekly_only
    bt = F.run_backtest(df, products)
    best, validation = F.select_model(bt)
    future = F.future_models(df, products)
    future = future[future.model.isin(bt.model.unique())].copy()
    if set(future.model) != set(bt.model):
        raise ValueError("The forecast must include every validation model.")
    test = bt[bt.fold > 0].copy()
    overall, per_prod = F.summarize(test)
    print("Holdout metrics")
    print(overall.round(2).to_string(index=False))
    selected = overall.loc[overall.model == best].iloc[0]
    print(f"  -> model selected on validation: {best}")

    # Estimate each product’s daily uncertainty from the selected model’s past forecast errors.
    b = bt[bt.model == best]
    sigma = (b.assign(e=b.actual - b.forecast).groupby("product_id").e.std()
             .rename("sigma_daily").reset_index())

    print("[3] final 28-day forecast")
    fc = F.final_forecast(df, products, best, sigma, predictions=future)

    print("[4] inventory recommendations")

    rec = I.build_recommendations(fc, sigma, products, snap)

    print("[5] policy simulation (baseline vs forecast-driven)")
    sim = I.run_simulation(bt, best, products, sales, SIM_FOLDS)
    trade = I.tradeoff_table(sim)
    print(trade[["policy", "fill_rate", "stockout_days", "holding_cost", "ordering_cost", "stockout_cost", "total_cost"]].to_string(index=False))

    base = trade[trade.policy == "baseline"].iloc[0]
    opt = trade[trade.policy == f"optimized_{DEFAULT_SERVICE_LEVEL:.3f}"].iloc[0]
    summary = pd.DataFrame([{
        "best_model": best, "backtest_WAPE": round(selected.WAPE, 2),
        "naive_WAPE": round(overall[overall.model == "snaive_wk"].WAPE.iloc[0], 2),
        "baseline_fill_rate": base.fill_rate, "optimized_fill_rate": opt.fill_rate,
        "baseline_total_cost": base.total_cost, "optimized_total_cost": opt.total_cost,
        "cost_change_pct": round((opt.total_cost - base.total_cost) / base.total_cost * 100, 1) if base.total_cost else None,
        "baseline_stockout_days": base.stockout_days, "optimized_stockout_days": opt.stockout_days,
    }])

    test["selected_model"] = (bt.model == best).astype(int)
    history = sales.merge(products[["product_id", "product_name", "category"]], on="product_id")
    out = {
        "products": products, "sales_daily": sales, "forecasts": fc,
        "backtest_predictions": test, "model_metrics": overall,
        "model_metrics_by_product": per_prod, "inventory_recommendations": rec,
        "simulation_results": sim, "service_level_tradeoff": trade, "impact_summary": summary,
    }
    out["forecasts_by_model"] = future.round({"forecast": 2})
    out["sales_daily"] = history
    out["validation_metrics"] = validation
    out["run_details"] = pd.DataFrame([dict(
        python=platform.python_version(), platform=platform.system(),
        sklearn=version("scikit-learn"), pandas=version("pandas"), numpy=version("numpy"), scipy=version("scipy"),
        lightgbm=version("lightgbm") if "lightgbm" in bt.model.unique() else "excluded",
        holt_winters="fixed additive 0.3/0.1/0.2, damping 0.9" if not weekly_only else "excluded",
        selection_start=bt.date.min(), evaluation_start=test.date.min(),
        evaluation_end=test.date.max(), selected=best)])
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--weekly-only", action="store_true")
    parser.add_argument("--output", type=Path, default=PBI_DIR)
    parser.add_argument("--database", action="store_true")
    args = parser.parse_args()
    if args.folder.resolve() == args.output.resolve():
        parser.error("Choose separate input and output folders.")
    try:
        out = analyze({n: args.folder / (n + ".csv") for n in NAMES}, args.weekly_only)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    args.output.mkdir(parents=True, exist_ok=True)
    for name, table in out.items():
        table.to_csv(args.output / (name + ".csv"), index=False)
    if args.database:
        import db
        db.load_tables(out)
    print("Refresh Power BI from", args.output)


if __name__ == "__main__":
    main()
