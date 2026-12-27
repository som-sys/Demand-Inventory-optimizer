"""One command runs everything:  python src/run_pipeline.py"""
import sys, time
import pandas as pd
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from config import *
import generate_data, forecast as F, inventory as I, db


def main():
    t0 = time.time()
    if not (DATA_DIR / "sales_daily.csv").exists():
        print("[0] generating synthetic data"); generate_data.main()
    sales = pd.read_csv(DATA_DIR / "sales_daily.csv", parse_dates=["date"])
    products = pd.read_csv(DATA_DIR / "products.csv")
    print(f"[1] data: {len(sales):,} rows, {products.shape[0]} products, {sales.date.min().date()} -> {sales.date.max().date()}")

    print("[2] features + rolling-origin backtest")
    df = F.make_features(sales, products)
    bt = F.run_backtest(df, products)
    overall, per_prod = F.summarize(bt)
    print(overall.round(2).to_string(index=False))
    best = overall.iloc[0].model
    print(f"  -> best model by WAPE: {best}")

    # per-product forecast error spread (daily) from out-of-sample errors of the best model
    b = bt[bt.model == best]
    sigma = (b.assign(e=b.actual - b.forecast).groupby("product_id").e.std()
             .rename("sigma_daily").reset_index())

    print("[3] final 28-day forecast")
    fc = F.final_forecast(df, products, best, sigma)

    print("[4] inventory recommendations")
    snap = I.make_snapshot(sales, products, DATA_DIR / "inventory_snapshot.csv")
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

    history = sales.merge(products[["product_id", "product_name", "category"]], on="product_id")
    out = {
        "products": products, "sales_daily": sales, "forecasts": fc,
        "backtest_predictions": bt, "model_metrics": overall,
        "model_metrics_by_product": per_prod, "inventory_recommendations": rec,
        "simulation_results": sim, "service_level_tradeoff": trade, "impact_summary": summary,
    }
    for name, d in out.items():
        d.to_csv(OUT_DIR / f"{name}.csv", index=False)
        if name != "sales_daily":
            d.to_csv(PBI_DIR / f"{name}.csv", index=False)
    history.to_csv(PBI_DIR / "sales_daily.csv", index=False)

    print("[6] database")
    db.load_tables(out)
    print("\nIMPACT SUMMARY"); print(summary.T.to_string(header=False))
    print(f"\nDone in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
