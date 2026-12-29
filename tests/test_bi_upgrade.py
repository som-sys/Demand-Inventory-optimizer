"""Static model checks and reproducible sample/SQL reconciliation; no Desktop engine."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
BI = ROOT / "powerbi"
MODEL = json.loads((BI / "Retail.SemanticModel/model.bim").read_text())["model"]


def test_star_and_power_query():
    names = {t["name"] for t in MODEL["tables"]}
    assert names == {"products", "sales_daily", "forecasts", "backtest_predictions", "inventory_recommendations", "simulation_results", "Calendar", "Service target"}
    rels = {(r["fromTable"], r["fromColumn"], r["toTable"], r["toColumn"]) for r in MODEL["relationships"]}
    assert rels == {(t, "product_id", "products", "product_id") for t in names - {"products", "Calendar", "Service target"}} | {
        (t, "date", "Calendar", "Date") for t in ("sales_daily", "forecasts", "backtest_predictions")}
    for t in MODEL["tables"]:
        source = "\n".join(t["partitions"][0]["source"]["expression"]) + "\n"
        assert (BI / "queries" / (t["name"].replace(" ", "_") + ".m")).read_text() == source


@pytest.mark.parametrize("sample", ["retail", "home_essentials"])
def test_sample_sql_reconciliation(sample):
    folder = BI / "samples" / sample
    tables = {t["name"]: pd.read_csv(folder / (t["name"] + ".csv")) for t in MODEL["tables"] if t["name"] not in {"Calendar", "Service target"}}
    ids = set(tables["products"].product_id)
    assert len(ids) == len(tables["products"])
    for name, df in tables.items():
        assert set(df.product_id) == ids, name
    assert not tables["sales_daily"].duplicated(["date", "product_id"]).any()
    assert not tables["forecasts"].duplicated(["date", "product_id"]).any()
    assert len(tables["forecasts"]) == 28 * len(ids)
    assert not tables["simulation_results"].duplicated(["policy", "product_id"]).any()
    impact = pd.read_csv(folder / "impact_summary.csv").iloc[0]
    with closing(sqlite3.connect(":memory:")) as db:
        for name, df in tables.items(): df.to_sql(name, db, index=False)
        # Strip line comments before splitting; comments may contain semicolons.
        text = "\n".join(line for line in (ROOT / "sql/powerbi_reconciliation.sql").read_text().splitlines() if not line.startswith("--"))
        queries = [q.strip() for q in text.split(";") if q.strip()]
        economy, procurement, policy, accuracy = [pd.read_sql_query(q, db) for q in queries]
        assert economy.revenue.sum() == pytest.approx((tables["sales_daily"].units_sold * tables["sales_daily"].price).sum())
        assert procurement.suggested_order_qty.sum() == tables["inventory_recommendations"].suggested_order_qty.sum()
        costs = policy.set_index("policy").total_cost
        assert costs["baseline"] == pytest.approx(impact.baseline_total_cost, abs=.02)
        assert costs["optimized_0.950"] == pytest.approx(impact.optimized_total_cost, abs=.02)
        assert accuracy.wape.iloc[0]*100 == pytest.approx(impact.backtest_WAPE, abs=.01)
