"""Accuracy tests for the catalog.

1. Independent re-read: every fact taken from a spec table must be findable on the
   page it claims to come from, using a *different* PDF reader (poppler's pdftotext).
2. Row counts per document must match the number of spec rows pdftotext sees.
3. Golden values hand-checked against the PDFs.
4. Every catalog value carries a source (file + page, or an explicit derivation).

Run:  python -m pytest -q
"""
from __future__ import annotations

import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

import pytest

from datasheet_ingest.extract import read_pdf
from datasheet_ingest.normalize import link_modules, normalize

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "data" / "datasheets"
PDFS = sorted(PDF_DIR.glob("*.pdf"))
pytestmark = pytest.mark.skipif(not PDFS, reason="put the datasheet PDFs in data/datasheets/")


@lru_cache(maxsize=None)
def built():
    products, rows = [], []
    for pdf in PDFS:
        p, r = normalize(read_pdf(pdf))
        products.append(p)
        rows += r
    link_modules(products)
    return {p.values["product_name"]: p for p in products}, rows


@lru_cache(maxsize=None)
def poppler_page(file: str, page: int) -> str:
    # -enc UTF-8 + explicit decode: on Windows, text=True would otherwise decode with cp1252
    # and turn '–', '°', '×' into mojibake.
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", "-f", str(page), "-l", str(page),
                          str(PDF_DIR / file), "-"],
                         capture_output=True, encoding="utf-8", check=True).stdout
    return out


def tokens(text: str) -> list[str]:
    return [t for t in re.split(r"\s+", text) if t]


needs_poppler = pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext not installed")


@needs_poppler
def test_every_table_fact_is_on_its_page():
    _, rows = built()
    missing = []
    for r in rows:
        if r.section != "spec table":
            continue
        page_tokens = set(tokens(poppler_page(r.source_file, r.page)))
        for t in tokens(r.attribute) + tokens(r.raw_value):
            if t not in page_tokens:
                missing.append(f"{r.source_file} p.{r.page}: '{t}' from {r.attribute}={r.raw_value}")
    assert not missing, "\n".join(missing[:20])


SPEC_TYPES = r"(I/O|Power|Memory|Storage|Compute|Thermal|Identity|Software|Ecosystem|Compliance|Mechanical|" \
             r"Performance|Connectivity|Compatibility|Application|Environmental)"


@needs_poppler
def test_row_count_matches_second_reader():
    _, rows = built()
    for pdf in PDFS:
        # a range attribute (e.g. Power Envelope) feeds several columns -> count distinct (page, attribute)
        n_pdfplumber = len({(r.page, r.attribute) for r in rows if r.source_file == pdf.name and r.section == "spec table"})
        text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pdf), "-"],
                              capture_output=True, encoding="utf-8").stdout
        n_poppler = sum(1 for line in text.splitlines() if re.match(rf"^\s{{0,2}}{SPEC_TYPES}\s{{2,}}\S", line))
        assert n_pdfplumber == n_poppler, f"{pdf.name}: pdfplumber {n_pdfplumber} vs pdftotext {n_poppler}"


