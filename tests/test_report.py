"""Check the report bindings and saved retail data without Power BI or Python packages."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "powerbi"


def rows(name):
    with (ROOT / "data" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class ReportTests(unittest.TestCase):
    def test_bindings_and_keys(self):
        model = json.loads((ROOT / "Retail.SemanticModel/model.bim").read_text())["model"]
        keys = {r["product_id"] for r in rows("products")}
        self.assertEqual(len(keys), len(rows("products")))
        fields = {}
        for table in model["tables"]:
            data = rows(table["name"])
            self.assertEqual(set(data[0]), {c["sourceColumn"] for c in table["columns"]})
            self.assertTrue(all(r["product_id"] in keys for r in data))
            for kind in ("Column", "Measure"):
                fields[table["name"], kind] = {f["name"] for f in table[kind.lower()+"s"]}
        pages = ROOT / "Retail.Report/definition/pages"
        for page in json.loads((pages / "pages.json").read_text())["pageOrder"]:
            visuals = list((pages / page).glob("visuals/*/visual.json"))
            self.assertTrue(visuals)
            for path in visuals:
                state = json.loads(path.read_text(encoding="utf8"))["visual"]["query"]["queryState"]
                for role in state.values():
                    for projection in role["projections"]:
                        (kind, f), = projection["field"].items()
                        table = f["Expression"]["SourceRef"]["Entity"]
                        self.assertIn(f["Property"], fields[table, kind])

    def test_policy_totals(self):
        sim = rows("simulation_results")
        for policy in rows("service_level_tradeoff"):
            name = policy["policy"]
            group = [r for r in sim if r["policy"] == name]
            self.assertEqual(len(group), len(rows("products")))
            if name != "baseline":
                self.assertEqual(float(policy["service_level"]), float(name.split("_")[1]))
            for field in ("total_cost", "stockout_days", "fill_rate"):
                total = sum(float(r[field]) for r in group)
                if field == "fill_rate":
                    total /= len(group)
                self.assertAlmostEqual(total, float(policy[field]), delta=0.006)

    def test_forecast_error(self):
        history = rows("backtest_predictions")
        for model in rows("model_metrics"):
            group = [r for r in history if r["model"] == model["model"]]
            error = sum(abs(float(r["actual"]) - float(r["forecast"])) for r in group)
            wape = 100 * error / sum(float(r["actual"]) for r in group)
            self.assertAlmostEqual(wape, float(model["WAPE"]), delta=0.01)


if __name__ == "__main__":
    unittest.main()
