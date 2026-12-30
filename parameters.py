"""
parameters.py — Complete numeric parameter definitions for Deye SUN-3K-SG04LP1-24-EU-SM1.

Register definitions adapted from StephanJoubert/home_assistant_solarman
(https://github.com/StephanJoubert/home_assistant_solarman), licensed Apache-2.0,
and hardware-verified directly against live SUN-3K-SG04LP1-24 holding registers.

BACKWARDS-COMPATIBILITY GUARANTEE:
All 78 original live metric names (solar, battery, grid, load, inverter, alert,
time-of-use, and live status codes) are preserved with identical Prometheus names,
units, scales, and signs so existing Grafana dashboards and alerting rules keep working.
"""

PARAMETERS: list[dict] = []

# ── Solar ──────────────────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "PV1 Power",            "group": "solar",   "rule": 1, "scale": 1,    "registers": [0x00BA], "uom": "W",   "help": "PV string 1 input power"},
    {"name": "PV2 Power",            "group": "solar",   "rule": 1, "scale": 1,    "registers": [0x00BB], "uom": "W",   "help": "PV string 2 input power"},
    {"name": "PV1 Voltage",          "group": "solar",   "rule": 1, "scale": 0.1,  "registers": [0x006D], "uom": "V",   "help": "PV string 1 voltage"},
    {"name": "PV2 Voltage",          "group": "solar",   "rule": 1, "scale": 0.1,  "registers": [0x006F], "uom": "V",   "help": "PV string 2 voltage"},
    {"name": "PV1 Current",          "group": "solar",   "rule": 1, "scale": 0.1,  "registers": [0x006E], "uom": "A",   "help": "PV string 1 current"},
    {"name": "PV2 Current",          "group": "solar",   "rule": 1, "scale": 0.1,  "registers": [0x0070], "uom": "A",   "help": "PV string 2 current"},
    {"name": "Daily Production",     "group": "solar",   "rule": 1, "scale": 0.1,  "registers": [0x006C], "uom": "kWh", "help": "Solar energy produced today"},
    {"name": "Total Production",     "group": "solar",   "rule": 3, "scale": 0.1,  "registers": [0x0060, 0x0061], "uom": "kWh", "help": "Total lifetime solar energy produced"},
    {"name": "Micro Inverter Power", "group": "solar",   "rule": 1, "scale": 1,    "registers": [0x00A6], "uom": "W",   "help": "Micro-inverter / generator input power"},
]

# ── Battery ────────────────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "Battery Voltage",          "group": "battery", "rule": 1, "scale": 0.01, "registers": [0x00B7], "uom": "V",   "help": "Battery pack voltage"},
    {"name": "Battery Current",          "group": "battery", "rule": 2, "scale": 0.01, "registers": [0x00BF], "uom": "A",   "help": "Battery current (negative = charging)"},
    {"name": "Battery Power",            "group": "battery", "rule": 2, "scale": 1,    "registers": [0x00BE], "uom": "W",   "help": "Battery power (negative = charging)"},
    {"name": "Battery SOC",              "group": "battery", "rule": 1, "scale": 1,    "registers": [0x00B8], "uom": "%",   "help": "Battery state of charge"},
    {"name": "Battery Temperature",      "group": "battery", "rule": 1, "scale": 0.1,  "offset": 1000, "registers": [0x00B6], "uom": "°C", "help": "Battery temperature"},
    {"name": "Daily Battery Charge",     "group": "battery", "rule": 1, "scale": 0.1,  "registers": [0x0046], "uom": "kWh", "help": "Energy charged into battery today"},
    {"name": "Daily Battery Discharge",  "group": "battery", "rule": 1, "scale": 0.1,  "registers": [0x0047], "uom": "kWh", "help": "Energy discharged from battery today"},
    {"name": "Total Battery Charge",     "group": "battery", "rule": 3, "scale": 0.1,  "registers": [0x0048, 0x0049], "uom": "kWh", "help": "Total lifetime energy charged into battery"},
    {"name": "Total Battery Discharge",  "group": "battery", "rule": 3, "scale": 0.1,  "registers": [0x004A, 0x004B], "uom": "kWh", "help": "Total lifetime energy discharged from battery"},
    {"name": "Battery SOH",              "group": "battery", "rule": 1, "scale": 1,    "registers": [0x00C5], "uom": "%",   "help": "Battery state of health"},
]

