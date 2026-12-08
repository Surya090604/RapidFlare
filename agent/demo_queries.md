# Demo queries: live answers from the agent

These answers come from a live run on 8 Dec 2026 in a Claude Project (Opus 5.5) set up as described in `agent/README.md`: instructions = `system_prompt.md`, knowledge = `output/catalog_agent.md`. Each query ran in a fresh chat. The text is the agent's own wording. I checked every number against the catalog and the source PDF page, and all 5 answers plus the backup passed.

| # | Type | Who asks it | Problem it solves |
|---|---|---|---|
| 1 | Spec lookup + "where is it in the datasheet" | Customer's hardware engineer | Answers the questions AEs repeat all day |
| 2 | Compare two products | Distributor | "How do these two differ?" |
| 3 | Filter by hard requirements | Website visitor | Self-serve product selection |
| 4 | Recommend for a use case | Customer, or internal Sales | Matching a product to an industry |
| 5 | The catalog can't answer it | Website visitor | Honest limits and a handoff to Sales |

---

## 1. Spec lookup + "where is it in the datasheet"

**Query:** *Our enclosure can dissipate 40 W. What's the power envelope of the Jetson AGX Orin 32GB, how much AI performance do we get inside 40 W, and where is that in the datasheet?*

**Agent's answer (live):**

The Jetson AGX Orin 32GB has a 15–40 W power envelope in Base mode, so it fits a 40 W budget. Inside that envelope the datasheet rates it at up to 200 INT8 TOPS (sparse, Base mode). The 241 TOPS headline figure is for Super mode, which runs at up to 60 W and doesn't fit your budget.

| | Base mode | Super mode |
|---|---|---|
| Power envelope | 15–40 W | 15–60 W |
| Max AI perf | 200 INT8 TOPS (sparse) | 241 TOPS |
| Fits 40 W? | Yes, at the top of the range | No, it can draw up to 60 W |

Caveats:
- The 40 W is the module's power, not the whole system's. This is a System-on-Module, so it needs a carrier board. The carrier, storage, NICs and cameras also add heat inside your enclosure. If your enclosure can only shed 40 W in total, the module itself has to run below its 40 W ceiling, and the datasheet doesn't say how many TOPS you get at lower power settings. I'd ask an applications engineer to confirm the performance at the power mode you can actually sustain.
- The thermal limit is not an ambient temperature. The datasheet's 80 °C limit is the module's TTP (Thermal Transfer Plate) limit, not an ambient operating temperature. Your thermal design has to keep the TTP at or below 80 °C.
- 200 TOPS is a sparse INT8 figure. The datasheet doesn't give a dense INT8 number. If you compare this module with others, compare it against other sparse INT8 Base-mode figures.

Where it is in the datasheet: Everything above is on page 1 of NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf. The spec table lists Power Envelope Min/Max (15/40 W), Power Super Mode Min/Max (15/60 W), Max AI Perf (200 TOPS), Max AI Perf Super Mode (241 TOPS) and Module Max TTP (80 °C). The summary paragraph on the same page restates "up to 200 INT8 TOPS (sparse) … 15–40W".

Sources: NVIDIA_Jetson_AGX_Orin_32GB_datasheet.pdf, p.1

---

## 2. Compare two products

**Query:** *A customer is choosing between Jetson AGX Orin 64GB and Jetson AGX Orin Industrial. What do they gain and lose with the Industrial version?*

**Agent's answer (live):**

The Industrial version has the same compute hardware and pinout as the AGX Orin 64GB. It allows a higher module thermal limit (85 °C vs 80 °C TTP) and a wider power envelope that goes up to 75 W. In return, its datasheet lists lower peak AI performance (248 vs 275 TOPS) and lower FP32 (4.8 vs 5.3 TFLOPS).

