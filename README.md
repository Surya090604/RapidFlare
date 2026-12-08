# NVIDIA Marketplace: datasheet → catalog ingestion pipeline

This pipeline turns 20 NVIDIA Jetson / IGX and partner-system datasheet PDFs into **one Excel product catalog** that a Rapidflare agent can filter, compare and cite. It is plain Python with **no LLM between PDF in and Excel out**, and it records the source (file, page and printed attribute) of every value.

| | |
|---|---|
| Output | [`output/nvidia_marketplace_catalog.xlsx`](output/nvidia_marketplace_catalog.xlsx), plus `catalog_agent.md` / `catalog.json` / `catalog.csv` for the agent |
| Coverage | 20 products, 95 typed columns, 526 extracted facts, 0 unmapped attributes, 0 parse errors |
| Verification | 56 tests: every spec-table fact is re-found on its page by a second PDF reader, 45 golden values were checked by hand, and the agent's demo answers are graded against an eval suite |
| QA in the workbook | 204 automatic checks: 172 OK, 3 WARN (real datasheet inconsistencies), 29 INFO |

---

## How to run

```bash
python -m venv .venv && source .venv/bin/activate      # Python 3.10+
pip install -r requirements.txt
# put the 20 PDFs from fde-datasheets.zip in data/datasheets/
python -m datasheet_ingest --pdf-dir data/datasheets --out output
python -m pytest -q        # optional: accuracy + agent-eval tests (needs poppler's `pdftotext` for 2 of them)
python -m agent.grade agent/demo_queries.md   # grade the agent's recorded answers against agent/evals.yaml
```

The command prints one line per PDF and a QA summary. It exits non-zero if any extraction ERROR occurs, so it can gate a CI job.

## End-to-end workflow

```mermaid
flowchart LR
    A[20 datasheet PDFs] --> B["1 · Extract<br/>pdfplumber<br/>title · summary · spec rows + page"]
    B -- "no ruled table?" --> B2["fallback: word x-positions<br/>under 'Spec type / Attribute / Value'"]
    B --> C["2 · Normalise<br/>ATTRIBUTE_MAP → 95 typed columns<br/>units parsed (15–40 W → 15, 40)<br/>regex facts from summary"]
    B2 --> C
    C --> D["3 · Link<br/>system → module row<br/>(exact name, else family + memory)"]
    D --> E["4 · QA rules<br/>summary vs table · system vs module<br/>internal rules · completeness"]
    E --> F["5 · Write<br/>Excel (6 sheets) + JSON + CSV"]
    F --> G[Agent: Claude + system prompt + catalog.json]
    G --> H[Demo on prospect's products]
    T["tests: pdftotext re-read<br/>+ golden values"] -. verifies .-> F
```

| Module | What it does |
|---|---|
| `datasheet_ingest/extract.py` | PDF → `RawDoc` (title, summary, and spec rows tagged with their page). Uses a primary ruled-table reader and a word-coordinate fallback; the tests show both give identical output on all 20 PDFs. |
| `datasheet_ingest/schema.py` | The catalog design: every column with its group, type, unit and description, plus the attribute → column map. |
| `datasheet_ingest/normalize.py` | Parses units and ranges, extracts facts that exist only in the summary (price, P/N, CPU core type, ECC, lifecycle year, TOPS basis), derives category, links systems to modules, and attaches a `Source` to every value. |
| `datasheet_ingest/qa.py` | Rule-based consistency checks. Every check that runs is written out, so passes show as well as failures. |
| `datasheet_ingest/write.py` | Excel workbook with cell comments, JSON/CSV for the agent. |
| `tests/test_catalog.py` | Accuracy tests (see *Verification*). |
| `agent/evals.yaml`, `agent/grade.py` | Regression evals for the agent: facts each demo answer must contain and wrong facts it must not (e.g. an invented price, the 241 TOPS Super-mode figure presented as fitting 40 W). Deterministic grader, no LLM. |
| `agent/` | System prompt, setup steps, and the five demo queries with live answers. |

## Which information I kept, and why

The users are customers choosing a part, distributors comparing parts, and the prospect's own applications engineers answering both. Their questions fall into four kinds, and the columns follow them:

1. **"Will it do the job?"** AI performance (TOPS, Super-mode TOPS, the **basis** of the figure, FP4/FP32), GPU architecture and CUDA/Tensor/DLA cores, CPU, memory size, type and bandwidth.
2. **"Will it fit my design?"** Power envelope (base vs Super mode), input voltage, form factor and connector, dimensions, weight, module thermal limits (TTP and junction) kept separate from ambient operating temperature, cooling, IP, shock, vibration and humidity.
3. **"Can I connect my stuff?"** Ethernet count and speed, PoE count, standard and budget, camera inputs (MIPI vs GMSL), CAN, serial, DIO, M.2 keys, PCIe generation, USB, display, Wi-Fi, cellular.
4. **"Can I buy, certify and support it?"** Lifecycle (Active/EOL, lifecycle year), certifications, application domain, JetPack version, partner program, and which module is inside a partner system.

