"""Stage 2 - turn raw rows into typed catalog values, each with a source.

Rules:
  * Every value written to the catalog carries a Source (file, page, section, raw text).
  * A value that cannot be parsed into its column's type is NOT guessed: the raw
    text is kept in the long sheet and a QA flag is raised.
  * Blank means "not stated in this datasheet" - never "No" or "0".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .extract import RawDoc
from .schema import ATTRIBUTE_MAP, CATEGORY_MAP, COLUMN_BY_KEY

NUM = r"-?\d[\d,]*(?:\.\d+)?"
DASHES = "–—−\\-"  # en dash, em dash, minus sign, hyphen (escaped for [...])


@dataclass
class Source:
    file: str
    page: int | None
    section: str        # "spec table" | "summary" | "title" | "file name" | "derived"
    attribute: str      # raw attribute / pattern / rule
    raw: str            # raw text the value came from

    def short(self) -> str:
        page = f"p.{self.page}" if self.page else "-"
        return f"{self.file} {page} [{self.section}: {self.attribute}]"


@dataclass
class LongRow:
    product_id: str
    product_name: str
    spec_type: str
    attribute: str
    raw_value: str
    column_key: str
    column_header: str
    value: object
    source_file: str
    page: int | None
    section: str
    method: str
    status: str  # "mapped" | "unmapped" | "parse_error"


@dataclass
class Product:
    product_id: str
    file: str
    values: dict[str, object] = field(default_factory=dict)
    sources: dict[str, list[Source]] = field(default_factory=dict)
    issues: list[tuple[str, str, str]] = field(default_factory=list)  # (severity, check, message)

    def set(self, key: str, value, src: Source) -> None:
        if value is None or value == "":
            return
        old = self.values.get(key)
        if old is not None and old != value:
            self.issues.append(("WARN", "duplicate attribute",
                                f"{key}: '{old}' vs '{value}' ({src.short()}); kept first"))
            return
        self.values[key] = value
        self.sources.setdefault(key, []).append(src)


# ------------------------------------------------------------------ parsers
def _num(text: str) -> float | None:
    m = re.search(NUM, text)
    if not m:
        return None
    v = float(m.group(0).replace(",", ""))
    return int(v) if v.is_integer() else v


def _range(text: str) -> tuple[float, float] | None:
    m = re.search(rf"({NUM})\s*(?:[{DASHES}~]|to)\s*({NUM})", text)
    if not m:
        return None
    lo, hi = (_num(g) for g in m.groups())
    return (lo, hi)


def _dims(text: str) -> list[float] | None:
    parts = re.split(r"\s*[x×X]\s*", re.sub(r"\s*mm\s*$", "", text.strip()))
    nums = [_num(p) for p in parts]
    return nums if len(nums) == 3 and all(n is not None for n in nums) else None


def _gbe(text: str) -> float | None:
    m = re.search(rf"({NUM})\s*G(?:b|bE|igE)", text, re.I)
    return _num(m.group(1)) if m else None


def parse(kind: str, raw: str):
    """Return the typed value, or raise ValueError so the caller can flag it."""
    raw = raw.strip()
    if kind == "text":
        return raw
    if kind == "yes":
        if raw.lower() in {"yes", "y", "true"}:
            return "Yes"
        if raw.lower() in {"no", "n", "false"}:
            return "No"
        raise ValueError(raw)
    if kind in {"int", "float"}:
        v = _num(raw)
        if v is None:
            raise ValueError(raw)
        return int(v) if kind == "int" else v
    if kind in {"range_min", "range_max"}:
        r = _range(raw)
        if r is None:
            single = _num(raw)
            if single is None:
                raise ValueError(raw)
            r = (single, single)
        return r[0] if kind == "range_min" else r[1]
    if kind in {"dim0", "dim1", "dim2"}:
        d = _dims(raw)
        if d is None:
            raise ValueError(raw)
        return d[int(kind[-1])]
    if kind == "gbe":
        v = _gbe(raw)
        if v is None:
            raise ValueError(raw)
        return v
    raise ValueError(f"unknown kind {kind}")


# ------------------------------------------------------------------ summary facts
CPU_PATTERN = re.compile(r"\b(Cortex-A\d+\w*|Neoverse-\w+|Carmel|Denver)\b")


def _summary_facts(summary: str) -> dict[str, tuple[object, str]]:
    """Facts that only exist in prose. Returns key -> (value, pattern description)."""
    out: dict[str, tuple[object, str]] = {}
    cpus = list(dict.fromkeys(CPU_PATTERN.findall(summary)))
    if cpus:
        out["cpu_model"] = (" + ".join(cpus), "CPU core name")
    if m := re.search(r"\$\s?(\d[\d,]*(?:\.\d+)?)", summary):
        out["price_usd"] = (_num(m.group(1)), "'$<price>'")
    if m := re.search(r"P/N\s*([\w-]+)", summary):
        out["part_number"] = (m.group(1), "'P/N <number>' (first)")
    if m := re.search(r"lifecycle\s*\(until\s*(\d{4})\)", summary, re.I):
        out["lifecycle_until"] = (int(m.group(1)), "'lifecycle (until YYYY)'")
    if re.search(r"\bwith ECC\b", summary, re.I):
        out["ecc_memory"] = ("Yes", "'with ECC'")
    if m := re.search(rf"({NUM})\s+(INT8|FP8|FP16|FP4)\s+(TOPS|TFLOPS)(?:\s*\(([^)]*)\))?", summary):
        qual = m.group(4) or ""
        qual = ", ".join(q.strip() for q in qual.split(",") if q.strip().lower() in {"sparse", "dense"})
        basis = f"{m.group(2)} {m.group(3)}" + (f" ({qual})" if qual else "")
        out["_basis_hint"] = ((_num(m.group(1)), basis), f"'<n> {m.group(2)} {m.group(3)}'")
    return out


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


# ------------------------------------------------------------------ main
def normalize(doc: RawDoc) -> tuple[Product, list[LongRow]]:
    pid = _slug(re.sub(r"_datasheet$", "", doc.file.rsplit(".", 1)[0], flags=re.I))
    p = Product(product_id=pid, file=doc.file)
    long_rows: list[LongRow] = []
    for w in doc.warnings:
        p.issues.append(("ERROR", "extraction", w))

    p.set("product_id", pid, Source(doc.file, None, "file name", "file name", doc.file))
    p.set("product_name", doc.title, Source(doc.file, doc.title_page, "title", "title", doc.title))
    p.set("summary", doc.summary, Source(doc.file, doc.summary_page, "summary", "summary", doc.summary))
    p.set("source_file", doc.file, Source(doc.file, None, "file name", "file name", doc.file))

    # ---- spec table rows
    for r in doc.rows:
        targets = ATTRIBUTE_MAP.get(r.attribute)
        if targets is None:  # unknown attribute -> keep it, typed as text, flag for review
            key = "x_" + _slug(r.attribute)
            p.set(key, r.value, Source(doc.file, r.page, "spec table", r.attribute, r.value))
            p.issues.append(("WARN", "unmapped attribute",
                             f"'{r.attribute}' = '{r.value}' (p.{r.page}) stored as text column '{key}'"))
            long_rows.append(LongRow(pid, doc.title, r.spec_type, r.attribute, r.value, key, r.attribute,
                                     r.value, doc.file, r.page, "spec table", r.method, "unmapped"))
            continue
        for key, kind in targets:
            col = COLUMN_BY_KEY[key]
            src = Source(doc.file, r.page, "spec table", r.attribute, r.value)
            try:
                val = parse(kind, r.value)
                status = "mapped"
                p.set(key, val, src)
            except ValueError:
                val, status = None, "parse_error"
                p.issues.append(("WARN", "parse error",
                                 f"'{r.attribute}' = '{r.value}' (p.{r.page}) could not be parsed as {kind}; left blank"))
            long_rows.append(LongRow(pid, doc.title, r.spec_type, r.attribute, r.value, key, col.header,
                                     val, doc.file, r.page, "spec table", r.method, status))

    # ---- facts from the summary paragraph
    facts = _summary_facts(doc.summary)
    for key, (val, pattern) in facts.items():
        if key == "_basis_hint":
            continue
        src = Source(doc.file, doc.summary_page, "summary", pattern, doc.summary)
        p.set(key, val, src)
        long_rows.append(LongRow(pid, doc.title, "Summary", pattern, str(val), key, COLUMN_BY_KEY[key].header,
                                 val, doc.file, doc.summary_page, "summary", "regex", "mapped"))
    # AI performance basis: table wins; otherwise use the summary only if its number
    # matches a TOPS value we already have (so we never attach a basis to the wrong figure).
    if "_basis_hint" in facts and "ai_perf_basis" not in p.values:
        (num, basis), pattern = facts["_basis_hint"]
        if basis.endswith("TOPS") or "TOPS" in basis:
            matched = [k for k in ("ai_tops", "ai_tops_super") if p.values.get(k) == num]
            if matched:
                label = basis + (" (stated for the Super mode figure)" if matched == ["ai_tops_super"] else "")
                p.set("ai_perf_basis", label, Source(doc.file, doc.summary_page, "summary", pattern, doc.summary))
                long_rows.append(LongRow(pid, doc.title, "Summary", pattern, label, "ai_perf_basis",
                                         COLUMN_BY_KEY["ai_perf_basis"].header, label, doc.file,
                                         doc.summary_page, "summary", "regex", "mapped"))

    # ---- derived identity fields
    if "manufacturer" not in p.values and doc.file.upper().startswith("NVIDIA_"):
        p.set("manufacturer", "NVIDIA", Source(doc.file, None, "file name", "file name prefix 'NVIDIA_'", doc.file))
    dt = p.values.get("device_type")
    if dt:
        cat = CATEGORY_MAP.get(str(dt), str(dt))
        p.set("product_category", cat, Source(doc.file, p.sources["device_type"][0].page, "derived",
                                              "Device Type", str(dt)))
    elif p.values.get("manufacturer") and p.values["manufacturer"] != "NVIDIA":
        p.set("product_category", "Partner edge system",
              Source(doc.file, p.sources["manufacturer"][0].page, "derived",
                     "partner Manufacturer and no Device Type", str(p.values["manufacturer"])))

    pages = sorted({s.page for srcs in p.sources.values() for s in srcs if s.page})
    p.values["source_pages"] = ", ".join(str(x) for x in pages)
    p.sources["source_pages"] = [Source(doc.file, None, "derived", "pages of all values", p.values["source_pages"])]
    return p, long_rows


def link_modules(products: list[Product]) -> None:
    """Cross-document step: point each partner system at the module row it is built on."""
    by_name = {str(p.values.get("product_name", "")).lower(): p for p in products}
    modules = [p for p in products if p.values.get("product_category") == "Compute module"]
    for p in products:
        if p.values.get("product_category") != "Partner edge system":
            continue
        mod = p.values.get("compute_module")
        fam = p.values.get("module_family")
        if mod:
            hit = by_name.get(str(mod).lower())
            text = hit.values["product_name"] if hit else f"Not in catalog ({mod} has no datasheet in this set)"
            src_page = p.sources["compute_module"][0].page
            rule = "exact name match of 'Compute Modules'"
        elif fam:
            fam_mods = [m for m in modules if m.values.get("module_family") == fam]
            mem = p.values.get("memory_gb")
            names = ", ".join(m.values["product_name"] for m in fam_mods)
            same_mem = [m for m in fam_mods if m.values.get("memory_gb") == mem]
            if mem is not None and len(same_mem) == 1:
                text = f"{same_mem[0].values['product_name']} (inferred: same family and memory)"
            elif mem is None and len(fam_mods) == 1:
                text = f"{names} (inferred: only {fam} module in catalog; system memory not stated)"
            elif fam_mods and mem is not None:
                text = f"Not in catalog: {mem:g} GB {fam} variant (catalog only has {names})"
            elif fam_mods:
                text = f"Unclear: family {fam}, catalog has {names}"
            else:
                text = f"Not in catalog (no {fam} module datasheet in this set)"
            src_page = p.sources["module_family"][0].page
            rule = "family + memory match"
        else:
            continue
        p.set("module_in_catalog", text, Source(p.file, src_page, "derived", rule, str(mod or fam)))
