"""Stage 3 - automatic checks on the catalog (no LLM, just rules).

Four families of checks; every check that runs is written to the QA sheet, so a
reviewer can see what passed as well as what failed:
  1. summary-vs-table   numbers in the summary sentence must agree with the spec table
  2. cross-document     a kit/system must agree with the module datasheet it is built on
  3. internal rules     e.g. DI + DO = total DIO, Super mode >= base mode, fanless-but-needs-airflow
  4. completeness       fields a product of that category is expected to state
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .normalize import Product

OK, INFO, WARN, ERROR = "OK", "INFO", "WARN", "ERROR"


@dataclass
class Check:
    severity: str
    product: str
    family: str
    check: str
    detail: str
    source: str


def _n(s: str) -> float:
    v = float(s.replace(",", ""))
    return int(v) if v.is_integer() else v


def _fmt(v) -> str:
    return f"{v:g}" if isinstance(v, float) else str(v)


# ------------------------------------------------------------------ 1. summary vs table
def _summary_claims(text: str) -> list[tuple[str, object, tuple[str, ...]]]:
    """(claim name, value from summary, catalog keys allowed to match)."""
    c: list[tuple[str, object, tuple[str, ...]]] = []
    for m in re.finditer(r"(\d[\d,]*)(?:\s+CUDA|-core\s+\w+\s+GPU)", text):
        c.append(("CUDA cores", _n(m.group(1)), ("cuda_cores",)))
    for m in re.finditer(r"(\d+)\s+Tensor", text):
        c.append(("Tensor cores", _n(m.group(1)), ("tensor_cores",)))
    cpu = sum(int(m.group(1)) for m in re.finditer(r"(\d+)-core\s+(?:Cortex|Neoverse|Carmel|Denver)", text))
    cpu += 2 * len(re.findall(r"\bdual-(?:Denver|Carmel|Cortex)", text))
    if cpu:
        c.append(("CPU cores", cpu, ("cpu_cores",)))
    for m in re.finditer(r"(\d+)\s?GB\s+(LPDDR\w+|memory)", text):
        c.append(("Memory size", _n(m.group(1)), ("memory_gb",)))
        if m.group(2).startswith("LPDDR"):
            c.append(("Memory type", m.group(2), ("memory_type",)))
    for m in re.finditer(r"\((\d+(?:\.\d+)?)\s?GB/s\)", text):
        c.append(("Memory bandwidth", _n(m.group(1)), ("mem_bw_gbps", "mem_bw_super_gbps")))
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)\s*W\b", text):
        c.append(("Power range", (_n(m.group(1)), _n(m.group(2))),
                  (("power_min_w", "power_max_w"), ("power_super_min_w", "power_super_max_w"))))
    for m in re.finditer(r"(\d[\d,]*)\s+(?:INT8\s+)?TOPS", text):
        c.append(("AI TOPS", _n(m.group(1)), ("ai_tops", "ai_tops_super")))
    for m in re.finditer(r"(\d[\d,]*)\s+FP4\s+TFLOPS", text):
        c.append(("FP4 TFLOPS", _n(m.group(1)), ("fp4_tflops",)))
    if m := re.search(r"(-?\d+)\s*(?:~|to)\s*\+?(\d+)\s*°?\s*C\b", text):
        c.append(("Operating temp range", (_n(m.group(1)), _n(m.group(2))), (("op_temp_min_c", "op_temp_max_c"),)))
    if m := re.search(r"\b(\d+)\s*-\s*(\d+)\s*V(?:DC)?\b", text):
        c.append(("Input voltage range", (_n(m.group(1)), _n(m.group(2))),
                  (("power_input_min_v", "power_input_max_v"),)))
    if m := re.search(r"\b(IP\d\d)\b", text):
        c.append(("IP rating", m.group(1), ("ip_rating",)))
    eth = [int(x) for x in re.findall(r"(\d+)x\s+(?:RJ45|GbE)\b", text)]
    eth += [int(x) for x in re.findall(r"(\d+)\s+GigE\s+LAN", text)]
    if eth:
        c.append(("Ethernet port count", sum(eth), ("ethernet_ports",)))
    if m := re.search(r"(\d+)x?\s+(?:GbE\s+)?PoE\+?\b(?!\s*opt)", text):
        c.append(("PoE port count", int(m.group(1)), ("poe_ports",)))
    if m := re.search(r"(\d+)\s?GB\s+NVMe", text):
        c.append(("Onboard storage", _n(m.group(1)), ("storage_gb",)))
    if m := re.search(r"(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)\s*mm", text):
        c.append(("Dimensions", tuple(_n(g) for g in m.groups()), (("length_mm", "width_mm", "height_mm"),)))
    if re.search(r"\bfanless\b", text, re.I):
        c.append(("Cooling", "Fanless", ("cooling",)))
    return c


def _summary_only(text: str) -> list[str]:
    notes = []
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s+(GFLOPS|TFLOPS)\s+FP16", text):
        notes.append(f"FP16 performance '{m.group(0)}' is only in the summary (no table row)")
    if m := re.search(r"up to\s+(\d+)\s*W\s+without dGPU", text):
        notes.append(f"Power '{m.group(0)}' is only in the summary (no Power Envelope row)")
    if m := re.search(r"\b(\d+(?:\.\d+)?GbE)\s+RJ45", text):
        notes.append(f"'{m.group(0)}' is only in the summary (table lists max Ethernet speed only)")
    if m := re.search(r"Wi-Fi\s*\w+", text):
        notes.append(f"'{m.group(0)}' is only in the summary")
    if m := re.search(r"[^;.]*pin[- ]compatible[^;.]*", text):
        notes.append(f"Compatibility note '{m.group(0).strip()}' is only in the summary")
    if m := re.search(r"no dGPU support[^;.]*", text):
        notes.append(f"'{m.group(0).strip()}' is only in the summary")
    return notes


def _summary_checks(p: Product) -> list[Check]:
    name, text = p.values.get("product_name", p.product_id), str(p.values.get("summary", ""))
    src = f"{p.file} p.1 (summary vs spec table)"
    out = []
    for claim, sval, keys in _summary_claims(text):
        candidates = []
        for k in keys:
            if isinstance(k, tuple):
                tv = tuple(p.values.get(x) for x in k)
                candidates.append(None if any(v is None for v in tv) else tv)
            else:
                candidates.append(p.values.get(k))
        present = [c for c in candidates if c is not None]
        if not present:
            out.append(Check(INFO, name, "summary-vs-table", claim,
                             f"summary says {sval}; no matching table value to compare", src))
            continue

        def same(a, b):
            if isinstance(a, tuple):
                return len(a) == len(b) and all(float(x) == float(y) for x, y in zip(a, b))
            if isinstance(a, str):
                return a.lower() == str(b).lower()
            return float(a) == float(b)

        if any(same(sval, c) for c in present):
            out.append(Check(OK, name, "summary-vs-table", claim, f"summary {sval} = table", src))
        else:
            shown = " / ".join(str(c) for c in present)
            out.append(Check(WARN, name, "summary-vs-table", claim,
                             f"summary says {sval} but table says {shown}", src))
    for note in _summary_only(text):
        out.append(Check(INFO, name, "summary-only fact", "fact not in spec table", note, src))
    return out


# ------------------------------------------------------------------ 2. cross-document
COMPARE_KEYS = ["memory_gb", "memory_type", "mem_bw_gbps", "cuda_cores", "tensor_cores", "cpu_cores",
                "gpu_architecture", "ai_tops", "ai_tops_super", "fp4_tflops", "fp32_tflops",
                "fp32_tflops_super", "power_min_w", "power_max_w"]


def _cross_checks(products: list[Product]) -> list[Check]:
    out = []
    by_name = {p.values.get("product_name"): p for p in products}
    for p in products:
        if p.values.get("product_category") == "Compute module":
            continue
        link = str(p.values.get("module_in_catalog", ""))
        mod = None
        if p.values.get("compute_module") in by_name:
            mod = by_name[p.values["compute_module"]]
        elif link and not link.startswith(("Not in", "Unclear")):
            mod = by_name.get(link.split(" (")[0])
        if mod is None:  # dev/board kits: unique module with same family + memory
            fam = [m for m in products if m.values.get("product_category") == "Compute module"
                   and m.values.get("module_family") == p.values.get("module_family")
                   and m.values.get("memory_gb") == p.values.get("memory_gb")]
            mod = fam[0] if len(fam) == 1 else None
        name = p.values.get("product_name")
        if mod is None:
            if p.values.get("product_category") == "Partner edge system":
                out.append(Check(INFO, name, "cross-document", "module datasheet",
                                 f"no module row to compare against: {link or 'module not stated'}", p.file))
            continue
        mname = mod.values["product_name"]
        for k in COMPARE_KEYS:
            a, b = p.values.get(k), mod.values.get(k)
            if a is None or b is None:
                continue
            src = f"{p.file} vs {mod.file}"
            if a == b:
                out.append(Check(OK, name, "cross-document", f"{k} vs {mname}", f"{_fmt(a)} = {_fmt(b)}", src))
            else:
                basis = p.values.get("ai_perf_basis") or "basis not stated"
                mbasis = mod.values.get("ai_perf_basis") or "basis not stated"
                extra = f" (system: {basis}; module: {mbasis})" if k.startswith("ai_tops") else ""
                out.append(Check(WARN, name, "cross-document", f"{k} vs {mname}",
                                 f"system says {_fmt(a)}, module datasheet says {_fmt(b)}{extra}", src))
    return out


# ------------------------------------------------------------------ 3. internal rules
def _rule_checks(p: Product) -> list[Check]:
    v, name, out = p.values, p.values.get("product_name"), []

    def rule(cond_ok: bool, check: str, detail: str, sev_fail: str = WARN):
        out.append(Check(OK if cond_ok else sev_fail, name, "internal rule", check, detail, p.file))

    if v.get("dio_total") is not None and v.get("di_channels") is not None and v.get("do_channels") is not None:
        rule(v["di_channels"] + v["do_channels"] == v["dio_total"], "DI + DO = total DIO",
             f"{v['di_channels']} + {v['do_channels']} vs {v['dio_total']}")
    if v.get("poe_ports") is not None and v.get("ethernet_ports") is not None:
        rule(v["poe_ports"] <= v["ethernet_ports"], "PoE ports <= Ethernet ports",
             f"{v['poe_ports']} PoE of {v['ethernet_ports']} Ethernet")
    for base, sup in [("ai_tops", "ai_tops_super"), ("power_max_w", "power_super_max_w"),
                      ("fp32_tflops", "fp32_tflops_super"), ("mem_bw_gbps", "mem_bw_super_gbps")]:
        if v.get(base) is not None and v.get(sup) is not None:
            rule(v[sup] >= v[base], f"Super mode >= base ({base})", f"{_fmt(v[sup])} vs {_fmt(v[base])}")
    for lo, hi in [("power_min_w", "power_max_w"), ("op_temp_min_c", "op_temp_max_c"),
                   ("power_input_min_v", "power_input_max_v")]:
        if v.get(lo) is not None and v.get(hi) is not None:
            rule(v[lo] < v[hi], f"{lo} < {hi}", f"{_fmt(v[lo])} vs {_fmt(v[hi])}", ERROR)
    if str(v.get("cooling", "")).lower() == "fanless" and "airflow" in str(v.get("op_temp_condition", "")).lower():
        rule(False, "Fanless vs airflow requirement",
             f"Cooling = Fanless but Operating Temp Condition = '{v['op_temp_condition']}' - confirm with vendor")
    if v.get("shock_rating") and v.get("shock_rating") == v.get("vibration_rating"):
        rule(False, "Shock and vibration ratings differ",
             f"both are '{v['shock_rating']}' (2-6 is the vibration test, 2-27 the shock test) - likely copy/paste in source")
    if (v.get("ai_tops") is not None or v.get("ai_tops_super") is not None) and not v.get("ai_perf_basis"):
        out.append(Check(INFO, name, "internal rule", "TOPS basis stated",
                         "TOPS given without precision/sparsity basis - compare across products with care", p.file))
    if str(v.get("lifecycle_status", "")).upper() == "EOL":
        out.append(Check(INFO, name, "internal rule", "lifecycle",
                         "End-of-life: the agent should say so before recommending it", p.file))
    return out


# ------------------------------------------------------------------ 4. completeness
EXPECTED = {
    "Compute module": [("memory_gb",), ("memory_type",), ("cuda_cores",), ("gpu_architecture",),
                       ("cpu_cores",), ("power_max_w",), ("form_factor",),
                       ("ai_tops", "ai_tops_super", "fp4_tflops"), ("module_max_ttp_c", "module_max_tj_c")],
    "Developer kit": [("memory_gb",), ("cuda_cores",), ("ai_tops", "ai_tops_super", "fp4_tflops"), ("power_max_w",)],
    "Board kit": [("memory_gb",), ("cuda_cores",), ("ai_tops", "fp4_tflops"), ("power_max_w",)],
    "Partner edge system": [("module_family",), ("memory_gb",), ("ai_tops", "ai_tops_super", "fp32_tflops"),
                            ("op_temp_min_c",), ("op_temp_max_c",), ("power_input_min_v",),
                            ("ethernet_ports",), ("lifecycle_status",)],
}


def _completeness(p: Product) -> list[Check]:
    out = []
    for keys in EXPECTED.get(str(p.values.get("product_category")), []):
        if not any(p.values.get(k) is not None for k in keys):
            out.append(Check(INFO, p.values.get("product_name"), "completeness", " or ".join(keys),
                             "not stated in this datasheet (left blank)", p.file))
    return out


def run_checks(products: list[Product]) -> list[Check]:
    checks: list[Check] = []
    for p in products:
        for sev, check, msg in p.issues:
            checks.append(Check(sev, p.values.get("product_name", p.product_id), "pipeline", check, msg, p.file))
        checks += _summary_checks(p)
        checks += _rule_checks(p)
        checks += _completeness(p)
    checks += _cross_checks(products)
    order = {ERROR: 0, WARN: 1, INFO: 2, OK: 3}
    checks.sort(key=lambda c: (order[c.severity], str(c.product), c.family))
    return checks
