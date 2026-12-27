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
        assert sorted(demo.namelist()) == sorted(p.name for p in folder.glob("*.csv"))
        for name in demo.namelist():
            assert demo.read(name).decode().splitlines() == (folder / name).read_text().splitlines()
