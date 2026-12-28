"""Parse a complete retail dataset without consulting a previous run."""
from pathlib import Path
import numpy as np
import pandas as pd

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
NAMES = ("products", "sales_daily", "inventory_snapshot")


def read_inputs(files):
    frames = []
    for name in NAMES:
        columns = pd.read_csv(TEMPLATES / (name + ".csv")).columns
        df = pd.read_csv(files[name], keep_default_na=False)
        missing = columns.difference(df.columns)
        if len(missing) or df.empty:
            raise ValueError(f"{name} needs rows with columns: {', '.join(columns)}")
        df = df[columns].copy()
        for c in columns:
            if c in ("category", "product_name"):
                df[c] = df[c].astype(str).str.strip()
                if df[c].eq("").any():
                    raise ValueError(f"{name}: blank {c}")
            elif c == "date":
                df[c] = pd.to_datetime(df[c], format="%Y-%m-%d", errors="coerce")
                if df[c].isna().any():
                    raise ValueError("Use valid YYYY-MM-DD dates.")
            else:
                v = pd.to_numeric(df[c], errors="coerce")
                if not np.isfinite(v).all() or (v < 0).any():
                    raise ValueError(f"{name}: {c} must be a nonnegative number.")
                if c in ("product_id","units_sold","on_hand","on_order","lead_time_days","promo_flag","holiday_flag"):
                    if (v % 1 != 0).any() or (v >= 2**31).any():
                        raise ValueError(f"{name}: {c} must be a whole number below 2147483648.")
                    v = v.astype("int64")
                df[c] = v
        frames.append(df)
    products, sales, snap = frames
    if products.product_id.duplicated().any() or snap.product_id.duplicated().any():
        raise ValueError("Use one row per product in products and inventory_snapshot.")
    if any(set(d.product_id) != set(products.product_id) for d in (sales, snap)):
        raise ValueError("Product IDs must match across all three files.")
    if (products[["unit_cost","lead_time_days","order_cost","holding_rate"]] <= 0).any().any():
        raise ValueError("Costs, lead time and holding rate must be positive.")
    if (products.unit_price < products.unit_cost).any():
        raise ValueError("The lost-sales simulation requires unit_price >= unit_cost.")
    if (sales[["holiday_flag","promo_flag"]] > 1).any().any():
        raise ValueError("Use 0 or 1 for holiday and promotion flags.")
    days = (sales.date.max() - sales.date.min()).days + 1
    if days < 161 or sales.duplicated(["date","product_id"]).any() or len(sales) != days * len(products):
        raise ValueError("Supply at least 161 consecutive dates, one row per product per day. Include zero sales.")
    return products.sort_values("product_id").reset_index(drop=True), sales.sort_values(["product_id","date"]), snap
