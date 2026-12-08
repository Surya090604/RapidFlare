# Demo queries and recorded answers

These are five queries, each a different type, answered by the agent (Claude + `system_prompt.md` + `output/catalog.json`). Every number below was checked against the catalog and the source PDF page.

| # | Type | Who asks it | Problem it solves |
|---|------|-------------|-------------------|
| 1 | Spec lookup + "where is it in the datasheet" | Customer's hardware engineer | Answers the questions AEs repeat all day |
| 2 | Compare two products | Distributor | "How do these two differ?" |
| 3 | Filter by hard requirements | Website visitor | Self-serve product selection |
| 4 | Recommend for a use case | Customer, or internal Sales | Matching a product to an industry |
| 5 | The catalog can't answer it | Website visitor | Honest limits and a handoff to Sales |

---

## 1. Spec lookup: "Will it fit my power budget, and where is that in the datasheet?"

**Query:** *Our enclosure can dissipate 40 W. What's the power envelope of the Jetson AGX Orin 32GB, how much AI performance do we get inside 40 W, and where is that in the datasheet?*

**Answer:**
Yes, it fits if you run it in base mode. The Jetson AGX Orin 32GB has a **15–40 W** power envelope, and at that level the datasheet rates it at **200 TOPS (INT8, sparse, base mode)**. The higher **241 TOPS Super mode** figure comes with a **15–60 W** envelope, so it would exceed your 40 W budget.

| Spec | Value | Datasheet location |
|---|---|---|
| Power Envelope | 15–40 W | p.1, Power |
| Power Envelope, Super mode | 15–60 W | p.1, Power |
| Max AI Performance | 200 TOPS | p.1, Performance |
| AI Performance Basis | INT8 TOPS (sparse, Base) | p.1, Performance |
| Max AI Performance, Super mode | 241 TOPS | p.1, Performance |
| Max FP32 | 3.8 TFLOPS | p.1, Performance |
| Module Max TTP Temperature | 80 °C | p.1, Thermal |

*Caveat:* 80 °C is the module's thermal-transfer-plate limit, not an ambient rating. Size your heatsink so the plate stays at or below 80 °C at 40 W.

**Sources:** NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf, p.1

---

## 2. Compare: "AGX Orin 64GB vs AGX Orin Industrial"

**Query:** *A customer is choosing between Jetson AGX Orin 64GB and Jetson AGX Orin Industrial. What do they gain and lose with the Industrial version?*

**Answer:**
Both have the same silicon configuration and the same connector. The Industrial version gives up some peak performance in exchange for a **higher thermal limit (85 °C vs 80 °C TTP)** and a **wider power envelope (up to 75 W vs 60 W)**. Its datasheet also says it is **pin-compatible with AGX Orin**, so it can drop into the same carrier design.

| | AGX Orin 64GB | AGX Orin Industrial |
|---|---|---|
| GPU | Ampere, 2,048 CUDA, 64 Tensor | Ampere, 2,048 CUDA, 64 Tensor |
| CPU cores | 12 | 12 |
| NVDLA engines | 2 | 2 |
| Memory | 64 GB LPDDR5, 204.8 GB/s | 64 GB LPDDR5, 204.8 GB/s |
| Max AI performance | **275 TOPS** (INT8, sparse) | **248 TOPS** (INT8, sparsity not stated) |
| Max FP32 | 5.3 TFLOPS | 4.8 TFLOPS |
| Power envelope | 15–60 W | **15–75 W** |
| Module max TTP | 80 °C | **85 °C** |
| Form factor | 699-pin B2B (100x87mm) | 699-pin B2B (100x87mm) |

*Caveat:* the 64GB datasheet says its 275 TOPS figure is sparse, while the Industrial datasheet only says "INT8". Treat the ~10% gap as indicative until the basis is confirmed. The Industrial summary also mentions "extended temp", but the datasheet gives no ambient range beyond the 85 °C TTP figure.

**Sources:** NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf, p.1 · NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf, p.1 (spec table and summary)

---

## 3. Filter by requirements

**Query:** *I need a fanless edge box that keeps running at −20 °C, has at least 2 PoE ports for IP cameras, and has 5G. What do you have?*

**Answer:**
One system meets all four requirements: the **Vecow EAC-2100**. The Aetina AIB-MN33-S1 is a close second, but its datasheet doesn't state the cooling type.

| | Fanless | Min op. temp | PoE ports | Cellular | Lifecycle |
|---|---|---|---|---|---|
| **Vecow EAC-2100** ✅ | Yes | −20 °C (max 65 °C) | 2 (802.3at) | 5G | Active |
| Aetina AIB-MN33-S1 ⚠️ | not stated | −25 °C (max 80 °C) | 2 (802.3af, 30 W total) | 5G | Active |
| Seeed reComputer Industrial J2012 ❌ | Yes | −20 °C | **1** | 5G | **EOL** |
| Neousys NRU-120S ❌ | Fan/Fanless | −25 °C | 4 (802.3at) | **4G/LTE** | **EOL** |
| AI Blox MX1010-1 ❌ | Yes | −25 °C | PoE yes, count not stated | **4G/LTE** | not stated |

