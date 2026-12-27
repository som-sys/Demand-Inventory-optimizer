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
