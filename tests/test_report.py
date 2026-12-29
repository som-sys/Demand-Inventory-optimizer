"""Check the report bindings and saved retail data without Power BI Desktop."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "powerbi"


import sys
from io import StringIO
import pandas as pd

sys.path.insert(0, str(ROOT.parent / "src"))
from run_pipeline import analyze


def dataset(pid):
    sales = pd.DataFrame(dict(date=pd.date_range("2022-01-01", periods=170),
                              product_id=pid, units_sold=[i % 7 + pid for i in range(170)],
                              price=4, promo_flag=0, holiday_flag=0))
    return dict(products=StringIO((ROOT.parent / "templates/products.csv").read_text() +
                                  f"{pid},Product {pid},Food,2,4,3,10,0.2\n"),
                inventory_snapshot=StringIO(f"product_id,on_hand,on_order\n{pid},5,0\n"),
                sales_daily=StringIO(sales.to_csv(index=False)))


def rows(name):
    return list(csv.DictReader(StringIO(ReportTests.tables[name].to_csv(index=False))))


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = analyze(dataset(2), weekly_only=True)

    def test_switch(self):
        other = analyze(dataset(9), weekly_only=True)
        for table in other.values():
            if "product_id" in table:
                self.assertEqual(set(table.product_id), {9})
        self.assertEqual(len(other["forecasts"]), 28)

    def test_mismatch(self):
        files = dataset(2)
        files["inventory_snapshot"] = dataset(3)["inventory_snapshot"]
        with self.assertRaisesRegex(ValueError, "IDs"):
            analyze(files, weekly_only=True)

    def test_power_query_types(self):
        model = json.loads((ROOT / "Retail.SemanticModel/model.bim").read_text())["model"]
        self.assertEqual(model["defaultPowerBIDataSourceVersion"], "powerBI_V3")
        types = {"dateTime": "type datetime", "int64": "Int64.Type",
                 "double": "type number", "string": "type text"}
        for table in model["tables"]:
            query = " ".join(table["partitions"][0]["source"]["expression"])
            for column in table["columns"]:
                pair = '{"%s", %s}' % (column["sourceColumn"], types[column["dataType"]])
                self.assertIn(pair, query, table["name"])

    def test_page_layout(self):
        root = ROOT / "Retail.Report/definition/pages"
        pages = json.loads((root / "pages.json").read_text())["pageOrder"]
        self.assertEqual(len(set(pages)), 6)
        for name in pages:
            page = json.loads((root / name / "page.json").read_text())
            boxes = []
            for visual in (root / name).glob("visuals/*/visual.json"):
                pos = json.loads(visual.read_text(encoding="utf8"))["position"]
                x, y, w, h = (pos[k] for k in ("x", "y", "width", "height"))
                self.assertTrue(0 <= x < x+w <= page["width"], visual)
                self.assertTrue(0 <= y < y+h <= page["height"], visual)
                for a, b, right, bottom in boxes:
                    self.assertTrue(x+w <= a or y+h <= b or x >= right or y >= bottom, visual)
                boxes.append((x, y, x+w, y+h))
            self.assertTrue(boxes, page["displayName"])

    def test_bindings_and_keys(self):
        model = json.loads((ROOT / "Retail.SemanticModel/model.bim").read_text())["model"]
        keys = {r["product_id"] for r in rows("products")}
        self.assertEqual(len(keys), len(rows("products")))
        fields = {}
        for table in model["tables"]:
            if table["name"] not in {"Calendar", "Service target"}:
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