I left nothing in the PDFs out. All 77 distinct table attributes are mapped. The summary paragraph is kept verbatim because it holds facts the table doesn't (5GbE RJ45, Wi-Fi 6E, pin compatibility, "no dGPU support"). The fields most likely to be filtered on are also parsed out of it as typed columns.

## Catalog format, and why

The workbook has six sheets:

| Sheet | Shape | Why |
|---|---|---|
| **Catalog** | 1 row per product × 95 typed columns. Units are in the header (`Power Envelope Max (W)`), header colours group the columns, and **hovering any cell shows its source**. | Exact filtering and comparison ("≥ 2 PoE ports and min temp ≤ −20 °C") needs one number per cell, not "15–40 W" strings. Wide format is also what Sales opens and what an agent reasons over most reliably. |
| **Sources** | Same grid as Catalog. Each cell holds `file p.N [section: attribute]`. | Meets *"record the source of every value"* at cell level, machine-readable. |
| **Specs_Long** | 1 row per extracted fact: raw attribute, raw value, normalised value, column, file, page, method, status. | The audit trail. It is also the right shape for a database or vector index, and it absorbs new attributes without a schema change. |
| **QA_Checks** | 204 checks with severity (ERROR / WARN / INFO / OK). | Makes accuracy reviewable and surfaces datasheet conflicts before a customer sees them. |
| **Data_Dictionary** | Column → key, type, unit, fill rate, the datasheet attribute that feeds it, meaning. | The catalog's contract: an agent prompt and a new engineer both read it. |
| **About** | How to read the workbook. | Sales opens the file cold. |

Design decisions worth calling out:

- **Blank means "not stated". It is never "No" and never "0".** The Vecow EAC-2100 has no Wi-Fi row, so its Wi-Fi cell is blank, not "No". The Jetson Nano *states* 0 Tensor cores, so its cell holds 0. The agent prompt relies on this distinction.
- **Ranges become two numeric columns** (min and max), and **base and Super mode stay separate columns**, so "fits in 40 W" is a filter and not a judgement call.
- **TOPS gets a basis column.** The datasheets mix INT8 sparse, INT8 dense, unstated bases and FP4 TFLOPS. Putting them in one "performance" column would invite wrong rankings.
- **Modules and systems share one table**, with a `Product Category` column and a derived `Module Row In Catalog` link. A customer comparing an EAC-2100 with an Orin NX module gets one consistent schema.
- **Summary-derived values are marked.** Their columns have gold headers and their source says `summary`, so table facts and prose facts are never confused.

## Verification (how I know the catalog is accurate)

- **Second-reader test.** All 507 facts taken from the spec tables (2,226 words and numbers) are checked against poppler's `pdftotext` output for the page they claim to come from. That is a different PDF engine from the one that extracted them. The other 19 of the 526 facts come from summary sentences; they are covered by the golden values and the summary-vs-table QA checks.
- **Row-count test.** The number of spec rows per PDF matches between the two readers for all 20 files.
- **Fallback test.** The word-coordinate extractor reproduces the ruled-table extractor exactly on all 25 pages.
- **45 golden values**, hand-checked against the PDFs. They include multi-line cells, ranges, values on page 2, and summary-only facts.
- **Provenance test.** Every value has a source with a page, or an explicit `file name` / `derived` origin.
- **Agent evals.** `agent/evals.yaml` lists 43 checks across the 5 demo queries and 1 backup (must-include facts and must-not-include errors). The live answers pass all 6 cases, and tests confirm the grader fails an answer with an invented price, the Super-mode trap, or a blank read as "No". Today it grades saved answers; the next step is running it against the live agent whenever the catalog or prompt changes.
- **Summary-vs-table cross-check.** 100 facts in the summary paragraphs (CUDA cores, memory, TOPS, power ranges, port counts, temperatures, voltages, dimensions) are compared with the table automatically. All agree.

## What I noticed reviewing my own catalog

- **The datasheets disagree with each other in one place.** The **Neousys NRU-120S** claims 22 TOPS ("INT8 dense") for its Jetson AGX Xavier 32GB, while NVIDIA's AGX Xavier datasheet says 32 INT8 TOPS. The pipeline flags this instead of picking one figure.
- **Two partner datasheets contain probable copy-paste errors.** The AI Blox MX1010-1 lists the same text for both shock and vibration ("EN 60068-2-6/EN 60068-2-27"; -2-6 is the vibration test and -2-27 the shock test). The Seeed J2012 says *Fanless* but its temperature condition says *Requires airflow*.
- **Two partner systems use module variants that have no datasheet in the set:** the Aetina uses a Jetson Orin NX **8GB**, and the Vecow lists 8 GB on a Xavier NX family whose only catalog module is 16GB. The link column says so explicitly instead of linking to the wrong module.
- **Performance is hard to compare across generations.** Of the 15 products with a TOPS figure, only 2 state the basis in the table; I recovered 6 more from the summaries, and 7 remain unstated. Thor and IGX Thor give FP4 TFLOPS, and Nano and TX2 give no TOPS at all, only an FP16 figure in the summary.
- **Gaps that matter for selection:** AI Blox has no memory or lifecycle row, IGX Orin 700 has no power-envelope row (only "up to 125 W without dGPU" in prose), and Jetson T5000 and T4000 have no form-factor row although IGX T5000 says it is pin-compatible with Jetson T5000.
- **What I would change in the structure:**
  1. Split into `products` + `module_specs` + `system_specs` tables joined on module. That removes the mostly-empty columns: the 12 modules use 35 of the 95 columns and the 5 partner systems use 72.
  2. Add a normalised `ai_tops_int8_sparse_equiv` column only once NVIDIA confirms the conversion rules. I deliberately did not invent one.
  3. Turn `Certifications`, `Mounting` and `M.2 Keys` into lists or boolean flags (`cert_EN50155`, `m2_m_key`) so they can be filtered directly.
  4. Add `successor_product` for EOL parts (TX2, NRU-120S, J2012). That is business data the datasheets don't contain.

