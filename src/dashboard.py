"""Single-page retail analysis using session-local model outputs."""
from io import BytesIO

import pandas as pd
import streamlit as st

from forecast import summarize
from inventory import build_recommendations, tradeoff_table

MODELS = {"snaive_wk": "Weekly average", "ets": "Holt-Winters", "lightgbm": "LightGBM"}


def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value, border=True)


def table(frame):
    st.dataframe(frame.rename(columns=lambda c: c.replace("_", " ").capitalize()
                             if "_" in c else c), hide_index=True, width="stretch")


def render(data):
    st.subheader("Demand & inventory dashboard")
    products = data["products"]
    batch = st.session_state.get("batch", 0)
    left, right = st.columns(2)
    categories = left.multiselect("Category", sorted(products.category.unique()),
                                  placeholder="All categories", key=f"cat{batch}")
    if categories:
        products = products[products.category.isin(categories)]
    labels = products.set_index("product_id").product_name.to_dict()
    chosen = right.multiselect("Products", list(labels), placeholder="All products",
                               format_func=lambda i: f"{labels.get(i, '')} · {i}",
                               key=f"sku{batch}_{tuple(categories)}")
    ids = chosen or list(labels)
    products = products[products.product_id.isin(ids)]

    def subset(key):
        frame = data[key]
        return frame[frame.product_id.isin(ids)].copy()

    sales = subset("sales_daily")
    stock = subset("inventory_recommendations")
    fc = subset("forecasts")
    bt = subset("backtest_predictions")
    best = data["impact_summary"].best_model.iloc[0]
    future = subset("forecasts_by_model")
    trade = tradeoff_table(subset("simulation_results"))
    baseline = trade.loc[trade.policy == "baseline", "total_cost"].iloc[0]
    trade["savings_pct"] = (1 - trade.total_cost / baseline) * 100 if baseline else None
    target = trade[trade.policy == "optimized_0.950"].iloc[0]
    value = (stock.on_hand * stock.product_id.map(products.set_index("product_id").unit_cost)).sum()
    metrics([("Expected units · 28 days", f"{fc.forecast.sum():,.0f}"),
             ("Reorder now · 95% target", int(stock.status.eq("Reorder now").sum())),
             ("Stock at cost", f"{value:,.2f}"),
             ("Savings · 95% simulation", f"{target.savings_pct:.1f}%" if baseline else "N/A")])

    st.subheader("28-day demand forecast")
    st.caption(f"{fc.date.min():%d %b %Y} – {fc.date.max():%d %b %Y} · {MODELS[best]} drives the purchase plan. "
               "Selection uses the first 28-day validation window across all products.")
    lines = future.pivot_table(index="date", columns="model", values="forecast", aggfunc="sum")
    lines = lines.rename(columns=MODELS)
    st.line_chart(lines, height=280)
    if "lightgbm" not in future.model.unique():
        st.warning("LightGBM excluded because the initial training window had no positive demand after lagging.")
    if data["validation_metrics"].WAPE.isna().all():
        st.warning("No validation demand. The weekly average is used because WAPE is undefined.")
    daily = future.pivot(index=["date", "product_id"], columns="model", values="forecast").reset_index()
    daily = daily.rename(columns=MODELS).merge(fc, on=["date", "product_id"])
    daily.insert(2, "Product", daily.product_id.map(labels))
    daily = daily.rename(columns={"forecast": "Selected", "forecast_lower": "Lower", "forecast_upper": "Upper"})
    daily["date"] = daily.date.dt.date
    st.write("**Daily forecasts by product**")
    table(daily)
    st.caption("Lower and upper estimates use the selected model’s historical errors for an approximate 80% range. Future promotions and holidays are assumed absent.")
    st.download_button("Save daily forecasts · CSV", daily.to_csv(index=False).encode("utf-8-sig"),
                       "daily-forecasts.csv", "text/csv")

    st.subheader("Historical demand & model accuracy")
    dates = st.date_input("Sales history range", (sales.date.min().date(), sales.date.max().date()),
                          min_value=sales.date.min().date(), max_value=sales.date.max().date(), key=f"dates{batch}")
    if len(dates) == 2:
        hist = sales[sales.date.between(*map(pd.Timestamp, dates))].copy()
        hist["Revenue"] = hist.units_sold * hist.price
        metrics([("Revenue", f"{hist.Revenue.sum():,.2f}"), ("Units sold", f"{hist.units_sold.sum():,.0f}")])
        st.line_chart(hist.groupby("date").units_sold.sum().rename("Units sold"), height=210)
        st.bar_chart(hist.groupby("category").Revenue.sum(), horizontal=True, height=200)
    st.write("**Actual sales vs. historical predictions**")
    st.caption("Three rolling 28-day test windows after model selection. The history date filter only changes the sales section above.")
    predictions = bt.pivot_table(index="date", columns="model", values="forecast", aggfunc="sum").rename(columns=MODELS)
    predictions["Actual"] = bt[bt.model == best].groupby("date").actual.sum()
    st.line_chart(predictions, height=250)
    scores, _ = summarize(bt)
    scores["model"] = scores.model.map(MODELS)
    if not bt.actual.sum():
        scores[["WAPE", "MAPE", "Bias"]] = float("nan")
    table(scores.rename(columns={"WAPE":"WAPE %", "MAPE":"MAPE %", "Bias":"Bias %"}).round(2))
    st.caption("Lower WAPE means smaller absolute errors relative to demand. RMSE is in units. Positive bias indicates overforecasting. Holt-Winters uses fixed coefficients on every platform. Model versions and selection scores are in the downloads.")

    st.subheader("Inventory actions")
    level = st.slider("What if the service target changes? (%)", 90.0, 99.0, 95.0, .5, key=f"service{batch}")
    rec = build_recommendations(fc, stock[["product_id", "sigma_daily"]], products,
                                stock[["product_id", "on_hand", "on_order"]], level / 100)
    rec["Risk %"] = (100 * rec.stockout_prob_lead_time).round(1)
    metrics([("Reorder now", int(rec.status.eq("Reorder now").sum())),
             ("Overstocked", int(rec.status.eq("Overstock").sum())),
             ("Excess stock value", f"{rec.excess_value.sum():,.2f}")])
    st.caption("The slider changes the purchase plan below. The overview stays at 95%. Risk estimates cover the supplier lead time.")
    columns = ["product_name","status","suggested_order_qty","on_hand","on_order","reorder_point",
               "safety_stock","Risk %","days_of_cover","lead_time_days","eoq","excess_value","product_id"]
    table(rec.sort_values("days_of_cover")[columns])

    st.subheader("Cost & service comparison")
    st.caption("Five fixed policies over 84 simulated days. Costs use your input currency. Mean fill averages products with demand. Unit fill weights by units requested.")
    trade["Policy"] = trade.policy.map(lambda k: "Baseline" if k == "baseline" else f"{float(k.split('_')[1]):.1%}")
    st.bar_chart(trade.set_index("Policy")[["holding_cost","ordering_cost","stockout_cost"]], stack=True)
    table(trade[["Policy","total_cost","savings_pct","fill_rate","unit_fill_pct","stockout_days","holding_cost",
                 "ordering_cost","stockout_cost","avg_inventory_units"]].rename(columns={"fill_rate":"Mean fill %", "unit_fill_pct":"Unit fill %"}).round(2))
    st.caption("Stockout days count each product separately. Estimated savings assume fixed delivery times and lost sales.")

    st.subheader("Optional downloads")
    st.caption("Excel follows your filters and service target. The full CSV archive includes all products at the default 95% target.")
    book = BytesIO()
    with pd.ExcelWriter(book, engine="xlsxwriter", engine_kwargs={"options": {
            "strings_to_formulas": False, "strings_to_urls": False}}) as writer:
        for name, frame in [("Run details", data["run_details"]), ("Validation", data["validation_metrics"]), ("Daily forecasts", daily), ("Model accuracy", scores), ("Inventory", rec),
                            ("Policy costs", trade), ("Historical forecasts", predictions.reset_index())]:
            frame.to_excel(writer, sheet_name=name, index=False, freeze_panes=(1, 0))
            writer.sheets[name].set_column(0, len(frame.columns)-1, 19)
    st.download_button("Download Excel report", book.getvalue(), "inventory-analysis.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