GOLDEN = [
    ("Jetson AGX Orin 64GB", "ai_tops", 275), ("Jetson AGX Orin 64GB", "mem_bw_gbps", 204.8),
    ("Jetson AGX Orin 32GB", "ai_tops_super", 241), ("Jetson AGX Orin 32GB", "power_super_max_w", 60),
    ("Jetson AGX Orin 32GB", "ai_perf_basis", "INT8 TOPS (sparse, Base)"),
    ("Jetson AGX Orin Industrial", "module_max_ttp_c", 85), ("Jetson AGX Orin Industrial", "power_max_w", 75),
    ("Jetson AGX Thor T5000", "fp4_tflops", 2070), ("Jetson AGX Thor T5000", "fp32_tflops", 8.064),
    ("Jetson AGX Thor T5000", "module_max_tj_c", 115), ("Jetson T4000", "ai_tops", 600),
    ("Jetson T4000", "module_max_ttp_c", 75), ("Jetson Nano", "tensor_cores", 0),
    ("Jetson Nano", "form_factor", "260-pin SO-DIMM (69.6x45mm)"), ("Jetson TX2", "power_min_w", 7.5),
    ("Jetson TX2", "lifecycle_status", "EOL"), ("Jetson TX2", "cpu_model", "Denver + Cortex-A57"),
    ("Jetson Orin NX 16GB", "power_max_w", 25), ("Jetson Orin NX 16GB", "power_super_max_w", 40),
    ("Jetson Orin Nano 8GB", "mem_bw_super_gbps", 102), ("Jetson Xavier NX 16GB", "module_max_tj_c", 90),
    ("IGX T5000", "part_number", "900-23834-0080-000"), ("IGX Orin 700", "ai_tops", 1705),
    ("IGX Orin 700", "lifecycle_until", 2033), ("IGX Orin 700", "ecc_memory", "Yes"),
    ("IGX Thor Developer Kit Mini", "length_mm", 243.19), ("IGX Thor Developer Kit Mini", "max_ethernet_gbps", 25),
    ("Jetson Orin Nano Super Developer Kit", "price_usd", 249), ("Jetson Orin Nano Super Developer Kit", "op_temp_max_c", 35),
    ("Blox - MX1010-1", "ip_rating", "IP67"), ("Blox - MX1010-1", "op_temp_min_c", -25), ("Blox - MX1010-1", "dio_total", 12),
    ("AIB-MN33-S1", "max_power_consumption_w", 78), ("AIB-MN33-S1", "poe_budget_w", 30), ("AIB-MN33-S1", "usb_ports", 4),
    ("AIB-MN33-S1", "vibration_rating", "1 Grms, IEC 60068-2-64, random, 5 ~ 500 Hz, 1 hr/axis"),
    ("NRU-120S", "weight_g", 2700), ("NRU-120S", "power_input_max_v", 35), ("NRU-120S", "poe_ports", 4),
    ("NRU-120S", "certifications", "CE, FCC Class A, EN 55032, EN 55035, MIL-STD-810G"),
    ("reComputer Industrial J2012", "pcie_max_gen", 4), ("reComputer Industrial J2012", "mounting", "Desktop, DIN rail, Wall mount, VESA"),
    ("EAC-2100", "gmsl_camera_inputs", 4), ("EAC-2100", "power_input_min_v", 9), ("EAC-2100", "application_domains", "railway"),
]


@pytest.mark.parametrize("product,key,expected", GOLDEN)
def test_golden_values(product, key, expected):
    products, _ = built()
    assert products[product].values.get(key) == expected


def test_blank_is_not_no():
    products, _ = built()
    # Vecow lists no Wi-Fi row -> blank, not "No"
    assert products["EAC-2100"].values.get("wifi_bt") is None
    # Nano states 0 tensor cores -> 0, not blank
    assert products["Jetson Nano"].values.get("tensor_cores") == 0


def test_every_value_has_a_source():
    products, _ = built()
    for name, p in products.items():
        for key, val in p.values.items():
            srcs = p.sources.get(key)
            assert srcs, f"{name}.{key} has no source"
            for s in srcs:
                assert s.file == p.file
                assert s.page is not None or s.section in {"file name", "derived"}, f"{name}.{key}"


def test_no_unmapped_or_unparsed_attributes():
    _, rows = built()
    bad = [f"{r.source_file}: {r.attribute}={r.raw_value} ({r.status})" for r in rows if r.status != "mapped"]
    assert not bad, "\n".join(bad)


def test_module_links():
    products, _ = built()
    assert products["NRU-120S"].values["module_in_catalog"] == "Jetson AGX Xavier 32GB"
    assert products["EAC-2100"].values["module_in_catalog"].startswith("Not in catalog")
    assert products["AIB-MN33-S1"].values["module_in_catalog"].startswith("Not in catalog")


def test_fallback_extractor_agrees_with_primary():
    """The word-coordinate fallback must reproduce the ruled-table result exactly,
    so a datasheet that loses its table borders still parses the same."""
    import pdfplumber

    from datasheet_ingest.extract import _rows_from_ruled_tables, _rows_from_word_columns

    for pdf_path in PDFS:
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                a = [(r.spec_type, r.attribute, r.value) for r in _rows_from_ruled_tables(page, i)]
                b = [(r.spec_type, r.attribute, r.value) for r in _rows_from_word_columns(page, i)]
                assert a == b, f"{pdf_path.name} p.{i}"
