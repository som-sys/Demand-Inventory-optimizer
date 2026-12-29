"""Keep the public walkthrough usable from a clean checkout."""
from pathlib import Path
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def test_local_markdown_links():
    for page in ROOT.rglob("*.md"):
        if page.relative_to(ROOT).parts[0] not in ("README.md", "GUIDE.md", "powerbi", "example"):
            continue
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if not target.startswith(("https://", "#")):
                assert (page.parent / target.split("#")[0]).exists(), (page, target)


def test_demo_matches_example():
    folder = ROOT / "example"
    with ZipFile(folder / "retail-upload.zip") as demo:
        assert sorted(demo.namelist()) == ["inventory_snapshot.csv", "products.csv", "sales_daily.csv"]
        for name in demo.namelist():
            assert demo.read(name).decode().splitlines() == (folder / name).read_text().splitlines()


def test_one_click_sample():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=60).run()
    app.button(key="sample").click().run()
    assert not app.exception and not app.error and not app.warning
    assert app.session_state["results"]["forecasts"].forecast.sum().round(1) == 3093.1
    app.run()
    assert not app.exception and app.session_state["export"]
