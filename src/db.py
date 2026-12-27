"""Write results to a SQL database (SQLite by default, MySQL via DATABASE_URL)."""
import pandas as pd
from sqlalchemy import create_engine, text
from config import DATABASE_URL, ROOT


def get_engine():
    return create_engine(DATABASE_URL)


def load_tables(tables: dict):
    eng = get_engine()
    with eng.begin() as conn:
        for name, df in tables.items():
            df = df.copy()
            for c in df.columns:
                if pd.api.types.is_datetime64_any_dtype(df[c]):
                    df[c] = df[c].dt.strftime("%Y-%m-%d")
            df.to_sql(name, conn, if_exists="replace", index=False, chunksize=5000)
    # helpful indexes (ignored if they already exist / unsupported)
    with eng.begin() as conn:
        for stmt in ["CREATE INDEX idx_sales_pid ON sales_daily(product_id)",
                     "CREATE INDEX idx_fc_pid ON forecasts(product_id)"]:
            try:
                conn.execute(text(stmt))
            except Exception:
                pass
    print(f"  loaded {len(tables)} tables into {DATABASE_URL.split('@')[-1]}")
    return eng