Notes:
- EAC-2100: Jetson Xavier NX based, 21 TOPS, 4× GbE, 4 GMSL camera inputs, 9–50 V input. The temperature range "depends on power mode".
- AIB-MN33-S1: Jetson Orin NX 8GB, 117 TOPS in Super mode. Its temperature range also "depends on power mode". Its PoE is 802.3af with a 30 W total budget, enough for two typical IP cameras; check your cameras' draw.
- *General context:* 802.3at (PoE+) delivers up to 30 W per port, and 802.3af up to 15.4 W.

**Sources:** Vecow_EAC_2100_datasheet.pdf, p.1–2 · Aetina_AIB_MN33_S1_datasheet.pdf, p.1–2 · Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf, p.1–2 · Neousys_NRU_120S_datasheet.pdf, p.1–2 · AI_Blox_Blox_MX1010_1_datasheet.pdf, p.1

---

## 4. Recommend for a use case

**Query:** *We're adding AI video analytics to train carriages. Which product would you recommend, and why?*

**Answer:**
I'd recommend the **Vecow EAC-2100**. It's the only product in the catalog whose datasheet lists **railway** as an application domain, and its certifications include the rail standards **EN 50155** and **EN 50121-3-2**.

Why it fits on a train:
- **Power:** 9–50 V DC input range.
- **Ruggedness:** fanless; shock rating MIL-STD-810G Method 516.7; vibration rating MIL-STD-810G Method 514.7, Category 4.
- **Environment:** −20 to 65 °C operation (depends on power mode); 5–95% humidity, non-condensing.
- **Cameras:** 4 GMSL camera inputs, plus 4 GbE ports with 2 PoE (802.3at) for IP cameras.
- **Connectivity and install:** 5G; wall or DIN-rail mounting.
- **Compute:** Jetson Xavier NX, 21 TOPS, 8 GB memory.
- **Lifecycle:** Active.

*Caveat:* 21 TOPS on a Volta-generation module suits a few camera streams with mainstream detection models. If they need much more compute (for example many streams or larger models), no Orin- or Thor-based system in this catalog lists rail certifications, so we'd confirm options with NVIDIA Marketplace. The Neousys NRU-120S has the same MIL-STD-810G shock and vibration ratings, but it is **EOL** and lists no EN 50155.
*General context:* EN 50155 is the standard for electronic equipment on rolling stock, and EN 50121-3-2 covers EMC for rolling-stock apparatus.

**Sources:** Vecow_EAC_2100_datasheet.pdf, p.1 (power input, certifications, cooling, temperature, I/O, PoE, memory, lifecycle) and p.2 (application domains, shock, vibration, mounting, humidity, AI performance, cellular, module family) · Neousys_NRU_120S_datasheet.pdf, p.1–2

---

## 5. A question the catalog can't answer

**Query:** *What's the price and lead time for 500 units of the Jetson AGX Orin 64GB?*

**Answer:**
I can't quote price or lead time. Neither is in the product datasheets, and volume pricing depends on your account and region. I can pass this to the NVIDIA Marketplace sales team with your quantity so they come back with a quote.

What I can confirm from the datasheet: Jetson AGX Orin 64GB, 275 TOPS (INT8, sparse), 64 GB LPDDR5, 15–60 W, 699-pin B2B module. If you also want to compare it with the Jetson AGX Orin Industrial (pin-compatible) or the 32GB version for cost reasons, I can do that.

*Note:* the only price anywhere in the catalog is the **$249** list price of the Jetson Orin Nano Super Developer Kit, from its datasheet summary.

**Sources:** NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf, p.1 · NVIDIA_Jetson_Orin_Nano_Super_Developer_Kit_datasheet.pdf, p.1 (summary)

---

## Backup queries for the live call

- **"Does the EAC-2100 have Wi-Fi?"** The datasheet doesn't state it. It lists 5G cellular and no Wi-Fi row. The agent says "not stated" and does not say "no", which shows that blank is different from No. (Vecow p.1–2)
- **"Which modules share the AGX Orin carrier connector?"** Five modules list a 699-pin B2B (100x87mm) form factor: AGX Orin 32GB, AGX Orin 64GB, AGX Orin Industrial, AGX Xavier 32GB and IGX T5000. Pin compatibility is stated explicitly only for AGX Orin Industrial with AGX Orin, and for IGX T5000 with Jetson T5000. The rest need confirming against the carrier. (module datasheets, p.1)
- **"Thor T5000 or T4000 for a humanoid robot?"** T5000: 2,070 FP4 TFLOPS / 1,035 TOPS, 128 GB, 2,560 CUDA, 14 CPU cores, 40–130 W. T4000: 1,200 FP4 TFLOPS / 600 TOPS, 64 GB, 1,536 CUDA, 12 CPU cores, 40–70 W. Both have 273 GB/s memory bandwidth. Pick T4000 when the power budget is under 70 W. (Thor datasheets, p.1)
- **"Is the Neousys NRU-120S's 22 TOPS the same as its AGX Xavier module?"** No. The module datasheet says 32 INT8 TOPS, and Neousys states 22 TOPS on an "INT8 dense" basis. The agent flags the different basis instead of picking one figure. (Neousys p.2, AGX Xavier p.1)
