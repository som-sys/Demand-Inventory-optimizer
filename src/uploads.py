"""Convert CSV, Excel and ZIP uploads to the three validated input streams."""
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


TYPES = (".csv", ".xls", ".xlsx")


def members(filename, data):
    if filename.lower().endswith(TYPES):
        yield filename, data
        return
    if not filename.lower().endswith(".zip"):
        raise ValueError("Choose CSV, XLS, XLSX or ZIP files.")
    try:
        with ZipFile(BytesIO(data)) as archive:
            found = False
            for entry in archive.infolist():
                path = PurePosixPath(entry.filename)
                if "__MACOSX" in path.parts or path.name.startswith(("._", "~$")):
                    continue
                if path.suffix.lower() in TYPES:
                    found = True
                    if entry.file_size > LIMIT:
                        raise ValueError("An archived file exceeds 50 MiB.")
                    yield f"{filename} / {path}", archive.read(entry)
            if not found:
                raise ValueError("No CSV or Excel files found in the ZIP.")
    except (BadZipFile, RuntimeError, EOFError, zlib.error, OSError) as exc:
        raise ValueError("Use a valid, unencrypted ZIP containing CSV or Excel files.") from exc


def read_tables(uploads):
    tables = []
    size = 0
    if sum(len(data) for _, data in uploads) > LIMIT:
        raise ValueError("Keep the combined upload under 50 MiB.")
    for filename, data in uploads:
        for label, content in members(filename, data):
            try:
                if label.lower().endswith(".xlsx"):
                    with ZipFile(BytesIO(content)) as book:
                        size += sum(e.file_size for e in book.infolist())
                else:
                    size += len(content)
                if size > LIMIT:
                    raise OverflowError
                if label.lower().endswith(".csv"):
                    tables.append((label, pd.read_csv(BytesIO(content), keep_default_na=False)))
                else:
                    engine = "xlrd" if label.lower().endswith(".xls") else "openpyxl"
                    with pd.ExcelFile(BytesIO(content), engine=engine) as book:
                        if len(book.sheet_names) + len(tables) > 30:
                            raise OverflowError
                        for sheet in book.sheet_names:
                            frame = book.parse(sheet, keep_default_na=False)
                            if not frame.empty:
                                tables.append((f"{label} / {sheet}", frame))
                if len(tables) > 30:
                    raise OverflowError
            except OverflowError as exc:
                raise ValueError("Use up to 30 tables and 50 MiB of expanded data.") from exc
            except Exception as exc:
                raise ValueError(f"Cannot read {label}. Use UTF-8 CSV or an unencrypted Excel workbook.") from exc
    if not tables:
        raise ValueError("No populated tables found.")
    return tables


def guess(column):
    key = re.sub(r"[ -]+", "_", str(column).strip().lower())
    return ALIASES.get(key, key)


def unpack(filename, data):
    return assemble(read_tables([(filename, data)]))


def assemble(tables):
    groups = {name: [] for name in NAMES}
    for label, source in tables:
        frame = source.copy()
        frame.columns = [guess(c) for c in frame.columns]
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
            raise ValueError(f"Missing {name}. Include these columns in this table or another uploaded file or sheet: " + ", ".join(FIELDS[name]))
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