## Where extraction falls short, and what breaks with a different layout

| Assumption today | What breaks if the layout changes | Mitigation already in place / next step |
|---|---|---|
| Specs sit in a three-column *Spec type / Attribute / Value* table | Two-column key/value tables, specs spread over several tables (Electrical, Mechanical…), or **multi-product tables** with one column per SKU would yield wrong or no rows | Word-coordinate fallback, and an ERROR if a page shows a spec header but yields no rows. Next step: a layout detector with per-vendor table profiles, and SKU-column unpivoting |
| Attribute names match `ATTRIBUTE_MAP` exactly | Vendor synonyms ("Operating Temperature", "Temp. range", "Input Voltage") become `x_…` text columns | Unknown attributes are kept and flagged, never dropped. Next step: a synonym table that grows from the QA sheet |
| One value per cell with simple units | "−20 °C to +60 °C (with airflow)", footnote markers (¹), mixed units (°F), "Up to" or "Typ./Max" columns | Parser raises a parse-error flag and the raw text is preserved. Next step: a unit library (`pint`) and footnote stripping |
| Born-digital PDFs | **Scanned PDFs** have no text layer, so nothing is extracted | Detect "no text layer" and route to OCR (Tesseract / docTR) |
| Title is the largest text on page 1 | Logos, cover pages, or a marketing banner larger than the product name | Fall back to the file name or PDF metadata `Title` |
| Summary facts by regex | Different phrasing is silently missed (e.g. "Price: USD 249") | These are a handful of extras; the summary is also kept verbatim for the agent |
| Wrapped rows are separate table cells | In borderless tables, a wrapped line that starts in the spec-type column would be mistaken for a new row | Continuation-line heuristic in the fallback; tested against the ruled-table output |

## Where an LLM would have helped (outside this pipeline)

The pipeline stays deterministic for repeatability and auditability. An LLM would help **around** it:

- **Schema mapping at onboarding:** propose `ATTRIBUTE_MAP` entries for a new vendor's attribute names (with synonyms and units) for a human to approve, then commit them as code.
- **Messy prose and footnotes:** extract the "with airflow" conditions, the "SKU A only" footnotes and the summary-only facts (5GbE, Wi-Fi 6E, pin compatibility) as structured fields, each with a quoted span for verification.
- **Layout-agnostic fallback** for PDFs where the table parse fails (multi-SKU tables, scans after OCR), with every extracted value checked against the page text before it is accepted.
- **Reviewing QA flags:** explaining *why* Neousys says 22 TOPS (dense vs sparse) and drafting the question for the vendor.

## Automating this for many companies

| Step today (this demo) | Automated version |
|---|---|
| Hand-written `ATTRIBUTE_MAP` | A shared **attribute ontology per industry** (embedded compute, power supplies, connectors, sensors…). An LLM proposes the mapping for each new vendor and a human approves it in a review UI. Approved mappings are reused forever |
| One table layout | **Layout profiles** auto-detected per vendor template (ruled tables, key-value lists, multi-SKU matrices, scans). A new template is a config change, not new code |
| I read the QA sheet | QA flags become a **review queue**. Only WARN/ERROR rows need a human, and the golden-value tests are generated from reviewer approvals |
| Run on a folder | **Incremental ingestion**: watch the customer's datasheet repo or website, hash each PDF, re-extract only changed files, and diff the catalog (e.g. "TOPS changed from 248 to 275 on page 1") |
| Excel + JSON | Load the long table into a database, serve the agent a **query tool** (filter/compare over typed columns) plus a **document index** for prose, with citations back to file and page |
| Hand-written demo queries | Generate candidate demo questions from the catalog (filters that return 1–3 products, close comparisons, known data gaps), and replay them as **regression evals** whenever the catalog changes |

---

### Repository layout

```
datasheet_ingest/     pipeline package (extract → normalize → qa → write)
tests/                accuracy tests + agent-eval tests
output/               nvidia_marketplace_catalog.xlsx, catalog_agent.md, catalog.json, catalog.csv
agent/                system_prompt.md, demo_queries.md (live answers), README.md (setup)
docs/DEMO_PACK.md     demo pack for the Sales rep
data/datasheets/      put the PDFs here (not committed)
```