| Attribute | AGX Orin 64GB | AGX Orin Industrial |
|---|---|---|
| GPU | Ampere, 2048 CUDA cores, 64 Tensor cores | Same |
| NVDLA engines | 2 | 2 |
| CPU cores | 12 (Cortex-A78AE) | 12 (core type not stated) |
| Memory | 64 GB LPDDR5, 204.8 GB/s | Same |
| Max AI perf | 275 TOPS (INT8, sparse) | 248 TOPS (INT8, sparsity not stated) |
| Max FP32 | 5.3 TFLOPS | 4.8 TFLOPS |
| Power envelope | 15–60 W | 15–75 W |
| Module max TTP | 80 °C | 85 °C |
| Form factor | 699-pin B2B (100×87 mm) | Same, and the datasheet says it's pin-compatible with AGX Orin |

What they gain with the Industrial version
- An industrial-grade module with "extended temp", as its datasheet summary describes it. The only number given is a TTP limit 5 °C higher.
- A wider power envelope, up to 75 W.
- Pin compatibility with AGX Orin, so the same carrier board design should carry over.

What they lose
- Peak AI performance is about 10% lower on paper, and FP32 is 0.5 TFLOPS lower.
- They need to budget for up to 75 W of module power and the cooling that goes with it, instead of 60 W.

Caveats
- The TOPS figures may not use the same basis. The 64GB figure is INT8 sparse. The Industrial datasheet says INT8 but doesn't say whether it's sparse or dense, so the 275 vs 248 gap isn't fully confirmed. An applications engineer can check this.
- TTP is not ambient temperature. 80 °C and 85 °C are limits on the module's thermal transfer plate. The ambient operating temperature depends on the carrier board, enclosure and cooling, and neither datasheet gives one.
- The datasheets don't state the Industrial version's ambient temperature range, ECC, shock or vibration ratings, lifecycle, or price. Since these are usually why people choose an industrial module, I'd send them to NVIDIA Marketplace Sales or an applications engineer before the customer decides.
- Neither module is marked EOL.

Sources: NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf, p.1 · NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf, p.1

---

## 3. Filter by hard requirements

**Query:** *I need a fanless edge box that keeps running at -20 °C, has at least 2 PoE ports for IP cameras, and has 5G. What do you have?*

**Agent's answer (live):**

Only one product in the catalog meets all three requirements: the Vecow EAC-2100. It is fanless, rated down to −20 °C, has 2 PoE ports and has 5G. Its −20 °C rating is the lowest it goes, so it has no margin below your requirement.

| | Vecow EAC-2100 ✅ | Aetina AIB-MN33-S1 | Neousys NRU-120S | Seeed reComputer J2012 |
|---|---|---|---|---|
| Fanless | Yes | Not stated | Fan/Fanless | Yes |
| Min operating temp | −20 °C | −25 °C | −25 °C | −20 °C |
| PoE ports (standard) | 2 (802.3at) | 2 (802.3af, 30 W total) | 4 (802.3at) | 1 (802.3af) |
| Cellular | 5G | 5G | 4G/LTE | 5G |
| Lifecycle | Active | Active | EOL | EOL |
| Module | Jetson Xavier NX 8GB | Jetson Orin NX 8GB | Jetson AGX Xavier 32GB | Jetson Xavier NX 16GB |
| AI perf | 21 TOPS (basis not stated) | 70 INT8 TOPS base / 117 Super | 22 INT8 TOPS (dense) | 21 TOPS |

Caveats
- EAC-2100 temperature: the rating "depends on power mode". It's rated −20 to 65 °C. If the site can go below −20 °C, or you need margin, ask an applications engineer which power mode holds that range.
- EAC-2100 PoE budget: the datasheet doesn't give the total PoE budget. Check it against your cameras' power draw.
- Aetina AIB-MN33-S1: this is the strongest near-miss. It has more compute (Orin NX) and goes down to −25 °C. But its datasheet doesn't say whether it's fanless. Its PoE is 802.3af with 30 W shared across both ports. In general terms, 802.3af gives up to about 15 W per port and 802.3at (PoE+) up to about 30 W, so this suits low-power cameras. Its temperature range also depends on power mode. If it turns out to be fanless, it's worth considering. I can check that with an applications engineer.
- EOL: the NRU-120S and reComputer J2012 are both end-of-life, so I'm not recommending them.
- AI Blox MX1010-1: it's fanless and rated to −25 °C, but it has only 1 Ethernet port and 4G/LTE, so it misses both the PoE and 5G requirements.
- The catalog has nothing on pricing, stock or lead times. NVIDIA Marketplace Sales can quote the EAC-2100 for you.

