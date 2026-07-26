from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .config import DATA_DIR, HISTORY_DIR, LATEST_CSV, LATEST_JSON, LATEST_XLSX
from .gaps import CALL_ONLY_GAPS, CALL_SCRIPT
from .models import Listing


COLUMNS = [
    "Store/seller",
    "Product",
    "Condition",
    "Dimensions",
    "Wood type",
    "Price per picket",
    "Quantity available",
    "City",
    "Pickup/delivery",
    "Direct product/listing URL",
    "Date checked",
    "Inventory confidence",
    "Deal category",
    "Notes",
    "Source",
]


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)


def save_run(listings: Iterable[Listing], meta: dict) -> dict[str, Path]:
    ensure_dirs()
    rows = [listing.to_row() for listing in listings]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    history_json = HISTORY_DIR / f"run-{stamp}.json"
    history_csv = HISTORY_DIR / f"run-{stamp}.csv"

    payload = {
        "meta": meta,
        "listings": [listing.to_dict() for listing in listings],
        "rows": rows,
    }

    history_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    LATEST_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    _write_csv(history_csv, rows)
    _write_csv(LATEST_CSV, rows)
    _write_xlsx(LATEST_XLSX, rows, meta)

    return {
        "latest_json": LATEST_JSON,
        "latest_csv": LATEST_CSV,
        "latest_xlsx": LATEST_XLSX,
        "history_json": history_json,
        "history_csv": history_csv,
    }


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in COLUMNS})


def _write_xlsx(path: Path, rows: list[dict], meta: dict) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(bold=True, color="FFFFFF")
    for col, name in enumerate(COLUMNS, 1):
        cell = ws.cell(1, col, name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for r_idx, row in enumerate(rows, 2):
        for c_idx, name in enumerate(COLUMNS, 1):
            cell = ws.cell(r_idx, c_idx, row.get(name, ""))
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{max(1, len(rows)+1)}"
    widths = [28, 48, 16, 18, 18, 14, 28, 22, 18, 45, 22, 24, 14, 40, 16]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    meta_ws = wb.create_sheet("Run Meta")
    meta_ws["A1"] = "Key"
    meta_ws["B1"] = "Value"
    meta_ws["A1"].font = Font(bold=True)
    meta_ws["B1"].font = Font(bold=True)
    for idx, (key, value) in enumerate(meta.items(), 2):
        meta_ws.cell(idx, 1, str(key))
        meta_ws.cell(idx, 2, json.dumps(value) if isinstance(value, (dict, list)) else str(value))
    meta_ws.column_dimensions["A"].width = 28
    meta_ws.column_dimensions["B"].width = 80

    gap_ws = wb.create_sheet("Call-Only Manual Gaps")
    gap_ws["A1"] = "Call script"
    gap_ws["A1"].font = Font(bold=True)
    gap_ws["A2"] = CALL_SCRIPT
    gap_ws["A2"].alignment = Alignment(wrap_text=True)
    gap_ws.merge_cells("A2:E3")
    gap_headers = [
        "Channel",
        "Why cheap",
        "Action",
        "Online status",
        "Manual search tip",
    ]
    for col, name in enumerate(gap_headers, 1):
        cell = gap_ws.cell(5, col, name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(wrap_text=True)
    for r_idx, row in enumerate(CALL_ONLY_GAPS, 6):
        for c_idx, name in enumerate(gap_headers, 1):
            cell = gap_ws.cell(r_idx, c_idx, row.get(name, ""))
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate([36, 40, 42, 36, 48], 1):
        gap_ws.column_dimensions[get_column_letter(i)].width = w

    wb.save(path)