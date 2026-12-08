"""The catalog schema: one place that says which column exists, what unit it has,
how its value is parsed, and which datasheet attribute(s) feed it.

Adding a new datasheet attribute = adding one line here. Attributes that are not
mapped are NOT dropped: they get an auto-generated text column and are listed in
the QA sheet so a human can decide how to type them.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    key: str            # stable machine name (used in JSON / code)
    header: str         # Excel header, unit included
    group: str          # header colour band in Excel
    kind: str           # int | float | text | yes | range_min | range_max | dims | ...
    description: str
    unit: str = ""


# (attribute in datasheet) -> list of (column key, parser kind)
# A range attribute such as "Power Envelope = 15–40 W" feeds two columns.
ATTRIBUTE_MAP: dict[str, list[tuple[str, str]]] = {
    # Identity
    "Manufacturer": [("manufacturer", "text")],
    "Product Line": [("product_line", "text")],
    "Device Type": [("device_type", "text")],
    "Lifecycle Status": [("lifecycle_status", "text")],
    # Compatibility
    "Compute Platforms": [("platform", "text")],
    "Compute Module Families": [("module_family", "text")],
    "Compute Modules": [("compute_module", "text")],
    # Compute
    "GPU Architecture": [("gpu_architecture", "text")],
    "GPU CUDA Cores": [("cuda_cores", "int")],
    "Tensor Cores": [("tensor_cores", "int")],
    "NVDLA Engines": [("nvdla_engines", "int")],
    "CPU Cores": [("cpu_cores", "int")],
    # Memory / storage
    "Memory": [("memory_gb", "float")],
    "Memory Type": [("memory_type", "text")],
    "Memory Bandwidth (GB/s)": [("mem_bw_gbps", "float")],
    "Memory Bandwidth, Super mode (GB/s)": [("mem_bw_super_gbps", "float")],
    "Onboard Storage": [("storage_gb", "float")],
    '2.5" Drive Bays': [("drive_bays_25", "int")],
    # Performance
    "Max AI Performance (TOPS)": [("ai_tops", "float")],
    "Max AI Performance, Super mode (TOPS)": [("ai_tops_super", "float")],
    "AI Performance Basis": [("ai_perf_basis", "text")],
    "Max FP4 AI Performance (TFLOPS)": [("fp4_tflops", "float")],
    "Max FP32 TFLOPS": [("fp32_tflops", "float")],
    "Max FP32 TFLOPS, Super mode": [("fp32_tflops_super", "float")],
    # Power
    "Power Envelope": [("power_min_w", "range_min"), ("power_max_w", "range_max")],
    "Power Envelope, Super mode": [("power_super_min_w", "range_min"), ("power_super_max_w", "range_max")],
    "Max Power Consumption": [("max_power_consumption_w", "float")],
    "Power Input": [("power_input_min_v", "range_min"), ("power_input_max_v", "range_max")],
    "PoE Standard": [("poe_standard", "text")],
    "PoE Total Power Budget (W)": [("poe_budget_w", "float")],
    # Thermal
    "Module Max TTP Temperature": [("module_max_ttp_c", "float")],
    "Module Max Junction Temperature": [("module_max_tj_c", "float")],
    "Min Operating Temp (device)": [("op_temp_min_c", "float")],
    "Max Operating Temp (device)": [("op_temp_max_c", "float")],
    "Operating Temp Condition": [("op_temp_condition", "text")],
    "Cooling": [("cooling", "text")],
    # Mechanical / environmental
    "Form Factor": [("form_factor", "text")],
    "Dimensions": [("dimensions_mm", "text"), ("length_mm", "dim0"), ("width_mm", "dim1"), ("height_mm", "dim2")],
    "Weight": [("weight_g", "float")],
    "IP Rating": [("ip_rating", "text")],
    "Mounting Type": [("mounting", "text")],
    "Shock Rating": [("shock_rating", "text")],
    "Vibration Rating": [("vibration_rating", "text")],
    "Humidity Rating": [("humidity_rating", "text")],
    # I/O
    "Ethernet Ports": [("ethernet_ports", "int")],
    "Max Ethernet Speed": [("max_ethernet_gbps", "gbe")],
    "SFP/QSFP Ports": [("sfp_qsfp_ports", "int")],
    "PoE": [("poe", "yes")],
    "PoE Port Count": [("poe_ports", "int")],
    "USB Ports": [("usb_ports", "int")],
    "HDMI": [("hdmi", "yes")],
    "DisplayPort": [("displayport", "yes")],
    "MIPI Camera Inputs": [("mipi_camera_inputs", "int")],
    "GMSL Camera Inputs": [("gmsl_camera_inputs", "int")],
    "CAN Bus": [("can_bus", "yes")],
    "CAN Port Count": [("can_ports", "int")],
    "Serial COM": [("serial_com", "yes")],
    "Serial Port Count": [("serial_ports", "int")],
    "Digital IO": [("digital_io", "yes")],
    "Digital I/O Channels (Total)": [("dio_total", "int")],
    "Digital Input Channels": [("di_channels", "int")],
    "Digital Output Channels": [("do_channels", "int")],
    "M.2 Slot": [("m2_slot", "yes")],
    "M.2 Slot Count": [("m2_slot_count", "int")],
    "M.2 Slots (Key / Size)": [("m2_keys", "text")],
    "mPCIe": [("mpcie", "yes")],
    "Mini-PCIe Slot Count": [("mpcie_count", "int")],
    "PCIe Max Generation": [("pcie_max_gen", "int")],
    "SIM Slot": [("sim_slot", "yes")],
    "SD/TF Card": [("sd_card", "yes")],
    # Connectivity
    "WiFi/Bluetooth": [("wifi_bt", "yes")],
    "Cellular": [("cellular", "text")],
    # Software / ecosystem / compliance
    "SDK Support": [("sdk_support", "text")],
    "Marketplace Listings": [("marketplace", "text")],
    "Partner Programs": [("partner_programs", "text")],
    "Certifications": [("certifications", "text")],
    "Application Domains": [("application_domains", "text")],
}

G_ID, G_CMP, G_PERF, G_MEM, G_PWR, G_THM, G_MECH, G_IO, G_SW, G_SUM, G_SRC = (
    "Identity", "Compute", "AI performance", "Memory & storage", "Power", "Thermal",
    "Mechanical & environmental", "I/O & connectivity", "Software & compliance",
    "From summary text", "Provenance",
)

COLUMNS: list[Column] = [
    # ---- identity (who / what is it)
    Column("product_id", "Product ID", G_ID, "text", "Stable id derived from the PDF file name."),
    Column("product_name", "Product Name", G_ID, "text", "Product title as printed at the top of the datasheet."),
    Column("manufacturer", "Manufacturer", G_ID, "text", "From the 'Manufacturer' row; NVIDIA datasheets have no such row, so it is taken from the file name."),
    Column("product_category", "Product Category", G_ID, "text", "Normalised: Compute module / Developer kit / Board kit / Partner edge system. Derived from 'Device Type' (partner systems have none)."),
    Column("device_type", "Device Type (as printed)", G_ID, "text", "Raw 'Device Type' value."),
    Column("platform", "Platform", G_ID, "text", "'Compute Platforms' row (NVIDIA Jetson / NVIDIA IGX)."),
    Column("module_family", "Module Family", G_ID, "text", "'Compute Module Families' row, e.g. Jetson AGX Orin. For partner systems: the family of the module inside."),
    Column("compute_module", "Compute Module (as listed)", G_ID, "text", "'Compute Modules' row (only some partner systems state the exact module)."),
    Column("module_in_catalog", "Module Row In Catalog", G_ID, "text", "Derived link: which catalog row is the module inside this system (or why none matches)."),
    Column("product_line", "Product Line", G_ID, "text", "Vendor product line/series (partner systems)."),
    Column("lifecycle_status", "Lifecycle Status", G_ID, "text", "Active / EOL when stated. Blank = not stated."),
    # ---- compute
    Column("gpu_architecture", "GPU Architecture", G_CMP, "text", "Maxwell / Pascal / Volta / Ampere / Blackwell."),
    Column("cuda_cores", "GPU CUDA Cores", G_CMP, "int", "", "cores"),
    Column("tensor_cores", "Tensor Cores", G_CMP, "int", "0 means the datasheet says 0 (no tensor cores); blank means not stated.", "cores"),
    Column("nvdla_engines", "NVDLA Engines", G_CMP, "int", "Deep-learning accelerators. 0 = stated as none.", "engines"),
    Column("cpu_cores", "CPU Cores", G_CMP, "int", "", "cores"),
    Column("cpu_model", "CPU Core Type", G_SUM, "text", "Parsed from the summary sentence (e.g. Cortex-A78AE). Not in the spec table."),
    # ---- performance
    Column("ai_tops", "Max AI Perf (TOPS)", G_PERF, "float", "Base-mode AI performance as stated. Basis (INT8 sparse/dense) differs between datasheets - see 'AI Perf Basis'.", "TOPS"),
    Column("ai_tops_super", "Max AI Perf Super Mode (TOPS)", G_PERF, "float", "JetPack 'Super mode' AI performance.", "TOPS"),
    Column("ai_perf_basis", "AI Perf Basis", G_PERF, "text", "Precision/sparsity the TOPS figure refers to. Table row if present, otherwise parsed from the summary."),
    Column("fp4_tflops", "Max FP4 AI Perf (TFLOPS)", G_PERF, "float", "Blackwell (Thor) FP4 sparse figure. Not comparable 1:1 with INT8 TOPS.", "TFLOPS"),
    Column("fp32_tflops", "Max FP32 (TFLOPS)", G_PERF, "float", "", "TFLOPS"),
    Column("fp32_tflops_super", "Max FP32 Super Mode (TFLOPS)", G_PERF, "float", "", "TFLOPS"),
    # ---- memory & storage
    Column("memory_gb", "Memory (GB)", G_MEM, "float", "", "GB"),
    Column("memory_type", "Memory Type", G_MEM, "text", ""),
    Column("mem_bw_gbps", "Memory Bandwidth (GB/s)", G_MEM, "float", "", "GB/s"),
    Column("mem_bw_super_gbps", "Memory Bandwidth Super Mode (GB/s)", G_MEM, "float", "", "GB/s"),
    Column("ecc_memory", "ECC Memory", G_SUM, "yes", "'Yes' when the summary says the memory has ECC."),
    Column("storage_gb", "Onboard Storage (GB)", G_MEM, "float", "", "GB"),
    Column("drive_bays_25", '2.5" Drive Bays', G_MEM, "int", ""),
    # ---- power
    Column("power_min_w", "Power Envelope Min (W)", G_PWR, "float", "Lower end of the module power envelope.", "W"),
    Column("power_max_w", "Power Envelope Max (W)", G_PWR, "float", "Upper end of the module power envelope (base mode).", "W"),
    Column("power_super_min_w", "Power Super Mode Min (W)", G_PWR, "float", "", "W"),
    Column("power_super_max_w", "Power Super Mode Max (W)", G_PWR, "float", "", "W"),
    Column("max_power_consumption_w", "Max Power Consumption (W)", G_PWR, "float", "System-level max draw (partner systems).", "W"),
    Column("power_input_min_v", "Power Input Min (V)", G_PWR, "float", "DC input range, lower end.", "V"),
    Column("power_input_max_v", "Power Input Max (V)", G_PWR, "float", "DC input range, upper end.", "V"),
    Column("poe_standard", "PoE Standard", G_PWR, "text", "802.3af (PoE, 15.4 W/port) or 802.3at (PoE+, 30 W/port)."),
    Column("poe_budget_w", "PoE Total Budget (W)", G_PWR, "float", "", "W"),
    # ---- thermal
    Column("op_temp_min_c", "Operating Temp Min (°C)", G_THM, "float", "Device ambient operating range, lower end.", "°C"),
    Column("op_temp_max_c", "Operating Temp Max (°C)", G_THM, "float", "Device ambient operating range, upper end.", "°C"),
    Column("op_temp_condition", "Operating Temp Condition", G_THM, "text", "Caveats on the temperature range."),
    Column("module_max_ttp_c", "Module Max TTP (°C)", G_THM, "float", "Module thermal transfer plate limit (not ambient).", "°C"),
    Column("module_max_tj_c", "Module Max Junction (°C)", G_THM, "float", "Silicon junction limit (not ambient).", "°C"),
    Column("cooling", "Cooling", G_THM, "text", "Fanless / Fan/Fanless."),
    # ---- mechanical
    Column("form_factor", "Form Factor / Connector", G_MECH, "text", "Module connector and size, e.g. 699-pin B2B (100x87mm)."),
    Column("dimensions_mm", "Dimensions (mm, as printed)", G_MECH, "text", ""),
    Column("length_mm", "Dim 1 (mm)", G_MECH, "float", "First dimension as printed.", "mm"),
    Column("width_mm", "Dim 2 (mm)", G_MECH, "float", "Second dimension as printed.", "mm"),
    Column("height_mm", "Dim 3 (mm)", G_MECH, "float", "Third dimension as printed.", "mm"),
    Column("weight_g", "Weight (g)", G_MECH, "float", "", "g"),
    Column("ip_rating", "IP Rating", G_MECH, "text", ""),
    Column("mounting", "Mounting", G_MECH, "text", ""),
    Column("shock_rating", "Shock Rating", G_MECH, "text", ""),
    Column("vibration_rating", "Vibration Rating", G_MECH, "text", ""),
    Column("humidity_rating", "Humidity Rating", G_MECH, "text", ""),
    # ---- I/O
    Column("ethernet_ports", "Ethernet Ports", G_IO, "int", ""),
    Column("max_ethernet_gbps", "Max Ethernet Speed (Gb/s)", G_IO, "float", "Parsed from e.g. '25GbE'.", "Gb/s"),
    Column("sfp_qsfp_ports", "SFP/QSFP Ports", G_IO, "int", ""),
    Column("poe", "PoE", G_IO, "yes", "Yes = stated. Blank = not stated (not the same as 'No')."),
    Column("poe_ports", "PoE Ports", G_IO, "int", ""),
    Column("usb_ports", "USB Ports", G_IO, "int", ""),
    Column("hdmi", "HDMI", G_IO, "yes", ""),
    Column("displayport", "DisplayPort", G_IO, "yes", ""),
    Column("mipi_camera_inputs", "MIPI CSI Camera Inputs", G_IO, "int", ""),
    Column("gmsl_camera_inputs", "GMSL Camera Inputs", G_IO, "int", ""),
    Column("can_bus", "CAN Bus", G_IO, "yes", ""),
    Column("can_ports", "CAN Ports", G_IO, "int", ""),
    Column("serial_com", "Serial COM", G_IO, "yes", ""),
    Column("serial_ports", "Serial Ports", G_IO, "int", ""),
    Column("digital_io", "Digital I/O", G_IO, "yes", ""),
    Column("dio_total", "Digital I/O Channels (Total)", G_IO, "int", ""),
    Column("di_channels", "Digital Inputs", G_IO, "int", ""),
    Column("do_channels", "Digital Outputs", G_IO, "int", ""),
    Column("m2_slot", "M.2 Slot", G_IO, "yes", ""),
    Column("m2_slot_count", "M.2 Slot Count", G_IO, "int", ""),
    Column("m2_keys", "M.2 Keys / Sizes", G_IO, "text", ""),
    Column("mpcie", "mPCIe", G_IO, "yes", ""),
    Column("mpcie_count", "Mini-PCIe Slots", G_IO, "int", ""),
    Column("pcie_max_gen", "PCIe Max Gen", G_IO, "int", ""),
    Column("sim_slot", "SIM Slot", G_IO, "yes", ""),
    Column("sd_card", "SD/TF Card", G_IO, "yes", ""),
    Column("wifi_bt", "Wi-Fi/Bluetooth", G_IO, "yes", ""),
    Column("cellular", "Cellular", G_IO, "text", "4G/LTE or 5G."),
    # ---- software & compliance
    Column("sdk_support", "SDK (JetPack)", G_SW, "text", ""),
    Column("certifications", "Certifications", G_SW, "text", ""),
    Column("application_domains", "Application Domains", G_SW, "text", ""),
    Column("marketplace", "Marketplace Listings", G_SW, "text", ""),
    Column("partner_programs", "Partner Programs", G_SW, "text", ""),
    # ---- facts that only exist in the summary sentence
    Column("price_usd", "List Price (USD)", G_SUM, "float", "Parsed from the summary when a $ price is given.", "USD"),
    Column("part_number", "Part Number", G_SUM, "text", "First 'P/N' in the summary."),
    Column("lifecycle_until", "Lifecycle Until (year)", G_SUM, "int", "Parsed from 'lifecycle (until YYYY)' in the summary."),
    Column("summary", "Summary (as printed)", G_SUM, "text", "The datasheet's one-paragraph description. Holds facts the table does not (e.g. 5GbE RJ45, Wi-Fi 6E, pin compatibility)."),
    # ---- provenance
    Column("source_file", "Source File", G_SRC, "text", "Datasheet PDF this row was built from."),
    Column("source_pages", "Source Pages", G_SRC, "text", "Pages that contributed values. Per-cell page is in the 'Sources' sheet and in each cell's comment."),
]

COLUMN_BY_KEY = {c.key: c for c in COLUMNS}

CATEGORY_MAP = {
    "System-on-Module": "Compute module",
    "Developer Kit": "Developer kit",
    "Board Kit": "Board kit",
}