# ── BMS Live Telemetry (Closed-Loop CAN/RS485, 0x0138..0x013F) ─────────────────
PARAMETERS += [
    {"name": "BMS Charge Voltage",          "group": "bms", "rule": 1, "scale": 0.01, "registers": [0x0138], "uom": "V",  "help": "BMS target max charge voltage"},
    {"name": "BMS Discharge Voltage",       "group": "bms", "rule": 1, "scale": 0.01, "registers": [0x0139], "uom": "V",  "help": "BMS minimum discharge voltage"},
    {"name": "BMS Charge Current Limit",    "group": "bms", "rule": 2, "scale": 1,    "registers": [0x013A], "uom": "A",  "help": "BMS real-time max allowed charge current (CCL)"},
    {"name": "BMS Discharge Current Limit", "group": "bms", "rule": 2, "scale": 1,    "registers": [0x013B], "uom": "A",  "help": "BMS real-time max allowed discharge current (DCL)"},
    {"name": "BMS SOC",                     "group": "bms", "rule": 1, "scale": 1,    "registers": [0x013C], "uom": "%",  "help": "Battery SOC reported directly by BMS"},
    {"name": "BMS Voltage",                 "group": "bms", "rule": 1, "scale": 0.01, "registers": [0x013D], "uom": "V",  "help": "Battery pack voltage reported directly by BMS"},
    {"name": "BMS Current",                 "group": "bms", "rule": 2, "scale": 1,    "registers": [0x013E], "uom": "A",  "help": "Battery current reported directly by BMS (signed)"},
    {"name": "BMS Temperature",             "group": "bms", "rule": 1, "scale": 0.1,  "offset": 1000, "registers": [0x013F], "uom": "°C", "help": "Battery temperature reported directly by BMS"},
]

# ── Grid ───────────────────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "Total Grid Power",      "group": "grid", "rule": 2, "scale": 1,   "registers": [0x00A9], "uom": "W",   "help": "Net grid power (positive = importing)"},
    {"name": "Grid Voltage L1",       "group": "grid", "rule": 1, "scale": 0.1, "registers": [0x0096], "uom": "V",   "help": "Grid voltage phase L1"},
    {"name": "Grid Voltage L2",       "group": "grid", "rule": 1, "scale": 0.1, "registers": [0x0097], "uom": "V",   "help": "Grid voltage phase L2"},
    {"name": "Grid Current L1",       "group": "grid", "rule": 1, "scale": 0.01,"registers": [0x00A0], "uom": "A",   "help": "Grid current phase L1"},
    {"name": "Grid Current L2",       "group": "grid", "rule": 1, "scale": 0.01,"registers": [0x00A1], "uom": "A",   "help": "Grid current phase L2"},
    {"name": "Internal CT L1 Power",  "group": "grid", "rule": 2, "scale": 1,   "registers": [0x00A7], "uom": "W",   "help": "Internal CT sensor power L1"},
    {"name": "Internal CT L2 Power",  "group": "grid", "rule": 2, "scale": 1,   "registers": [0x00A8], "uom": "W",   "help": "Internal CT sensor power L2"},
    {"name": "External CT L1 Power",  "group": "grid", "rule": 2, "scale": 1,   "registers": [0x00AA], "uom": "W",   "help": "External CT sensor power L1"},
    {"name": "External CT L2 Power",  "group": "grid", "rule": 2, "scale": 1,   "registers": [0x00AB], "uom": "W",   "help": "External CT sensor power L2"},
    {"name": "Daily Energy Bought",   "group": "grid", "rule": 1, "scale": 0.1, "registers": [0x004C], "uom": "kWh", "help": "Energy imported from grid today"},
    {"name": "Daily Energy Sold",     "group": "grid", "rule": 1, "scale": 0.1, "registers": [0x004D], "uom": "kWh", "help": "Energy exported to grid today"},
    {"name": "Total Energy Bought",   "group": "grid", "rule": 3, "scale": 0.1, "registers": [0x004E, 0x0050], "uom": "kWh", "help": "Total lifetime energy imported from grid"},
    {"name": "Total Energy Sold",     "group": "grid", "rule": 3, "scale": 0.1, "registers": [0x0051, 0x0052], "uom": "kWh", "help": "Total lifetime energy exported to grid"},
    {"name": "Total Grid Production", "group": "grid", "rule": 4, "scale": 0.1, "registers": [0x003F, 0x0040], "uom": "kWh", "help": "Total grid production energy"},
]

