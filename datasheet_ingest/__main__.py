"""Run the whole pipeline:  python -m datasheet_ingest --pdf-dir data/datasheets --out output"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .extract import read_pdf
from .normalize import link_modules, normalize
from .qa import run_checks
from .write import write_agent_files, write_excel

CATEGORY_ORDER = {"Compute module": 0, "Developer kit": 1, "Board kit": 2, "Partner edge system": 3}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Datasheet PDFs -> Excel product catalog (no LLM).")
    ap.add_argument("--pdf-dir", type=Path, default=Path("data/datasheets"))
    ap.add_argument("--out", type=Path, default=Path("output"))
    args = ap.parse_args(argv)

    pdfs = sorted(args.pdf_dir.glob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found in {args.pdf_dir}", file=sys.stderr)
        return 1

    products, long_rows = [], []
    for pdf in pdfs:
        doc = read_pdf(pdf)
        product, rows = normalize(doc)
        products.append(product)
        long_rows += rows
        print(f"  read {pdf.name:60s} {doc.pages}p  {len(doc.rows):3d} spec rows")

    link_modules(products)
    products.sort(key=lambda p: (CATEGORY_ORDER.get(str(p.values.get("product_category")), 9),
                                 str(p.values.get("platform", "")), str(p.values.get("manufacturer", "")),
                                 str(p.values.get("product_name", ""))))
    checks = run_checks(products)

    args.out.mkdir(parents=True, exist_ok=True)
    xlsx = args.out / "nvidia_marketplace_catalog.xlsx"
    write_excel(products, long_rows, checks, xlsx)
    write_agent_files(products, checks, args.out)

    sev = {s: sum(1 for c in checks if c.severity == s) for s in ("ERROR", "WARN", "INFO", "OK")}
    print(f"\n{len(products)} products, {len(long_rows)} extracted facts -> {xlsx}")
    print("QA: " + "  ".join(f"{k} {v}" for k, v in sev.items()))
    return 1 if sev["ERROR"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
