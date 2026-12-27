"""Convert combined or archived CSV data to the three validated input streams."""
from io import BytesIO
from pathlib import PurePosixPath
import re
from zipfile import BadZipFile, ZipFile
import zlib

import pandas as pd

from inputs import NAMES, TEMPLATES

FIELDS = {n: list(pd.read_csv(TEMPLATES / (n + ".csv")).columns) for n in NAMES}
LIMIT = 50 * 1024 * 1024
ALIASES = {"sku": "product_id", "sku_id": "product_id", "quantity_sold": "units_sold",
           "sales_date": "date", "stock_on_hand": "on_hand", "selling_price": "price",
           "lead_time": "lead_time_days", "ordering_cost": "order_cost"}


def csv_members(filename, data):
    if len(data) > LIMIT:
        raise ValueError("Keep the upload under 50 MiB.")
    if filename.lower().endswith(".csv"):
        return [(filename, data)]
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = [e for e in archive.infolist() if e.filename.lower().endswith(".csv")
                       and "__MACOSX" not in PurePosixPath(e.filename).parts
                       and not PurePosixPath(e.filename).name.startswith("._")]
            if not 1 <= len(entries) <= 30 or sum(e.file_size for e in entries) > LIMIT:
                raise ValueError("Include 1–30 CSVs totaling at most 50 MiB uncompressed.")
            return [(e.filename, archive.read(e)) for e in entries]
    except (BadZipFile, RuntimeError, EOFError, zlib.error, OSError) as exc:
        raise ValueError("Use a valid, unencrypted ZIP containing CSV files.") from exc


def unpack(filename, data):
    groups = {name: [] for name in NAMES}
    for label, content in csv_members(filename, data):
        frame = pd.read_csv(BytesIO(content), keep_default_na=False)
        headers = [re.sub(r"[ -]+", "_", c.strip().lower()) for c in frame.columns]
        frame.columns = [ALIASES.get(c, c) for c in headers]
        if frame.columns.duplicated().any():
            raise ValueError(f"{label}: duplicate columns after matching headers.")
        if "date" in frame:
            frame["date"] = pd.to_datetime(frame.date, format="%Y-%m-%d", errors="raise")
        matched = False
        for name, fields in FIELDS.items():
            if not set(fields).issubset(frame):
                continue
            matched = True
            cols = fields + (["date"] if name == "inventory_snapshot" and "date" in frame else [])
            groups[name].append(frame[cols])
        if not matched:
            nearest = min(FIELDS, key=lambda n: len(set(FIELDS[n]) - set(frame)) / len(FIELDS[n]))
            missing = sorted(set(FIELDS[nearest]) - set(frame))
            raise ValueError(f"{label}: incomplete {nearest}. Missing {', '.join(missing)}.")
    files = {}
    for name, parts in groups.items():
        if not parts:
            raise ValueError(f"Missing {name}. Include these columns in the combined CSV or a separate CSV inside the ZIP: " + ", ".join(FIELDS[name]))
        table = pd.concat(parts, ignore_index=True)
        if name == "inventory_snapshot" and "date" in table:
            if table.date.isna().any():
                raise ValueError("Use either dated stock or a single undated snapshot, not both.")
            table = table.loc[table.date.eq(table.date.max()), FIELDS[name]]
        if name != "sales_daily":
            table = table.drop_duplicates()
            if table.product_id.duplicated().any():
                raise ValueError(f"Conflicting {name} values for the same product.")
        files[name] = BytesIO(table.to_csv(index=False).encode())
    return files
