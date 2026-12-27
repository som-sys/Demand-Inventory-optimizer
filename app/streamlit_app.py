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


st.set_page_config(page_title="Inventory planner | Power BI", page_icon=":material/inventory_2:")
st.html("""
<style>
[data-testid="stMainBlockContainer"] {max-width: 850px; padding-top: 4.5rem;}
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
<header class="intro"><div class="tag">INVENTORY PLANNING &nbsp; / &nbsp; POWER BI</div>
<h1>Inventory planning</h1>
<div class="detail">Upload sales, products and stock to preview your results here. Explore the full report in Power BI Desktop.</div></header>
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
    show_step(2 if files else 1)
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
if files and "results" not in st.session_state:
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
        with st.spinner("Checking inputs and preparing forecasts…"):
            results = analyze(assemble(mapped), weekly_only=True)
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


def report_preview(data):
    st.subheader("Inventory overview", anchor=False)
    st.caption("Interactive preview · Uses the same results as the Power BI Desktop report.")
    sales = data["sales_daily"]
    stock = data["inventory_recommendations"]
    forecast = data["forecasts"]
    products = data["products"].set_index("product_id")
    selected = st.multiselect("Filter products", products.index.tolist(),
                              format_func=lambda pid: f"{products.loc[pid, 'product_name']} · {pid}",
                              placeholder="All products", key=f"filter_{st.session_state.get('batch', 0)}")
    ids = selected or products.index.tolist()
    sales = sales[sales.product_id.isin(ids)]
    stock = stock[stock.product_id.isin(ids)]
    forecast = forecast[forecast.product_id.isin(ids)]
    simulation = data["simulation_results"]
    simulation = simulation[simulation.product_id.isin(ids)]
    costs = simulation.groupby("policy").total_cost.sum()
    base = costs["baseline"]
    savings = (base - costs["optimized_0.950"]) / base if base else None
    a, b, c = st.columns(3)
    a.metric("Units expected · 28 days", f"{forecast.forecast.sum():,.0f}", border=True)
    b.metric("Products to reorder", int(stock.status.eq("Reorder now").sum()), border=True)
    c.metric("Simulated savings · 95%", f"{savings:.1%}" if savings is not None else "N/A", border=True)
    demand, orders, policy = st.tabs(["Demand", "Inventory actions", "Cost & service"])
    with demand:
        actual = sales.groupby("date").units_sold.sum().sort_index().tail(56)
        future = forecast.groupby("date").forecast.sum().sort_index()
        st.caption("Daily units sold over the last eight weeks and forecast for the next four.")
        import pandas as pd
        chart = pd.concat([actual.rename("Sold"), future.rename("Forecast")], axis=1)
        st.line_chart(chart, color=["#159a88", "#e09332"], height=260)
    with orders:
        urgent = st.radio("Stock status", ["All products", "Reorder now"], horizontal=True) == "Reorder now"
        rows = stock[stock.status.eq("Reorder now")] if urgent else stock
        fields = ["product_name", "status", "on_hand", "on_order", "reorder_point", "suggested_order_qty"]
        st.dataframe(rows.sort_values("days_of_cover")[fields].rename(columns=lambda name: name.replace("_", " ").capitalize()),
                     hide_index=True, width="stretch")
    with policy:
        st.caption("84 simulated days. Savings compare the 95% service target with the baseline.")
        comparison = simulation.groupby("policy").agg(
            Cost=("total_cost", "sum"), Fill=("fill_rate", "mean"), Shortages=("stockout_days", "sum"))
        comparison.index = ["Baseline" if k == "baseline" else f"{100 * float(k.split('_')[1]):g}% target" for k in comparison.index]
        comparison.index.name = "Policy"
        st.bar_chart(comparison["Cost"], color="#159a88", height=215)
        st.dataframe(comparison.rename(columns={"Fill": "Mean fill rate (%)", "Shortages": "Product-days short"}).round(2),
                     width="stretch")
    with st.expander("Explore the full report in Power BI Desktop"):
        st.write("Download the data only if you want to use Desktop. Extract the ZIP, open Retail.pbip, set DataFolder to the extracted folder and refresh.")
        st.download_button("Download Power BI data", st.session_state.export,
                           "inventory-report.zip", "application/zip", type="primary")
        st.link_button("Power BI setup guide", "https://github.com/som-sys/Demand-Inventory-optimizer/blob/main/powerbi/POWERBI_GUIDE.md")


if "results" in st.session_state:
    show_step(3)
    with preview:
        report_preview(st.session_state.results)
st.caption("Only upload files you have permission to share. Forecasts use four recent matching weekdays.")
