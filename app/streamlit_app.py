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
        with st.expander(label + "  /  " + (", ".join(identified) or "Check columns"),
                         expanded=not identified):
            if st.checkbox("Skip this table", key=prefix, on_change=clear):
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


st.set_page_config(page_title="Prepare inventory data", page_icon="📦")
st.caption("INVENTORY PLANNING   /   POWER BI")
st.title("Prepare your inventory data")
st.write("Drop in one dataset. Combine files, workbook sheets and ZIP archives in the same upload.")
with st.container(border=True):
    files = st.file_uploader("Sales, products and stock", type=["csv", "xlsx", "xls", "zip"],
                             accept_multiple_files=True, max_upload_size=50, on_change=reset)
    st.caption("50 MiB total, including expanded data. Up to 30 tables. Use files you have permission to upload.")
    with st.expander("Required fields and blank template"):
        st.write("Use matching numeric product IDs and at least 161 consecutive days per product, including zero-sales days. Use YYYY-MM-DD or Excel dates. For dated stock, the latest day is used.")
        for name, cols in FIELDS.items():
            st.write("**" + name.replace("_", " ").title() + "**  ·  " + ", ".join(cols))
        st.download_button("Download blank CSV", (TEMPLATES / "combined.csv").read_bytes(),
                           "combined.csv", "text/csv")

mapped = []
if files:
    try:
        if "tables" not in st.session_state:
            st.session_state.tables = read_tables([(f.name, f.getvalue()) for f in files])
        st.subheader("Review column matches")
        mapped = map_columns(st.session_state.tables)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

if st.button("Prepare Power BI files", type="primary", disabled=not mapped, width="stretch"):
    clear()
    try:
        with st.spinner("Checking inputs and preparing forecasts…"):
            results = analyze(assemble(mapped), weekly_only=True)
            archive = BytesIO()
            with ZipFile(archive, "w", ZIP_DEFLATED) as z:
                for name, table in results.items():
                    z.writestr(name + ".csv", table.to_csv(index=False).encode())
            st.session_state.export = archive.getvalue()
    except (ValueError, ImportError) as exc:
        st.error(str(exc))

if "export" in st.session_state:
    st.success("Your Power BI files are ready.")
    st.download_button("Download Power BI data", st.session_state.export,
                       "inventory-report.zip", "application/zip", type="primary")
    st.write("Extract the ZIP into a new folder. In Power BI Desktop, open Retail.pbip, set DataFolder to that folder and select Refresh.")
    st.link_button("Power BI setup guide", "https://github.com/som-sys/Demand-Inventory-optimizer/blob/main/powerbi/POWERBI_GUIDE.md")
st.caption("Forecasts use the average of four recent matching weekdays. All charts and purchasing recommendations are viewed in Power BI.")