# ── Load ───────────────────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "Total Load Power",       "group": "load", "rule": 1, "scale": 1,   "registers": [0x00B2], "uom": "W",   "help": "Total house load power"},
    {"name": "Load L1 Power",          "group": "load", "rule": 1, "scale": 1,   "registers": [0x00B0], "uom": "W",   "help": "House load power phase L1"},
    {"name": "Load L2 Power",          "group": "load", "rule": 1, "scale": 1,   "registers": [0x00B1], "uom": "W",   "help": "House load power phase L2"},
    {"name": "Load Apparent Power",    "group": "load", "rule": 1, "scale": 1,   "registers": [0x00B3], "uom": "VA",  "help": "Total house load apparent power"},
    {"name": "Load Voltage",           "group": "load", "rule": 1, "scale": 0.1, "registers": [0x009D], "uom": "V",   "help": "Load output voltage"},
    {"name": "Daily Load Consumption", "group": "load", "rule": 1, "scale": 0.1, "registers": [0x0054], "uom": "kWh", "help": "Load energy consumed today"},
    {"name": "Total Load Consumption", "group": "load", "rule": 3, "scale": 0.1, "registers": [0x0055, 0x0056], "uom": "kWh", "help": "Total lifetime load energy consumed"},
]

# ── Inverter ───────────────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "Total Power",           "group": "inverter", "rule": 2, "scale": 1,    "registers": [0x00AF], "uom": "W",  "help": "Total inverter output power"},
    {"name": "Grid Frequency",        "group": "inverter", "rule": 1, "scale": 0.01, "registers": [0x004F], "uom": "Hz", "help": "Grid frequency"},
    {"name": "Load Frequency",        "group": "inverter", "rule": 1, "scale": 0.01, "registers": [0x00C0], "uom": "Hz", "help": "Load output frequency"},
    {"name": "Current L1",            "group": "inverter", "rule": 2, "scale": 0.01, "registers": [0x00A4], "uom": "A",  "help": "Inverter output current L1"},
    {"name": "Current L2",            "group": "inverter", "rule": 2, "scale": 0.01, "registers": [0x00A5], "uom": "A",  "help": "Inverter output current L2"},
    {"name": "Inverter L1 Power",     "group": "inverter", "rule": 2, "scale": 1,    "registers": [0x00AD], "uom": "W",  "help": "Inverter output power L1"},
    {"name": "Inverter L2 Power",     "group": "inverter", "rule": 2, "scale": 1,    "registers": [0x00AE], "uom": "W",  "help": "Inverter output power L2"},
    {"name": "DC Temperature",        "group": "inverter", "rule": 2, "scale": 0.1,  "offset": 1000, "registers": [0x005A], "uom": "°C", "help": "DC side (MPPT) heatsink temperature"},
    {"name": "AC Temperature",        "group": "inverter", "rule": 2, "scale": 0.1,  "offset": 1000, "registers": [0x005B], "uom": "°C", "help": "AC side inverter heatsink temperature"},
    {"name": "Rated Power",           "group": "inverter", "rule": 1, "scale": 0.1,  "registers": [0x0010], "uom": "W",  "help": "Inverter rated AC output power"},
    {"name": "Control Board Version", "group": "inverter", "rule": 1, "scale": 1,    "registers": [0x000D], "uom": "",   "help": "Control board firmware version code"},
    {"name": "Comm Board Version",    "group": "inverter", "rule": 1, "scale": 1,    "registers": [0x000E], "uom": "",   "help": "Communication board firmware version code"},
]

# ── Alert & Fault Words ────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "Alert",        "group": "alert", "rule": 6, "scale": 1, "registers": [0x0065, 0x0066, 0x0067, 0x0068, 0x0069, 0x006A], "uom": "", "help": "Inverter fault/alert bitmask (OR of fault words 1-6)"},
    {"name": "Fault Word 1", "group": "alert", "rule": 1, "scale": 1, "registers": [0x0065], "uom": "", "help": "Inverter fault register 1 (0x0065)"},
    {"name": "Fault Word 2", "group": "alert", "rule": 1, "scale": 1, "registers": [0x0066], "uom": "", "help": "Inverter fault register 2 (0x0066)"},
    {"name": "Fault Word 3", "group": "alert", "rule": 1, "scale": 1, "registers": [0x0067], "uom": "", "help": "Inverter fault register 3 (0x0067)"},
    {"name": "Fault Word 4", "group": "alert", "rule": 1, "scale": 1, "registers": [0x0068], "uom": "", "help": "Inverter fault register 4 (0x0068)"},
    {"name": "Fault Word 5", "group": "alert", "rule": 1, "scale": 1, "registers": [0x0069], "uom": "", "help": "Inverter fault register 5 (0x0069)"},
    {"name": "Fault Word 6", "group": "alert", "rule": 1, "scale": 1, "registers": [0x006A], "uom": "", "help": "Inverter fault register 6 (0x006A)"},
]

