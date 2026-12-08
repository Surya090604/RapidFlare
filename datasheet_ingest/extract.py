"""Stage 1 - read a datasheet PDF into raw, page-tagged records.

No interpretation happens here: we only pull out
  * the product title (largest font on page 1),
  * the summary paragraph (body text between the title and the spec table),
  * every row of the "Spec type | Attribute | Value" table, with its page number.

Two strategies are used so a single layout quirk does not silently drop data:
  1. pdfplumber's ruled-table detector (works for the current datasheet template);
  2. a word-coordinate fallback that finds the "Spec type / Attribute / Value"
     header and slices every following line into columns by x-position.
If both fail on a page that clearly contains specs, the document is reported
in the QA sheet instead of being skipped quietly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

HEADER = ("spec type", "attribute", "value")


@dataclass
class RawRow:
    spec_type: str
    attribute: str
    value: str
    page: int
    method: str  # "ruled-table" | "word-columns"


@dataclass
class RawDoc:
    file: str
    pages: int
    title: str
    title_page: int
    summary: str
    summary_page: int
    rows: list[RawRow] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _clean(text: str | None) -> str:
    """Join wrapped cell lines and normalise whitespace (keeps unicode like '–', '×', '°')."""
    if text is None:
        return ""
    return re.sub(r"\s+", " ", text.replace(" ", " ")).strip()


def _is_header(cells: list[str]) -> bool:
    return tuple(c.lower() for c in cells[:3]) == HEADER


# ---------------------------------------------------------------- title/summary
def _title_and_summary(page) -> tuple[str, str]:
    words = page.extract_words(extra_attrs=["size", "fontname"], keep_blank_chars=False)
    if not words:
        return "", ""
    # Ignore the footer ("Page N") and anything below the spec-table heading.
    spec_heading_top = min(
        (w["top"] for w in words if w["text"] == "Specifications"), default=page.height
    )
    body = [w for w in words if w["top"] < spec_heading_top]
    if not body:
        return "", ""
    max_size = max(w["size"] for w in body)
    title_words = [w for w in body if abs(w["size"] - max_size) < 0.5]
    title_bottom = max(w["bottom"] for w in title_words)
    title = " ".join(w["text"] for w in sorted(title_words, key=lambda w: (round(w["top"]), w["x0"])))
    summary_words = [w for w in body if w["top"] >= title_bottom - 1 and abs(w["size"] - max_size) >= 0.5]
    summary_words.sort(key=lambda w: (round(w["top"]), w["x0"]))
    summary = " ".join(w["text"] for w in summary_words)
    return _clean(title), _clean(summary)


# ---------------------------------------------------------------- strategy 1
def _rows_from_ruled_tables(page, page_no: int) -> list[RawRow]:
    rows: list[RawRow] = []
    for table in page.extract_tables():
        for cells in table:
            cells = [_clean(c) for c in cells]
            if len(cells) < 3 or _is_header(cells) or not any(cells):
                continue
            spec_type, attribute, value = cells[0], cells[1], " ".join(c for c in cells[2:] if c)
            if attribute:
                rows.append(RawRow(spec_type, attribute, value, page_no, "ruled-table"))
    return rows


# ---------------------------------------------------------------- strategy 2
def _rows_from_word_columns(page, page_no: int) -> list[RawRow]:
    """Fallback for tables without ruling lines: use the header's x-positions as column cuts."""
    words = page.extract_words()
    lines: dict[int, list[dict]] = {}
    for w in words:
        lines.setdefault(round(w["top"]), []).append(w)
    ordered = [sorted(ws, key=lambda w: w["x0"]) for _, ws in sorted(lines.items())]

    cut_attr = cut_val = None
    rows: list[RawRow] = []
    for ws in ordered:
        text = " ".join(w["text"] for w in ws).lower()
        if text.startswith("spec type attribute value"):
            cut_attr = next(w["x0"] for w in ws if w["text"].lower() == "attribute") - 2
            cut_val = next(w["x0"] for w in ws if w["text"].lower() == "value") - 2
            continue
        if cut_attr is None or re.fullmatch(r"page \d+", text):
            continue
        cols = ["", "", ""]
        for w in ws:
            idx = 0 if w["x0"] < cut_attr else 1 if w["x0"] < cut_val else 2
            cols[idx] = (cols[idx] + " " + w["text"]).strip()
        if cols[0] or not rows:  # a new row starts with a spec type
            if cols[1]:
                rows.append(RawRow(cols[0], cols[1], cols[2], page_no, "word-columns"))
        else:  # wrapped continuation line of the previous row
            prev = rows[-1]
            prev.attribute = _clean(prev.attribute + " " + cols[1])
            prev.value = _clean(prev.value + " " + cols[2])
    return rows


# ---------------------------------------------------------------- public API
def read_pdf(path: Path) -> RawDoc:
    with pdfplumber.open(path) as pdf:
        title, summary = _title_and_summary(pdf.pages[0])
        doc = RawDoc(
            file=path.name, pages=len(pdf.pages), title=title, title_page=1,
            summary=summary, summary_page=1,
        )
        for page_no, page in enumerate(pdf.pages, start=1):
            rows = _rows_from_ruled_tables(page, page_no)
            if not rows:
                rows = _rows_from_word_columns(page, page_no)
                if rows:
                    doc.warnings.append(f"p.{page_no}: no ruled table found, used word-column fallback")
            if not rows and "Spec type" in (page.extract_text() or ""):
                doc.warnings.append(f"p.{page_no}: spec header present but no rows extracted")
            doc.rows.extend(rows)
    if not doc.title:
        doc.warnings.append("no title found on page 1")
    if not doc.rows:
        doc.warnings.append("no specification rows extracted")
    return doc
