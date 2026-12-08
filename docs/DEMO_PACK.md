# Demo Pack: NVIDIA Marketplace

**For:** Sales rep (read before Tuesday's dry run)
**Call:** next Thursday, 30 min. Attendees: Director of Applications Engineering + 2 people from their Sales team
**Built on:** their 20 datasheets: 12 Jetson / IGX modules, 2 developer kits, 1 IGX board kit, 5 partner systems (Aetina, AI Blox, Neousys, Seeed, Vecow)

---

## The one-line story

Their applications engineers lose their day answering *"which part fits, how do these compare, where is that value?"*. We turned their own 20 datasheets into a **cited, checked product catalog** and an agent that answers those questions in seconds. Every number links back to the file and page it came from. When the agent doesn't know something, it says so and hands the question to their Sales team.

## 1. The catalog

- **Link:** [`output/nvidia_marketplace_catalog.xlsx`](https://github.com/Surya090604/RapidFlare/blob/main/output/nvidia_marketplace_catalog.xlsx) in [github.com/Surya090604/RapidFlare](https://github.com/Surya090604/RapidFlare)
- **Contents:** 20 products × 95 typed columns (units in the headers), built by our ingestion pipeline with no manual typing. **Hover any cell** to see the datasheet file and page it came from.
- **Sheets:** Catalog · Sources (per-cell provenance) · Specs_Long (526 facts, raw text next to the parsed value) · QA_Checks (204 automatic checks) · Data_Dictionary · About
- **Worth showing the Director:** the QA sheet. It found **real inconsistencies in their own datasheets**:
  - Neousys NRU-120S claims 22 TOPS for an AGX Xavier module that NVIDIA's datasheet rates at 32 TOPS (different INT8 basis).
  - The AI Blox shock and vibration ratings are copy-pasted from each other.
  - The Seeed J2012 is "Fanless" but "Requires airflow".

  A generic chatbot would repeat these errors confidently. Ours flags them.

## 2. Use cases we identified

| Their problem (from the Slack brief) | Use case | Who uses it |
|---|---|---|
| AEs answer the same spec questions all day | **Spec lookup with page citation** ("what's the TTP limit of…, and where is it?") | Customers, distributors, AEs |
| "How do two products compare?" | **Side-by-side comparison** that respects base vs Super mode and the TOPS basis | Distributors, Sales |
| Customers can't pick the right product on the website, so they email | **Requirement filter → shortlist** (temperature, PoE, 5G, fanless, power budget) | Website visitors |
| Customers think in applications, not part numbers | **Use-case recommendation** (railway, robotics, smart camera, industrial) | Website, Sales |
| Old parts are still asked about | **Lifecycle awareness**: flags EOL (TX2, NRU-120S, J2012) and offers an active alternative | Everyone |
| Pricing and lead-time questions | **Honest limits + handoff to Sales** (lead capture) | Website → their Sales team |
| Internal: prepping for customer calls | **Sales prep**: "why X over Y", known datasheet caveats | Their Sales team |

## 3. Five demo queries (answers recorded live from the agent)

Recorded live on 8 Dec 2026 in a Claude Project running our system prompt over the generated catalog. Each query ran in a fresh chat, and every number was checked against the PDFs. Below is a summary; the agent's full answers are in [agent/demo_queries.md](../agent/demo_queries.md).

**1. Spec lookup.** *"Our enclosure can dissipate 40 W. What's the power envelope of the Jetson AGX Orin 32GB, how much AI performance do we get inside 40 W, and where is that in the datasheet?"*
→ It fits in base mode: **15–40 W, 200 TOPS** (INT8, sparse). The **241 TOPS Super mode figure** comes with a **15–60 W** envelope, so it would break the budget. The module TTP limit is 80 °C. *Source: AGX Orin 32GB datasheet, p.1 (Power and Performance sections).*

**2. Compare.** *"AGX Orin 64GB vs AGX Orin Industrial: what do I gain and lose?"*
→ Both have the same silicon (2,048 CUDA, 64 Tensor, 12 CPU cores, 64 GB LPDDR5 at 204.8 GB/s, 2 DLA) and the same 699-pin connector; the Industrial datasheet says it is pin-compatible. The Industrial version trades **275 → 248 TOPS** and **5.3 → 4.8 TFLOPS FP32** for an **85 °C TTP** (vs 80 °C) and a **15–75 W** envelope (vs 15–60 W). Caveat: the 64GB's TOPS figure is stated as sparse, while the Industrial's basis isn't stated. *Sources: both datasheets, p.1.*

**3. Filter.** *"Fanless box, runs at −20 °C, at least 2 PoE ports, 5G?"*
→ **Vecow EAC-2100** meets all four (fanless, −20 to 65 °C, 2× 802.3at PoE, 5G, Active). Near-miss: **Aetina AIB-MN33-S1** (2 PoE, 5G, −25 to 80 °C, but cooling not stated). It also explains why the Seeed J2012 (1 PoE port, EOL), Neousys NRU-120S (4G/LTE, EOL) and AI Blox MX1010-1 (4G/LTE, PoE count not stated) drop out. *Sources: each system's datasheet, p.1–2.*

**4. Recommend.** *"We're adding AI video analytics to train carriages. What do you recommend?"*
→ **Vecow EAC-2100**: the only product whose datasheet lists the *railway* domain and the **EN 50155 / EN 50121-3-2** rail certifications. It also has a 9–50 V input, is fanless, carries MIL-STD-810G shock and vibration ratings, has 4 GMSL camera inputs, 5G, and DIN-rail mounting. Caveat: its 21 TOPS (Xavier NX) suits a few streams; for more compute, no rail-certified Orin/Thor system is in the catalog, so we'd escalate. *Source: Vecow datasheet, p.1–2.*

**5. Can't answer.** *"Price and lead time for 500 AGX Orin 64GB?"*
→ "That isn't in the datasheets, so I won't guess. I'll pass it to the NVIDIA Marketplace sales team with your quantity." It still gives the key specs, reminds the customer that a module needs a carrier board, points to the pin-compatible AGX Orin Industrial, and asks for delivery schedule and region so Sales can quote. *(The only price in the catalog is the $249 Orin Nano Super Developer Kit.)*

**Backup questions if the Director asks something live:** *"Does the EAC-2100 have Wi-Fi?"* (answer: not stated, which is different from "no") · *"Which modules share the AGX Orin connector?"* · *"Thor T5000 or T4000 for a humanoid?"* · *"Why does the Neousys say 22 TOPS?"*

## 4. Suggested run of show (30 min)

| Time | What | Who |
|---|---|---|
| 0–3 | Their problem in their words (AE time, website → email) | Sales |
| 3–6 | Show the catalog: their products, hover a cell to show the page source, the QA sheet | FDE |
| 6–18 | Live queries 1 → 5, customer-style first and then Sales-style | FDE |
| 18–22 | "Ask it anything": the Director picks a product and a question | FDE |
| 22–27 | Why us vs a generic chatbot (below) | Sales |
| 27–30 | Next steps: full catalog ingest, website pilot, success metric | Sales |

## 5. Why us vs the generic chatbot vendor

- **We structure their data before the agent answers.** Their specs live in a typed catalog, so "≥ 2 PoE and −20 °C" is an exact filter, not a guess from text chunks.
- **Every answer is cited to a page.** That matters for engineers who must defend a part choice.
- **We know the domain traps.** We handle base vs Super mode, INT8 sparse vs dense vs FP4, module TTP vs ambient temperature, and blank vs "No". Generic bots get these wrong.
- **We catch their own data errors** before customers do (the QA sheet).
- **It knows its limits.** It hands pricing and lead-time questions to Sales instead of making something up, so their team gets leads instead of wrong answers.

## 6. Questions for you (Sales rep)

1. **Website vs internal:** which comes first? It changes the tone and whether data caveats are shown.
2. **Scale:** how many products and datasheets in total (20 here)? Do they have a structured PIM or product feed we should use instead of, or alongside, the PDFs?
3. **Other documents:** are there documents beyond datasheets (design guides, carrier compatibility matrices, errata, JetPack release notes, FAQ/ticket history)? Many "where is the value" questions live there.
4. **Pricing and stock:** should the agent ever show price, stock or lead time, or always hand off? Which handoff do they want (email, CRM form, live chat)?
5. **Successors:** do they have an official EOL → successor mapping (TX2, NRU-120S, J2012)?
6. **The Director's metric:** what does success look like for him (AE hours saved, website-to-email drop, quote conversion)?
7. **The competing vendor:** which one, and what did they demo? Then we can show the difference on the same questions.
8. **Data ownership:** who confirms the conflicts we found (e.g. Neousys 22 vs 32 TOPS), them or the partner vendor?
9. **Languages and regions:** are any customers non-English, or in regions with different SKUs?

## 7. Assumptions I made

- The 20 datasheets are representative of their catalog, and the spec table is the source of truth if it ever conflicts with the summary text (no conflicts were found).
- NVIDIA Marketplace resells NVIDIA modules and partner systems, so the agent recommends across vendors neutrally and never favours one partner.
- Website customers are engineers, so concise answers with tables and citations beat marketing prose.
- Pricing, stock and lead times come from Sales, not the agent (the one list price in the data is shown only when asked).
- Blank fields mean "not stated" and are never shown as "No".
- We don't normalise TOPS across bases. Where the basis differs, we show the figures as stated, with the basis.
- For the demo the agent runs on Claude, with the catalog as knowledge and our system prompt (`agent/system_prompt.md`). In production it would query the catalog through a filter/compare tool.