# ── Live Status Registers (numeric codes for Grafana & alerting) ───────────────
PARAMETERS += [
    {"name": "Grid Connected Status",   "group": "status", "rule": 1, "scale": 1, "registers": [0x00C2], "uom": "", "help": "Grid status (0=Off-Grid / power cut, 1=On-Grid)"},
    {"name": "Battery Status Code",     "group": "status", "rule": 1, "scale": 1, "registers": [0x00BD], "uom": "", "help": "Battery status (0=Charge, 1=Stand-by, 2=Discharge)"},
    {"name": "Running Status Code",     "group": "status", "rule": 1, "scale": 1, "registers": [0x003B], "uom": "", "help": "Inverter running status (0=Stand-by, 1=Self-check, 2=Normal, 3=Warning, 4=Fault)"},
    {"name": "SmartLoad Enable Status", "group": "status", "rule": 1, "scale": 1, "registers": [0x00C3], "uom": "", "help": "SmartLoad status register (0x00C3)"},
    {"name": "Gen Connected Status",    "group": "status", "rule": 1, "scale": 1, "registers": [0x00A6], "uom": "", "help": "Generator/Aux input power (>0 = connected)"},
]

# ── Time of Use ────────────────────────────────────────────────────────────────
PARAMETERS += [
    {"name": "Time of Use",           "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x00F8], "uom": "",  "help": "Time-of-use master enable (0=off, 1=on)"},
    {"name": "Time of Use Time 1",    "group": "tou", "rule": 9, "scale": 1,    "registers": [0x00FA], "uom": "",  "help": "TOU slot 1 start time (HHMM)"},
    {"name": "Time of Use Time 2",    "group": "tou", "rule": 9, "scale": 1,    "registers": [0x00FB], "uom": "",  "help": "TOU slot 2 start time (HHMM)"},
    {"name": "Time of Use Time 3",    "group": "tou", "rule": 9, "scale": 1,    "registers": [0x00FC], "uom": "",  "help": "TOU slot 3 start time (HHMM)"},
    {"name": "Time of Use Time 4",    "group": "tou", "rule": 9, "scale": 1,    "registers": [0x00FD], "uom": "",  "help": "TOU slot 4 start time (HHMM)"},
    {"name": "Time of Use Time 5",    "group": "tou", "rule": 9, "scale": 1,    "registers": [0x00FE], "uom": "",  "help": "TOU slot 5 start time (HHMM)"},
    {"name": "Time of Use Time 6",    "group": "tou", "rule": 9, "scale": 1,    "registers": [0x00FF], "uom": "",  "help": "TOU slot 6 start time (HHMM)"},
    {"name": "Time of Use Power 1",   "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0100], "uom": "W", "help": "TOU slot 1 power limit"},
    {"name": "Time of Use Power 2",   "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0101], "uom": "W", "help": "TOU slot 2 power limit"},
    {"name": "Time of Use Power 3",   "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0102], "uom": "W", "help": "TOU slot 3 power limit"},
    {"name": "Time of Use Power 4",   "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0103], "uom": "W", "help": "TOU slot 4 power limit"},
    {"name": "Time of Use Power 5",   "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0104], "uom": "W", "help": "TOU slot 5 power limit"},
    {"name": "Time of Use Power 6",   "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0105], "uom": "W", "help": "TOU slot 6 power limit"},
    {"name": "Time of Use Voltage 1", "group": "tou", "rule": 1, "scale": 0.01, "registers": [0x0106], "uom": "V", "help": "TOU slot 1 target voltage"},
    {"name": "Time of Use Voltage 2", "group": "tou", "rule": 1, "scale": 0.01, "registers": [0x0107], "uom": "V", "help": "TOU slot 2 target voltage"},
    {"name": "Time of Use Voltage 3", "group": "tou", "rule": 1, "scale": 0.01, "registers": [0x0108], "uom": "V", "help": "TOU slot 3 target voltage"},
    {"name": "Time of Use Voltage 4", "group": "tou", "rule": 1, "scale": 0.01, "registers": [0x0109], "uom": "V", "help": "TOU slot 4 target voltage"},
    {"name": "Time of Use Voltage 5", "group": "tou", "rule": 1, "scale": 0.01, "registers": [0x010A], "uom": "V", "help": "TOU slot 5 target voltage"},
    {"name": "Time of Use Voltage 6", "group": "tou", "rule": 1, "scale": 0.01, "registers": [0x010B], "uom": "V", "help": "TOU slot 6 target voltage"},
    {"name": "Time of Use SOC 1",     "group": "tou", "rule": 1, "scale": 1,    "registers": [0x010C], "uom": "%", "help": "TOU slot 1 target SOC"},
    {"name": "Time of Use SOC 2",     "group": "tou", "rule": 1, "scale": 1,    "registers": [0x010D], "uom": "%", "help": "TOU slot 2 target SOC"},
    {"name": "Time of Use SOC 3",     "group": "tou", "rule": 1, "scale": 1,    "registers": [0x010E], "uom": "%", "help": "TOU slot 3 target SOC"},
    {"name": "Time of Use SOC 4",     "group": "tou", "rule": 1, "scale": 1,    "registers": [0x010F], "uom": "%", "help": "TOU slot 4 target SOC"},
    {"name": "Time of Use SOC 5",     "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0110], "uom": "%", "help": "TOU slot 5 target SOC"},
    {"name": "Time of Use SOC 6",     "group": "tou", "rule": 1, "scale": 1,    "registers": [0x0111], "uom": "%", "help": "TOU slot 6 target SOC"},
    {"name": "Time of Use Enable 1",  "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x0112], "uom": "",  "help": "TOU slot 1 grid charge enabled"},
    {"name": "Time of Use Enable 2",  "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x0113], "uom": "",  "help": "TOU slot 2 grid charge enabled"},
    {"name": "Time of Use Enable 3",  "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x0114], "uom": "",  "help": "TOU slot 3 grid charge enabled"},
    {"name": "Time of Use Enable 4",  "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x0115], "uom": "",  "help": "TOU slot 4 grid charge enabled"},
    {"name": "Time of Use Enable 5",  "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x0116], "uom": "",  "help": "TOU slot 5 grid charge enabled"},
    {"name": "Time of Use Enable 6",  "group": "tou", "rule": 1, "scale": 1,    "mask": 1, "registers": [0x0117], "uom": "",  "help": "TOU slot 6 grid charge enabled"},
]

# ── Inverter & Battery Settings (Hardware-Verified) ────────────────────────────
PARAMETERS += [
    {"name": "AC Backup Power Limit",        "group": "settings", "rule": 1, "scale": 1,    "registers": [0x001A], "uom": "W",  "help": "AC backup output power limit"},
    {"name": "Import Power Limit",           "group": "settings", "rule": 1, "scale": 1,    "registers": [0x0024], "uom": "W",  "help": "AC grid import power limit"},
    {"name": "AC Output Power Limit",        "group": "settings", "rule": 1, "scale": 1,    "registers": [0x0032], "uom": "W",  "help": "AC output power limit"},
    {"name": "Max Solar Power",              "group": "settings", "rule": 1, "scale": 1,    "registers": [0x0035], "uom": "W",  "help": "Configured maximum solar PV power limit"},
    {"name": "CT Ratio",                     "group": "settings", "rule": 1, "scale": 1,    "registers": [0x005E], "uom": "",   "help": "External CT sensor ratio (e.g. 2000 for 2000:1)"},
    {"name": "Battery Control Mode",         "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00C8], "uom": "",   "help": "Battery control mode (0=Lead-Acid, 1=Lithium)"},
    {"name": "Battery Equalization Voltage", "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00C9], "uom": "V",  "help": "Configured equalization charge voltage"},
    {"name": "Battery Absorption Voltage",   "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00CA], "uom": "V",  "help": "Configured absorption charge voltage"},
    {"name": "Battery Float Voltage",        "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00CB], "uom": "V",  "help": "Configured float charge voltage"},
    {"name": "Battery Capacity Ah",          "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00CC], "uom": "Ah", "help": "Configured battery bank capacity"},
    {"name": "Battery Empty Voltage",        "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00CD], "uom": "V",  "help": "Configured battery empty voltage"},
    {"name": "Zero Export Power",            "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00CE], "uom": "W",  "help": "Zero-export grid import buffer"},
    {"name": "Max Battery Charge Current",   "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00D2], "uom": "A",  "help": "Maximum battery charge current limit"},
    {"name": "Max Battery Discharge Current","group": "settings", "rule": 1, "scale": 1,    "registers": [0x00D3], "uom": "A",  "help": "Maximum battery discharge current limit"},
    {"name": "Battery Shutdown SOC",         "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00D9], "uom": "%",  "help": "Battery off-grid shutdown SOC threshold"},
    {"name": "Battery Restart SOC",          "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00DA], "uom": "%",  "help": "Battery off-grid restart SOC threshold"},
    {"name": "Battery Low SOC",              "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00DB], "uom": "%",  "help": "Battery low-SOC warning threshold"},
    {"name": "Battery Shutdown Voltage",     "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00DC], "uom": "V",  "help": "Battery shutdown voltage threshold"},
    {"name": "Battery Restart Voltage",      "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00DD], "uom": "V",  "help": "Battery restart voltage threshold"},
    {"name": "Battery Low Voltage",          "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00DE], "uom": "V",  "help": "Battery low-voltage warning threshold"},
    {"name": "Gen Charge Start Voltage",     "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00E1], "uom": "V",  "help": "Generator charge start voltage"},
    {"name": "Gen Charge Start SOC",         "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00E2], "uom": "%",  "help": "Generator charge start SOC"},
    {"name": "Gen Charge Current",           "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00E3], "uom": "A",  "help": "Generator battery charge current"},
    {"name": "Grid Charge Start Voltage",    "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00E4], "uom": "V",  "help": "Grid charge start voltage"},
    {"name": "Grid Charge Start SOC",        "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00E5], "uom": "%",  "help": "Grid charge start SOC"},
    {"name": "Grid Charge Current",          "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00E6], "uom": "A",  "help": "Grid battery charge current"},
    {"name": "Gen Charge Enable",            "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00E7], "uom": "",   "help": "Generator charge master enable (0=off, 1=on)"},
    {"name": "Grid Charge Enable",           "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00E8], "uom": "",   "help": "Grid charge master enable (0=off, 1=on)"},
    {"name": "SmartLoad Off Voltage",        "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00EC], "uom": "V",  "help": "SmartLoad OFF battery voltage"},
    {"name": "SmartLoad Off SOC",            "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00ED], "uom": "%",  "help": "SmartLoad OFF / Gen charge stop SOC"},
    {"name": "SmartLoad On Voltage",         "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x00EE], "uom": "V",  "help": "SmartLoad ON battery voltage"},
    {"name": "SmartLoad On SOC",             "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00EF], "uom": "%",  "help": "SmartLoad ON SOC"},
    {"name": "Energy Pattern",               "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00F3], "uom": "",   "help": "Energy pattern (0=Batt First, 1=Load First)"},
    {"name": "Work Mode Code",               "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00F4], "uom": "",   "help": "Work mode (0=Selling First, 1=Zero Export To Load, 2=Zero Export To CT)"},
    {"name": "Max Sell Power",               "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00F5], "uom": "W",  "help": "Maximum grid export/sell power"},
    {"name": "Solar Sell Enable",            "group": "settings", "rule": 1, "scale": 1,    "registers": [0x00F7], "uom": "",   "help": "Solar sell to grid enable (0=off, 1=on)"},
    {"name": "Grid Reconnect Time",          "group": "settings", "rule": 1, "scale": 1,    "registers": [0x011A], "uom": "s",  "help": "Grid reconnection delay"},
    {"name": "Grid High Voltage Limit",      "group": "settings", "rule": 1, "scale": 0.1,  "registers": [0x011F], "uom": "V",  "help": "Grid over-voltage protection limit"},
    {"name": "Grid Low Voltage Limit",       "group": "settings", "rule": 1, "scale": 0.1,  "registers": [0x0120], "uom": "V",  "help": "Grid under-voltage protection limit"},
    {"name": "Grid High Frequency Limit",    "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x0121], "uom": "Hz", "help": "Grid over-frequency protection limit"},
    {"name": "Grid Low Frequency Limit",     "group": "settings", "rule": 1, "scale": 0.01, "registers": [0x0122], "uom": "Hz", "help": "Grid under-frequency protection limit"},
    {"name": "Grid Peak Shaving Power",      "group": "settings", "rule": 1, "scale": 1,    "registers": [0x0124], "uom": "W",  "help": "Grid peak shaving threshold"},
    {"name": "Battery Feature Flags",        "group": "settings", "rule": 1, "scale": 1,    "registers": [0x0146], "uom": "",   "help": "Advanced battery feature bitmask (0x0146, incl. Disable Float Charge)"},
]
