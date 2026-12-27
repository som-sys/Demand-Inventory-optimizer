"""Interactive demo:  streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import inventory as I

from inputs import NAMES, TEMPLATES
from run_pipeline import analyze
from uploads import unpack
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

st.set_page_config(page_title="Inventory planning", layout="wide")
st.title("Demand & inventory planning")
st.caption("Upload one matching set of CSVs. Use 161 or more daily sales records per product, including zero-sales days.")


def clear():
    st.session_state.pop("results", None)


mode = st.radio("How is your data stored?", ["One CSV or ZIP", "Three separate CSVs"],
                horizontal=True, on_change=clear)
files = {}
if mode == "One CSV or ZIP":
    st.download_button("Download combined template", (TEMPLATES / "combined.csv").read_bytes(),
                       "combined.csv", "text/csv")
    st.caption("One row per product per day. Repeat product details. Stock comes from the latest date. A ZIP can also contain separate CSVs with any filenames. Limit 50 MiB uncompressed.")
    upload = st.file_uploader("Combined CSV or ZIP archive", type=["csv", "zip"], on_change=clear)
    ready = upload is not None
else:
    for col, name in zip(st.columns(3), NAMES):
        with col:
            st.download_button("Blank " + name, (TEMPLATES / (name + ".csv")).read_bytes(),
                               name + ".csv", "text/csv")
            files[name] = st.file_uploader(name, type="csv", on_change=clear)
    ready = all(f is not None for f in files.values())
weekly = st.checkbox("Quick run • weekly averages only", value=True, on_change=clear)
if st.button("Prepare Power BI data", type="primary", disabled=not ready):
    clear()
    try:
        with st.spinner("Checking inputs and forecasting demand…"):
            streams = (unpack(upload.name, upload.getvalue()) if mode == "One CSV or ZIP"
                       else {k: BytesIO(v.getvalue()) for k, v in files.items()})
            st.session_state.results = analyze(streams, weekly)
    except (ValueError, ImportError) as exc:
        st.error(str(exc))
if "results" not in st.session_state:
    st.stop()
tables = st.session_state.results
archive = BytesIO()
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    for name, df in tables.items():
        z.writestr(name + ".csv", df.to_csv(index=False))
st.download_button("Download Power BI data", archive.getvalue(), "inventory-report.zip", "application/zip")
st.caption("Extract into a separate folder for this dataset. Set DataFolder in Power BI to that folder and refresh.")
D = dict(products=tables["products"], sales=tables["sales_daily"], fc=tables["forecasts"],
         bt=tables["backtest_predictions"], metrics=tables["model_metrics"],
         rec=tables["inventory_recommendations"], trade=tables["service_level_tradeoff"],
         summary=tables["impact_summary"])
s = D["summary"].iloc[0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Best model", s.best_model)
c2.metric("Forecast error (WAPE)", f"{s.backtest_WAPE:.1f}%", f"{s.backtest_WAPE - s.naive_WAPE:.1f} pts vs naive", delta_color="inverse")
c3.metric("Simulated fill rate", f"{s.optimized_fill_rate:.2f}%", f"{s.optimized_fill_rate - s.baseline_fill_rate:+.2f} pts vs baseline")
c4.metric("Simulated total cost", f"{s.optimized_total_cost:,.0f}", f"{s.cost_change_pct:+.1f}% vs baseline", delta_color="inverse")

tab1, tab2, tab3 = st.tabs(["Forecast explorer", "Reorder recommendations", "Service-level trade-off"])

with tab1:
    names = D["products"].set_index("product_id").product_name
    pid = st.selectbox("Product", names.index, format_func=lambda i: names[i])
    hist = D["sales"][D["sales"].product_id == pid].tail(120)
    bt = D["bt"][(D["bt"].product_id == pid) & (D["bt"].model == s.best_model)]
    fc = D["fc"][D["fc"].product_id == pid]
    fig = go.Figure()
    fig.add_scatter(x=hist.date, y=hist.units_sold, name="Actual", line=dict(color="#1f77b4"))
    fig.add_scatter(x=bt.date, y=bt.forecast, name="Backtest forecast", line=dict(color="#ff7f0e", dash="dot"))
    fig.add_scatter(x=fc.date, y=fc.forecast_upper, line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fc.date, y=fc.forecast_lower, fill="tonexty", fillcolor="rgba(44,160,44,.2)",
                    line=dict(width=0), name="80% band")
    fig.add_scatter(x=fc.date, y=fc.forecast, name="Next 28 days", line=dict(color="#2ca02c"))
    fig.update_layout(height=430, margin=dict(l=0, r=0, t=10, b=0), yaxis_title="Units / day")
    st.plotly_chart(fig, width="stretch")

with tab2:
    sl = st.select_slider("Target service level", options=[0.90, 0.95, 0.975, 0.99], value=0.95,
                          format_func=lambda x: f"{x:.1%}")
    sigma = D["rec"][["product_id", "sigma_daily"]]
    snap = D["rec"][["product_id", "on_hand", "on_order"]]
    rec = I.build_recommendations(D["fc"], sigma, D["products"], snap, sl)
    k1, k2, k3 = st.columns(3)
    k1.metric("Reorder now", int((rec.status == "Reorder now").sum()))
    k2.metric("Overstock", int((rec.status == "Overstock").sum()))
    k3.metric("Capital tied in excess stock", f"{rec.excess_value.sum():,.0f}")
    st.dataframe(rec.sort_values("stockout_prob_lead_time", ascending=False), width="stretch", hide_index=True)

with tab3:
    t = D["trade"].copy()
    t["label"] = t.policy.str.replace("optimized_", "Forecast-driven @ ", regex=False)
    fig2 = px.bar(t, x="label", y=["holding_cost", "ordering_cost", "stockout_cost"], barmode="stack",
                  labels={"value": "Cost", "label": ""})
    st.plotly_chart(fig2, width="stretch")
    st.dataframe(t.drop(columns="label"), width="stretch", hide_index=True)
    st.caption("Simulated over the last 84 days using actual out-of-sample demand; lost-sales assumption; "
               "stockout cost = lost units x unit margin.")
