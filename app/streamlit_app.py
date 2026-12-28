"""Single upload and export workflow for the Power BI report."""
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from inputs import TEMPLATES
from run_pipeline import analyze
from uploads import FIELDS, assemble, guess, read_tables


def clear():
    st.session_state.pop("export", None)
    st.session_state.pop("results", None)


def reset():
    clear()
    st.session_state.pop("tables", None)
    st.session_state.batch = st.session_state.get("batch", 0) + 1


def map_columns(tables):
    mapped = []
    fields = list(dict.fromkeys(c for cols in FIELDS.values() for c in cols))
    for i, (label, frame) in enumerate(tables):
        keys = [guess(c) for c in frame.columns]
        identified = [n.replace("_", " ") for n, cols in FIELDS.items() if set(cols) <= set(keys)]
        prefix = f"{st.session_state.get('batch', 0)}_{i}"
        if identified and len(set(keys)) == len(keys):
            mapped.append((label, frame))
            continue
        with st.expander(f"Match columns for table {i + 1}", expanded=True):
            if st.selectbox("Use this table?", ["Include", "Ignore"], key=prefix, on_change=clear) == "Ignore":
                continue
            st.caption("Match each source column to a report field. Leave unused columns set to Ignore.")
            chosen = {}
            grid = st.columns(2)
            options = ["Ignore"] + fields
            for j, (column, key) in enumerate(zip(frame.columns, keys)):
                target = grid[j % 2].selectbox(str(column), options,
                    index=options.index(key) if key in fields else 0,
                    key=f"{prefix}_{j}", on_change=clear)
                if target != "Ignore":
                    chosen[column] = target
            mapped.append((label, frame[list(chosen)].rename(columns=chosen)))
    return mapped


st.set_page_config(page_title="Inventory planner", page_icon=":material/inventory_2:")
st.html("""
<style>
[data-testid="stMainBlockContainer"] {max-width: 1100px; padding-top: 4.5rem;}
.intro {background:linear-gradient(115deg,#102d39,#104e50);border-radius:20px;
        padding:clamp(22px,4vw,36px);position:relative;overflow:hidden;color:white}
.intro .tag {font-size:11px;font-weight:700;letter-spacing:2px;color:#97efcf}
.intro h1 {font-size:clamp(26px,4vw,36px);letter-spacing:-1px;color:#fff;
           padding:12px 0 8px;line-height:1.16}
.intro .detail {font-size:15px;color:#d6eae8;max-width:475px;line-height:1.55}
.flow {display:flex;gap:10px;align-items:center;margin:7px 0 4px;font-size:14px}
.flow .line {height:1px;background:currentColor;opacity:.18;flex:1}
.flow b {display:inline-flex;align-items:center;gap:7px;font-weight:550}
.flow i {font:600 12px sans-serif;border-radius:50%;width:26px;height:26px;
         display:grid;place-items:center;background:#82929c23}
.flow .active i {color:white;background:#087567}
.flow .done i {color:#045d53;background:#a7efd9}
[data-testid="stFileUploaderDropzone"] {border:1.5px dashed #559c93;
    border-radius:14px;min-height:130px;background:#39ac9510}
[data-testid="stBaseButton-primary"]:enabled,
[data-testid="stBaseButton-primary"]:enabled:hover {background:#087567;border-color:#087567;color:white}
@media(max-width:540px){.flow{font-size:12px;gap:4px}.flow b{gap:4px}.flow i{width:21px;height:21px}}
</style>
<header class="intro"><div class="tag">RETAIL ANALYTICS &nbsp; / &nbsp; 28-DAY OUTLOOK</div>
<h1>Inventory planning</h1>
<div class="detail">Upload sales, products and stock to see daily forecasts, purchasing decisions and costs here.</div></header>
""")
steps = st.empty()


def show_step(current):
    items = []
    for index, label in enumerate(("Upload", "Processing", "Results"), 1):
        state = "active" if index == current else "done" if index < current else ""
        number = "✓" if index < current else index
        items.append(f'<b class="{state}"><i>{number}</i>{label}</b>')
    steps.html('<div class="flow">' + '<span class="line"></span>'.join(items) + '</div>')


with st.container(border=True):
    st.subheader("Upload your files", anchor=False)
    st.write("Add a single file or select several at once. You can mix CSV, Excel and ZIP files.")
    files = st.file_uploader("Sales, products and stock", type=["csv", "xlsx", "xls", "zip"],
                             accept_multiple_files=True, max_upload_size=50, on_change=reset,
                             label_visibility="collapsed")
    sample = not files and "results" not in st.session_state and st.button(
        "Try sample data", type="primary", key="sample")
    show_step(2 if files or sample else 1)
    st.caption("Up to 30 tables and 50 MiB total after extraction. Include at least 161 days of daily sales.")
    with st.expander("File requirements and blank CSV template", icon=":material/help_outline:"):
        st.write("Use matching numeric product IDs and one row per product per day, including days without sales. Use YYYY-MM-DD or Excel dates. For dated stock, the latest day is used.")
        for name, cols in FIELDS.items():
            st.write("**" + name.replace("_", " ").title() + "**  ·  " + ", ".join(cols))
        st.download_button("Download blank CSV", (TEMPLATES / "combined.csv").read_bytes(),
                           "combined.csv", "text/csv", icon=":material/download:")

preview = st.container()
corrections = st.empty()
mapped = []
if sample:
    mapped = read_tables([("retail-upload.zip", (ROOT / "example/retail-upload.zip").read_bytes())])
elif files and "results" not in st.session_state:
    try:
        if "tables" not in st.session_state:
            st.session_state.tables = read_tables([(f.name, f.getvalue()) for f in files])
        tables = [(f"Table {i}", frame) for i, (_, frame) in enumerate(st.session_state.tables, 1)]
        with corrections.container():
            mapped = map_columns(tables)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

if mapped and "results" not in st.session_state:
    try:
        with st.spinner("Selecting a model, testing three periods and forecasting the next 28 days…"):
            results = analyze(assemble(mapped), weekly_only=False)
            archive = BytesIO()
            with ZipFile(archive, "w", ZIP_DEFLATED) as z:
                for name, table in results.items():
                    z.writestr(name + ".csv", table.to_csv(index=False).encode())
            st.session_state.export = archive.getvalue()
            st.session_state.results = results
            corrections.empty()
    except (ValueError, ImportError) as exc:
        st.warning(str(exc))
elif files and not mapped and "results" not in st.session_state:
    st.info("Include at least one table to see results.")


if "results" in st.session_state:
    from dashboard import render
    show_step(3)
    if not files:
        st.caption("Showing synthetic sample data for four products. Upload your own files above to replace it.")
    with preview:
        render(st.session_state.results)
    st.download_button("Optional · Download all CSVs", st.session_state.export,
                       "inventory-report.zip", "application/zip")
else:
    st.caption("Only upload files you have permission to share.")