Sources: Vecow_EAC_2100_datasheet.pdf, p.1–2 · Aetina_AIB_MN33_S1_datasheet.pdf, p.1–2 · Neousys_NRU_120S_datasheet.pdf, p.1–2 · Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf, p.1–2 · AI_Blox_Blox_MX1010_1_datasheet.pdf, p.1

---

## 4. Recommend for a use case

**Query:** *We're adding AI video analytics to train carriages. Which product would you recommend, and why?*

**Agent's answer (live):**

I recommend the Vecow EAC-2100. It is the only product in the catalog that lists railway certifications (EN 50155 and EN 50121-3-2) and names railway as an application domain. It is also an Active product.

| Attribute | Vecow EAC-2100 |
|---|---|
| Rail certifications | EN 50155, EN 50121-3-2 (plus CE, FCC) |
| Lifecycle | Active |
| Compute | Jetson Xavier NX, 8 GB variant; 21 TOPS (the datasheet doesn't say on what basis) |
| Camera inputs | 4 GMSL2 (Fakra-Z) |
| Network / PoE | 4× GbE, of which 2 are PoE+ (802.3at) |
| Power input | 9–50 V DC |
| Operating temp | −20 to 65 °C, depends on power mode |
| Cooling | Fanless |
| Shock / vibration | MIL-STD-810G, Method 516.7 / Method 514.7 Cat. 4 |
| Humidity | 5–95 % non-condensing |
| Mounting | Wall mount, DIN rail |
| Connectivity | 5G, SIM slot, CAN, 2 serial ports |

Near-misses (none of these lists EN 50155):
- Neousys NRU-120S: rugged, with 4 PoE+ ports, 8–35 V input and MIL-STD-810G. But it is EOL, so I wouldn't use it for new designs.
- Aetina AIB-MN33-S1: Active, with more compute (117 TOPS in Super mode, from a Jetson Orin NX 8GB) and a −25 to 80 °C range. But it has no rail certification, and its PoE is only 802.3af with 30 W across 2 ports.
- Seeed reComputer Industrial J2012: EOL and has no rail certification.

Caveats
- Compute headroom: 21 TOPS is modest. How many camera streams it can handle depends on your models and resolution. The catalog has no benchmarks, so an applications engineer should size this against your workload.
- Module not fully documented here: the EAC-2100 uses the 8 GB Xavier NX. The catalog only has a datasheet for the 16 GB version, so module-level details for the 8 GB part aren't available here.
- Not in the datasheet: pricing, lead time and stock. I can pass these to NVIDIA Marketplace Sales.
- General context, not datasheet claims: EN 50155 is the standard for electronic equipment on rolling stock, covering power-supply variation, temperature and shock. EN 50121-3-2 covers EMC for rolling-stock apparatus. Ask Vecow to confirm the exact compliance classes for your carriage environment.

If you tell me how many cameras each carriage has, and their resolution and frame rate, I can check whether a higher-compute option is worth discussing with an applications engineer.

Sources: Vecow_EAC_2100_datasheet.pdf, p.1, p.2 · Neousys_NRU_120S_datasheet.pdf, p.1, p.2 · Aetina_AIB_MN33_S1_datasheet.pdf, p.1, p.2 · Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf, p.1, p.2

---

## 5. A question the catalog can't answer

**Query:** *What's the price and lead time for 500 units of the Jetson AGX Orin 64GB?*

**Agent's answer (live):**

I can't quote either one. Pricing, volume pricing and lead times aren't in the datasheets this assistant works from, so a 500-unit quote has to come from NVIDIA Marketplace Sales.

What the catalog does have on the Jetson AGX Orin 64GB:

| Attribute | Value |
|---|---|
| Device type | System-on-Module (needs a carrier board) |
| AI performance | Up to 275 TOPS, INT8 sparse |
| Memory | 64 GB LPDDR5, 204.8 GB/s |
| Power | 15–60 W |
| Connector | 699-pin B2B (100×87 mm) |
| Lifecycle | Not marked EOL. The datasheet doesn't state a lifecycle end date. |

Caveats
- The only price in the whole catalog is the $249 list price for the Jetson Orin Nano Super Developer Kit. That's a different product and tells you nothing about AGX Orin volume pricing.
- At 500 units the module is only part of the cost. Each unit also needs a carrier board, or you'd buy a partner system built on the module. If you're designing for harsher conditions, the Jetson AGX Orin Industrial is pin-compatible according to its datasheet summary, and Sales can quote both.
- Stock, allocation and custom configurations are also outside the catalog.

To get the quote, I can pass this request to NVIDIA Marketplace Sales. It would help to include the delivery schedule (one shipment or staged), the destination region, and whether you need modules only or carrier boards or complete systems too.

Sources: NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf, p.1 · NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf, p.1 · NVIDIA_Jetson_Orin_Nano_Super_Developer_Kit_datasheet.pdf, p.1

---

## Backup: blank is not "No", and catching a datasheet conflict

**Query:** *Does the EAC-2100 have Wi-Fi? And why does the Neousys NRU-120S say 22 TOPS?*

**Agent's answer (live):**

EAC-2100: The datasheet doesn't say whether it has Wi-Fi. There's no Wi-Fi/Bluetooth entry for it, which isn't the same as "no." For wireless, it does list 5G cellular and a SIM slot.

NRU-120S: Neousys rates it at 22 INT8 TOPS (dense), but the datasheet for the module inside it, the Jetson AGX Xavier 32GB, says 32 INT8 TOPS. The two datasheets disagree, and the most likely reason is that they measure on different bases.

| | NRU-120S (system) | Jetson AGX Xavier 32GB (module) |
|---|---|---|
| Max AI Perf (TOPS) | 22 | 32 |
| Stated basis | INT8, dense | INT8, sparse/dense not stated |
| Max FP32 (TFLOPS) | 1.41 | 1.41 |
| Max power (W) | 30 (system max consumption) | 10–30 (module power envelope) |

Caveats
- The EAC-2100 may still take a Wi-Fi card. It has an M.2 E-key 2230 slot. As general context (not a datasheet claim), that slot size is commonly used for Wi-Fi/BT cards. Whether Vecow supports or sells a Wi-Fi option isn't stated, so I can check with an applications engineer.
- Why 22 vs 32 is only a guess. The FP32 figure is the same in both datasheets (1.41 TFLOPS), so it looks like a difference in how TOPS was counted, not different hardware. The datasheets don't say which basis the 32 uses, so we'd need to confirm before quoting either number to a customer.
- The NRU-120S is EOL. If a customer is choosing a system, the active ones in the catalog include the Vecow EAC-2100 (21 TOPS) and the Aetina AIB-MN33-S1 (117 TOPS, Super mode). Neither of them states the TOPS basis.

Sources: Vecow_EAC_2100_datasheet.pdf, p.1–2 · Neousys_NRU_120S_datasheet.pdf, p.2 · NVIDIA_Jetson_AGX_Xavier_32GB_datasheet.pdf, p.1 · Aetina_AIB_MN33_S1_datasheet.pdf, p.2

## More backup questions for the live call

- "Which modules share the AGX Orin carrier connector?"
- "Thor T5000 or T4000 for a humanoid robot under 70 W?"
