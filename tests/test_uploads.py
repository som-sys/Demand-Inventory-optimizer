from io import BytesIO
from zipfile import ZipFile

from test_report import dataset
import pandas as pd
import pytest
from uploads import unpack
from inputs import read_inputs


def archive(parts):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for i, part in enumerate(parts):
            z.writestr(f"folder/table {i}.CSV", part)
    return buf.getvalue()


def combined():
    p, s, i = [pd.read_csv(v) for v in dataset(4).values()]
    df = s.merge(p).merge(i)
    df.loc[0, "on_hand"] = 777
    return df.rename(columns={"product_id": "SKU"})


@pytest.mark.parametrize("zipped", [True, False])
def test_combined(zipped):
    data = combined().to_csv(index=False).encode()
    files = unpack("data.zip", archive([data])) if zipped else unpack("one.csv", data)
    p, s, i = read_inputs(files)
    assert len(s) == 170 and len(p) == 1 and i.on_hand.tolist() == [5]


def test_separate_archive():
    parts = [v.getvalue() for v in dataset(8).values()]
    assert read_inputs(unpack("store.zip", archive(parts)))[0].product_id.tolist() == [8]


def test_reject():
    with pytest.raises(ValueError, match="Missing products"):
        unpack("sales.csv", dataset(4)["sales_daily"].getvalue().encode())
    with pytest.raises(ValueError, match="valid"):
        unpack("bad.zip", b"broken")
    df = combined()
    df.loc[0, "unit_cost"] = 10
    with pytest.raises(ValueError, match="Conflicting"):
        unpack("bad.csv", df.to_csv(index=False).encode())


def workbook(tables):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, df in tables.items():
            df.to_excel(writer, sheet_name=name, index=False)
    return buf.getvalue()


def test_excel_sheets():
    frames = {n: pd.read_csv(f) for n, f in dataset(3).items()}
    frames["sales_daily"]["date"] = pd.to_datetime(frames["sales_daily"]["date"])
    p, s, i = read_inputs(unpack("retail.xlsx", workbook(frames)))
    assert len(s) == 170 and i.product_id.tolist() == [3]


def test_mixed_ui():
    from streamlit.testing.v1 import AppTest
    from pathlib import Path
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app/streamlit_app.py"))
    app.run(timeout=20)
    assert len(app.get("file_uploader")) == 1
    uploader = app.get("file_uploader")[0]
    inputs = dataset(6)
    p, i, s = (inputs[n] for n in ("products", "inventory_snapshot", "sales_daily"))
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        z.writestr("folder/stock.xlsx", workbook({"stock": pd.read_csv(i)}))
    uploader.upload("items.xlsx", workbook({"items": pd.read_csv(p)}))
    uploader.upload("sales.csv", s.getvalue().replace("units_sold", "Volume").encode())
    uploader.upload("archive.zip", buf.getvalue()).run(timeout=20)
    next(x for x in app.selectbox if x.label == "Volume").select("units_sold").run(timeout=20)
    assert not app.exception and not app.error and len(app.metric) == 9
    assert not app.tabs and len(app.dataframe) >= 4
    with ZipFile(BytesIO(app.session_state["export"])) as z:
        assert len(pd.read_csv(z.open("forecasts.csv"))) == 28
    app.get("file_uploader")[0].clear().run(timeout=20)
    assert "export" not in app.session_state and not app.metric


def test_zip_goes_directly_to_dashboard():
    from streamlit.testing.v1 import AppTest
    from pathlib import Path
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app/streamlit_app.py"))
    app.run(timeout=20)
    content = archive([part.getvalue() for part in dataset(5).values()])
    app.get("file_uploader")[0].upload("retail-upload.zip", content).run(timeout=30)
    for _ in range(2):
        assert not app.exception and len(app.metric) == 9
        assert len(app.dataframe[0].value) == 28
        outputs = app.session_state["results"]
        assert set(outputs["forecasts_by_model"].model) == set(outputs["model_metrics"].model)
        assert len(outputs["forecasts_by_model"]) == 28 * len(outputs["model_metrics"])
        assert not app.checkbox and not app.selectbox and not app.info
        assert all("folder/" not in item.label for item in app.expander)
        app.run(timeout=20)
