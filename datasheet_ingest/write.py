"""Stage 4 - write the catalog workbook (+ agent-ready JSON/CSV)."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .normalize import LongRow, Product
from .qa import Check
from .schema import COLUMNS, Column

GROUP_FILL = {
    "Identity": "1F3864", "Compute": "2E75B6", "AI performance": "7030A0", "Memory & storage": "548235",
    "Power": "C55A11", "Thermal": "C00000", "Mechanical & environmental": "7F6000",
    "I/O & connectivity": "0E7C7B", "Software & compliance": "595959", "From summary text": "BF8F00",
    "Provenance": "404040",
}
SEV_FILL = {"ERROR": "F8CBAD", "WARN": "FFE699", "INFO": "DDEBF7", "OK": "E2EFDA"}
HDR_FONT = Font(bold=True, color="FFFFFF")
THIN = Border(bottom=Side(style="thin", color="BFBFBF"))
WIDE_TEXT = {"summary", "module_in_catalog", "shock_rating", "vibration_rating", "certifications",
             "op_temp_condition", "humidity_rating", "dimensions_mm", "m2_keys", "form_factor"}


def _columns(products: list[Product]) -> list[Column]:
    """Schema columns, then any auto-created columns for unmapped attributes."""
    cols = list(COLUMNS)
    known = {c.key for c in cols}
    for p in products:
        for k in p.values:
            if k not in known:
                cols.insert(-2, Column(k, k[2:].replace("_", " ").title() + " (unmapped)",
                                       "Software & compliance", "text", "Auto-created from an unmapped attribute."))
                known.add(k)
    return cols


def _header(ws, headers: list[str], fills: list[str] | None = None) -> None:
    for i, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=i, value=h)
        cell.font = HDR_FONT
        cell.fill = PatternFill("solid", fgColor=(fills[i - 1] if fills else "1F3864"))
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[1].height = 45
    ws.freeze_panes = "A2"


def _source_text(p: Product, key: str) -> str:
    return " | ".join(s.short() for s in p.sources.get(key, []))


def write_excel(products: list[Product], long_rows: list[LongRow], checks: list[Check], path: Path) -> None:
    cols = _columns(products)
    wb = Workbook()

    # ---------------------------------------------------------------- Catalog
    ws = wb.active
    ws.title = "Catalog"
    _header(ws, [c.header for c in cols], [GROUP_FILL.get(c.group, "1F3864") for c in cols])
    for r, p in enumerate(products, start=2):
        for c_i, col in enumerate(cols, start=1):
            val = p.values.get(col.key)
            cell = ws.cell(row=r, column=c_i, value=val)
            cell.border = THIN
            cell.alignment = Alignment(vertical="top", wrap_text=col.key in WIDE_TEXT)
            if val is not None and col.key not in {"source_file", "source_pages", "product_id"}:
                cell.comment = Comment("Source: " + _source_text(p, col.key), "pipeline", width=380, height=90)
        ws.row_dimensions[r].height = 30
    for c_i, col in enumerate(cols, start=1):
        width = (60 if col.key == "summary" else 34 if col.key in WIDE_TEXT
                 else 32 if col.key in {"product_name", "product_id", "source_file"}
                 else 20 if col.key in {"product_category", "device_type", "module_family", "platform",
                                         "compute_module", "manufacturer", "product_line", "cpu_model",
                                         "ai_perf_basis", "sdk_support", "marketplace", "partner_programs"}
                 else 14)
        ws.column_dimensions[get_column_letter(c_i)].width = width
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(products) + 1}"

    # ---------------------------------------------------------------- Sources (same grid, provenance per cell)
    ws = wb.create_sheet("Sources")
    _header(ws, [c.header for c in cols], [GROUP_FILL.get(c.group, "1F3864") for c in cols])
    for r, p in enumerate(products, start=2):
        for c_i, col in enumerate(cols, start=1):
            if col.key == "product_name":
                ws.cell(row=r, column=c_i, value=p.values.get("product_name"))
            elif col.key in p.sources:
                ws.cell(row=r, column=c_i, value=_source_text(p, col.key))
    for c_i in range(1, len(cols) + 1):
        ws.column_dimensions[get_column_letter(c_i)].width = 30
    ws.freeze_panes = "C2"

    # ---------------------------------------------------------------- Specs_Long
    ws = wb.create_sheet("Specs_Long")
    hdr = ["Product ID", "Product Name", "Spec Type", "Attribute (as printed)", "Value (as printed)",
           "Catalog Column", "Normalised Value", "Source File", "Page", "Section", "Extraction Method", "Status"]
    _header(ws, hdr)
    for i, lr in enumerate(long_rows, start=2):
        for j, v in enumerate([lr.product_id, lr.product_name, lr.spec_type, lr.attribute, lr.raw_value,
                               lr.column_header, lr.value, lr.source_file, lr.page, lr.section, lr.method,
                               lr.status], start=1):
            ws.cell(row=i, column=j, value=v)
    for j, w in enumerate([24, 30, 14, 36, 40, 32, 18, 44, 6, 12, 14, 12], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.auto_filter.ref = f"A1:L{len(long_rows) + 1}"

    # ---------------------------------------------------------------- QA
    ws = wb.create_sheet("QA_Checks")
    _header(ws, ["Severity", "Product", "Check Family", "Check", "Detail", "Source"])
    for i, c in enumerate(checks, start=2):
        for j, v in enumerate([c.severity, c.product, c.family, c.check, c.detail, c.source], start=1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.fill = PatternFill("solid", fgColor=SEV_FILL[c.severity])
            cell.alignment = Alignment(wrap_text=j == 5, vertical="top")
    for j, w in enumerate([9, 34, 18, 34, 90, 60], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.auto_filter.ref = f"A1:F{len(checks) + 1}"

    # ---------------------------------------------------------------- Data dictionary
    ws = wb.create_sheet("Data_Dictionary")
    _header(ws, ["Column", "Key", "Group", "Type", "Unit", "Filled (of %d)" % len(products), "Fed By", "Description"])
    feeders: dict[str, set[str]] = {}
    for lr in long_rows:
        feeders.setdefault(lr.column_key, set()).add(lr.attribute if lr.section == "spec table" else f"summary {lr.attribute}")
    for i, col in enumerate(cols, start=2):
        filled = sum(1 for p in products if p.values.get(col.key) is not None)
        fed = "; ".join(sorted(feeders.get(col.key, set()))) or {
            "product_id": "file name", "product_name": "title (largest text, page 1)",
            "summary": "paragraph under the title", "source_file": "file name", "source_pages": "derived",
            "manufacturer": "file name", "product_category": "derived from Device Type / Manufacturer",
            "module_in_catalog": "derived: cross-document match"}.get(col.key, "")
        if col.key == "manufacturer":
            fed += "; file name (NVIDIA datasheets)"
        if col.key == "product_category":
            fed = "derived from Device Type / Manufacturer"
        for j, v in enumerate([col.header, col.key, col.group, col.kind, col.unit, filled, fed, col.description], start=1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.alignment = Alignment(wrap_text=j in (7, 8), vertical="top")
        ws.cell(row=i, column=3).fill = PatternFill("solid", fgColor=GROUP_FILL.get(col.group, "1F3864"))
        ws.cell(row=i, column=3).font = Font(color="FFFFFF")
    for j, w in enumerate([32, 24, 24, 10, 8, 10, 40, 80], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w

    # ---------------------------------------------------------------- About
    ws = wb.create_sheet("About", 0)
    counts = {s: sum(1 for c in checks if c.severity == s) for s in ("ERROR", "WARN", "INFO", "OK")}
    lines = [
        ("NVIDIA Marketplace - product catalog", True),
        (f"Built {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} by datasheet_ingest from {len(products)} datasheet PDFs. No LLM in the pipeline.", False),
        ("", False),
        ("Sheets", True),
        ("Catalog - one row per product, typed columns with units in the header. Hover any cell to see its source (file, page, attribute).", False),
        ("Sources - same grid as Catalog; each cell holds the file + page + raw attribute the value came from.", False),
        ("Specs_Long - every extracted fact (one row per attribute per product), raw text next to the normalised value.", False),
        ("QA_Checks - automatic checks: summary vs table, system vs module datasheet, internal rules, completeness.", False),
        ("Data_Dictionary - what each column means, its unit, fill rate and which datasheet attribute feeds it.", False),
        ("", False),
        ("How to read blanks", True),
        ("Blank = the datasheet does not state it. It never means 'No' or '0'. A 0 in the catalog is a 0 printed in the datasheet.", False),
        ("Header colours group columns: identity, compute, AI performance, memory, power, thermal, mechanical, I/O, software, summary-derived (gold), provenance.", False),
        ("", False),
        ("QA result", True),
        (f"ERROR {counts['ERROR']}  |  WARN {counts['WARN']}  |  INFO {counts['INFO']}  |  OK {counts['OK']}", False),
    ]
    for i, (text, bold) in enumerate(lines, start=1):
        cell = ws.cell(row=i, column=1, value=text)
        cell.font = Font(bold=bold, size=14 if i == 1 else 11)
    ws.column_dimensions["A"].width = 140

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def write_agent_files(products: list[Product], checks: list[Check], out_dir: Path) -> None:
    """Same data, in formats an agent platform can ingest directly."""
    cols = _columns(products)
    records = []
    for p in products:
        rec = {c.header: p.values[c.key] for c in cols if p.values.get(c.key) is not None}
        rec["_sources"] = {c.header: _source_text(p, c.key) for c in cols
                           if c.key in p.sources and c.key not in {"source_pages"}}
        rec["_data_notes"] = [f"{c.severity}: {c.check} - {c.detail}" for c in checks
                              if c.product == p.values.get("product_name") and c.severity in {"WARN", "ERROR"}]
        records.append(rec)
    (out_dir / "catalog.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    # Compact text version for chat-based agents (paste-able as project knowledge).
    # Same values and pages as the JSON; page is only marked when it is not page 1.
    skip = {"product_id", "product_name", "source_file", "source_pages", "summary"}
    lines = ["# NVIDIA Marketplace product catalog (generated by datasheet_ingest - do not edit)",
             "",
             "Format: one section per product. `Field (unit): value`. Every value comes from the named "
             "datasheet, page 1, unless marked [p.2]. Values marked [summary] come from the datasheet's "
             "summary paragraph, [derived] are computed by the pipeline. A field that is absent is NOT "
             "stated in the datasheet (never assume 'No'). 'Data notes' are known datasheet inconsistencies.",
             ""]
    for p in products:
        lines.append(f"## {p.values.get('product_name')}")
        lines.append(f"Source: {p.file}")
        parts = []
        for c in cols:
            if c.key in skip or p.values.get(c.key) is None:
                continue
            srcs = p.sources.get(c.key, [])
            tag = ""
            if srcs and srcs[0].section == "summary":
                tag = " [summary]"
            elif srcs and srcs[0].section in {"derived", "file name"}:
                tag = " [derived]"
            elif srcs and srcs[0].page and srcs[0].page != 1:
                tag = f" [p.{srcs[0].page}]"
            parts.append(f"{c.header}: {p.values[c.key]}{tag}")
        lines.append("; ".join(parts))
        notes = [f"{c.check} - {c.detail}" for c in checks
                 if c.product == p.values.get("product_name") and c.severity in {"WARN", "ERROR"}]
        if notes:
            lines.append("Data notes: " + " | ".join(notes))
        lines.append(f"Summary (as printed, p.1): {p.values.get('summary', '')}")
        lines.append("")
    (out_dir / "catalog_agent.md").write_text("\n".join(lines), encoding="utf-8")

    with open(out_dir / "catalog.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([c.header for c in cols])
        for p in products:
            w.writerow(["" if p.values.get(c.key) is None else p.values.get(c.key) for c in cols])
