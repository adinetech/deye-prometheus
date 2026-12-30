# Deye Inverter Prometheus Exporter & Local Modbus Controller

A lightweight **Prometheus metrics exporter + safe local Modbus controller** for Deye hybrid solar inverters using the Solarman V5 local protocol — no cloud, no SolarmanPV account required.

> **Tested & hardware-verified on: Deye SUN-3K-SG04LP1-24-EU-SM1 Hybrid Inverter**  
> **Protocol:** Solarman V5 over local TCP (port `8899`), Modbus FC03 (read) + FC16 (write)  
> Backwards-compatible: all original `deye_*` Prometheus metric names and `:9105/metrics` endpoint are preserved unchanged.

---

## Features

- **130+ Prometheus metrics** — Solar, Battery, **Live BMS (CAN/RS485)**, Grid, Load, Inverter, Alert + per-word Faults, Live Status Codes, full Time-of-Use (times, powers, voltages, SOCs, enables), and all inverter/battery/grid protection settings
- **Safe Modbus Write Support (CLI + optional HTTP API)** — allow-listed parameters with strict min/max bounds, automatic **read-modify-write** on bitmask registers, `--dry-run`, and immediate post-write read-back verification
- **Thread-safe Solarman client** — shared lock + retry-with-backoff so polling and writes never collide on the Wi-Fi logger
- **Zero cloud dependency & zero extra packages** — uses only `pysolarmanv5`, `prometheus_client`, and `python-dotenv`

---

## Project Structure

```text
deye-prometheus/
├── .env.example        # Copy to .env and fill in inverter IP/serial
├── main.py             # CLI entry point (--exporter, --tou, --get, --set)
├── config.py           # Loads settings from .env
├── decoders.py         # Register decode helpers (s16, s32, u32, ASCII, RTC)
├── parameters.py       # All 130+ Prometheus metric definitions
├── inverter.py         # Thread-safe PySolarmanV5 read/write client w/ retries
├── controller.py       # Allow-listed safe Modbus write controller + bounds
├── exporter.py         # HTTP server (:9105/metrics, /health, /api/state, /api/write)
├── requirements.txt
├── grafana/
│   └── dashboard.json  # Importable Grafana dashboard
└── HA/
    └── deye_hybrid.yaml
```

---

## Quick Start

```bash
cp .env.example .env
# Edit .env with your Solarman logger IP & serial
/opt/deye-env/bin/pip install -r requirements.txt
```

### Read & Monitor

```bash
# Print full live snapshot (with serial, RTC, BMS, settings)
python main.py

# Print live 6-slot Time-of-Use schedule
python main.py --tou

# Run Prometheus exporter + JSON API on :9105
python main.py --exporter
```

### Safe Modbus Writes (CLI)

```bash
# See all allow-listed writable keys and safe bounds
python main.py --list-writable

# Read specific settings (or 'all')
python main.py --get grid_charge_current tou_soc_4

# Dry-run preview (validates & reads current register without writing)
python main.py --set tou_soc_4=80 grid_charge_current=50 --dry-run

# Apply & verify via Modbus FC16 (accepts HH:MM or HHMM for TOU times)
python main.py --set tou_time_4=16:30 tou_soc_4=70 tou_grid_charge_4=1
```

### HTTP Endpoints (on `EXPORTER_PORT`, default `9105`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/metrics` | Prometheus metrics (100% compatible with existing Prometheus/Grafana) |
| `GET` | `/health` | Exporter health, last poll age, and metric count |
| `GET` | `/api/state` | Live JSON snapshot (serial, RTC, formatted TOU table, all metrics) |
| `GET` | `/api/writable` | JSON schema of all allow-listed writable keys & bounds |
| `POST` | `/api/write` | Safe remote write (disabled unless `WRITE_API_TOKEN` is set in `.env`) |

Example remote write (when `WRITE_API_TOKEN` is configured in `.env`):

```bash
curl -X POST http://192.168.0.8:9105/api/write \
  -H "Content-Type: application/json" \
  -H "X-API-Token: YOUR_TOKEN" \
  -d '{"updates": {"tou_soc_4": 80}, "dry_run": false}'
```

---

## Exposed Metric Groups (130+ Gauges)

| Group | Examples |
| :--- | :--- |
| **Solar** | `deye_pv1_power`, `deye_pv1_voltage`, `deye_pv1_current`, `deye_daily_production`, `deye_total_production` |
| **Battery** | `deye_battery_soc`, `deye_battery_voltage`, `deye_battery_power`, `deye_battery_soh`, `deye_daily_battery_charge` |
| **BMS (Live)** | `deye_bms_soc`, `deye_bms_voltage`, `deye_bms_current`, `deye_bms_temperature`, `deye_bms_charge_current_limit`, `deye_bms_discharge_current_limit`, `deye_bms_charge_voltage` |
| **Grid** | `deye_total_grid_power`, `deye_grid_voltage_l1`, `deye_daily_energy_bought`, `deye_total_energy_bought` |
| **Load** | `deye_total_load_power`, `deye_load_apparent_power`, `deye_load_voltage`, `deye_daily_load_consumption` |
| **Inverter** | `deye_total_power`, `deye_dc_temperature`, `deye_ac_temperature`, `deye_grid_frequency`, `deye_rated_power`, `deye_control_board_version` |
| **Status & Alerts** | `deye_alert`, `deye_fault_word_1..6`, `deye_grid_connected_status`, `deye_battery_status_code`, `deye_running_status_code`, `deye_smartload_enable_status`, `deye_gen_connected_status` |
| **Time of Use** | `deye_time_of_use`, `deye_time_of_use_time_1..6`, `deye_time_of_use_power_1..6`, `deye_time_of_use_voltage_1..6`, `deye_time_of_use_soc_1..6`, `deye_time_of_use_enable_1..6` |
| **Settings** | `deye_max_solar_power`, `deye_grid_charge_current`, `deye_grid_charge_enable`, `deye_zero_export_power`, `deye_energy_pattern`, `deye_work_mode_code`, `deye_battery_shutdown_soc`, `deye_battery_restart_soc`, `deye_battery_low_soc`, `deye_grid_high_voltage_limit`, `deye_grid_low_voltage_limit` |
| **Exporter Health** | `deye_exporter_poll_success`, `deye_exporter_last_poll_timestamp` |

---

## Credits & License

Register definitions adapted from **[StephanJoubert/home_assistant_solarman](https://github.com/StephanJoubert/home_assistant_solarman)** (Apache-2.0) and verified against live Deye SUN-3K-SG04LP1-24 registers.  
Solarman V5 protocol client: **[jmccrohan/pysolarmanv5](https://github.com/jmccrohan/pysolarmanv5)**.  
License: MIT.
