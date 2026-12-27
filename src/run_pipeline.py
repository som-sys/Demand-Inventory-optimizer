"""Validate a dataset and prepare Power BI tables."""
from pathlib import Path
import argparse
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
    future = F.future_models(df, products)
    future = future[future.model.isin(bt.model.unique())].copy()
    bt = bt[bt.model.isin(future.model.unique())].copy()
    overall, per_prod = F.summarize(bt)
    print(overall.round(2).to_string(index=False))
    best = overall.iloc[0].model
    print(f"  -> best model by WAPE: {best}")

    # per-product forecast error spread (daily) from out-of-sample errors of the best model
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
        "best_model": best, "backtest_WAPE": round(overall.iloc[0].WAPE, 2),
        "naive_WAPE": round(overall[overall.model == "snaive_wk"].WAPE.iloc[0], 2),
        "baseline_fill_rate": base.fill_rate, "optimized_fill_rate": opt.fill_rate,
        "baseline_total_cost": base.total_cost, "optimized_total_cost": opt.total_cost,
        "cost_change_pct": round((opt.total_cost - base.total_cost) / base.total_cost * 100, 1),
        "baseline_stockout_days": base.stockout_days, "optimized_stockout_days": opt.stockout_days,
    }])

    bt["selected_model"] = (bt.model == best).astype(int)
    history = sales.merge(products[["product_id", "product_name", "category"]], on="product_id")
    out = {
        "products": products, "sales_daily": sales, "forecasts": fc,
        "backtest_predictions": bt, "model_metrics": overall,
        "model_metrics_by_product": per_prod, "inventory_recommendations": rec,
        "simulation_results": sim, "service_level_tradeoff": trade, "impact_summary": summary,
    }
    out["forecasts_by_model"] = future.round(2)
    out["sales_daily"] = history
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
