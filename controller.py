"""
controller.py — Safe, allow-listed Modbus write controller for Deye SUN-3K-SG04LP1-24.

Safety guarantees:
  - Strict allow-list of hardware-verified writable registers with hard min/max bounds.
  - Bitmask registers (TOU master 0x00F8, TOU slot flags 0x0112..0x0117) always use
    read-modify-write so unrelated firmware bits (such as bit 2 on 0x0112..0x0117) are
    never clobbered.
  - Always uses Modbus FC16 (write_multiple_holding_registers) and reads back the
    register immediately after writing to verify acceptance.
  - Supports dry_run=True to preview exact raw & decoded transitions without touching
    the inverter.
"""
from typing import Any

from inverter import InverterClient


# ── Allow-listed Writable Parameters (Hardware-Verified on SUN-3K-SG04LP1-24) ─
# Fields:
#   register : Modbus holding register address (int)
#   min, max : Inclusive decoded bounds
#   scale    : Raw -> decoded multiplier (default 1)
#   mask     : Optional bitmask for read-modify-write
#   shift    : Optional bit shift for bitmask fields (default 0)
#   kind     : "int" | "bool" | "float" | "hhmm"
#   uom      : Unit of measurement
#   help     : Human-readable description
WRITABLE_PARAMS: dict[str, dict[str, Any]] = {
    # ── Time of Use Master & 6 Slots ───────────────────────────────────────────
    "tou_enable": {
        "register": 0x00F8, "mask": 0x0001, "shift": 0, "kind": "bool",
        "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": "Time-of-Use master enable (0=OFF, 1=ON; preserves weekday bits)",
    },
    # ── Grid & Gen Charging ────────────────────────────────────────────────────
    "grid_charge_enable": {
        "register": 0x00E8, "kind": "bool", "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": "Grid charge master switch (Batt Set2, 0=OFF, 1=ON)",
    },
    "grid_charge_current": {
        "register": 0x00E6, "kind": "int", "min": 0, "max": 140, "scale": 1, "uom": "A",
        "help": "Grid battery charge current (Batt Set2, 0-140A)",
    },
    "grid_charge_start_soc": {
        "register": 0x00E5, "kind": "int", "min": 5, "max": 100, "scale": 1, "uom": "%",
        "help": "Grid charge start SOC when TOU is off (5-100%)",
    },
    "gen_charge_enable": {
        "register": 0x00E7, "kind": "bool", "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": "Generator charge master switch (0=OFF, 1=ON)",
    },
    "gen_charge_current": {
        "register": 0x00E3, "kind": "int", "min": 0, "max": 140, "scale": 1, "uom": "A",
        "help": "Generator battery charge current (0-140A)",
    },
    "gen_charge_start_soc": {
        "register": 0x00E2, "kind": "int", "min": 5, "max": 100, "scale": 1, "uom": "%",
        "help": "Generator charge start SOC (5-100%)",
    },
    # ── Battery Limits & Cutoffs ───────────────────────────────────────────────
    "max_battery_charge_current": {
        "register": 0x00D2, "kind": "int", "min": 0, "max": 140, "scale": 1, "uom": "A",
        "help": "Max total battery charge current (0-140A)",
    },
    "max_battery_discharge_current": {
        "register": 0x00D3, "kind": "int", "min": 0, "max": 140, "scale": 1, "uom": "A",
        "help": "Max total battery discharge current (0-140A)",
    },
    "battery_shutdown_soc": {
        "register": 0x00D9, "kind": "int", "min": 0, "max": 50, "scale": 1, "uom": "%",
        "help": "Off-grid battery shutdown SOC (Batt Set3, 0-50%)",
    },
    "battery_restart_soc": {
        "register": 0x00DA, "kind": "int", "min": 5, "max": 80, "scale": 1, "uom": "%",
        "help": "Off-grid battery restart SOC (Batt Set3, 5-80%)",
    },
    "battery_low_soc": {
        "register": 0x00DB, "kind": "int", "min": 0, "max": 50, "scale": 1, "uom": "%",
        "help": "Low-battery warning SOC (Batt Set3, 0-50%)",
    },
    # ── Work Mode & Solar / Export Limits ──────────────────────────────────────
    "zero_export_power": {
        "register": 0x00CE, "kind": "int", "min": 0, "max": 500, "scale": 1, "uom": "W",
        "help": "Zero-export grid import buffer (Work Mode 1, 0-500W)",
    },
    "max_solar_power": {
        "register": 0x0035, "kind": "int", "min": 500, "max": 3900, "scale": 1, "uom": "W",
        "help": "Max solar PV power cap (Work Mode 1, 500-3900W)",
    },
    "max_sell_power": {
        "register": 0x00F5, "kind": "int", "min": 0, "max": 3300, "scale": 1, "uom": "W",
        "help": "Max grid export/sell power (Work Mode 1, 0-3300W)",
    },
    "energy_pattern": {
        "register": 0x00F3, "kind": "int", "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": "Energy pattern (0=Batt First, 1=Load First)",
    },
    "work_mode": {
        "register": 0x00F4, "kind": "int", "min": 0, "max": 2, "scale": 1, "uom": "",
        "help": "Work mode (0=Selling First, 1=Zero Export To Load, 2=Zero Export To CT)",
    },
    "solar_sell_enable": {
        "register": 0x00F7, "kind": "bool", "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": "Solar sell to grid enable (0=OFF, 1=ON)",
    },
}

# Add all 6 Time-of-Use slot controls dynamically
for _slot in range(1, 7):
    _idx = _slot - 1
    WRITABLE_PARAMS[f"tou_time_{_slot}"] = {
        "register": 0x00FA + _idx, "kind": "hhmm", "min": 0, "max": 2359, "scale": 1, "uom": "HHMM",
        "help": f"TOU slot {_slot} start time (HHMM or HH:MM, 24h)",
    }
    WRITABLE_PARAMS[f"tou_power_{_slot}"] = {
        "register": 0x0100 + _idx, "kind": "int", "min": 0, "max": 3600, "scale": 1, "uom": "W",
        "help": f"TOU slot {_slot} power limit (0-3600W)",
    }
    WRITABLE_PARAMS[f"tou_voltage_{_slot}"] = {
        "register": 0x0106 + _idx, "kind": "float", "min": 20.0, "max": 30.0, "scale": 0.01, "uom": "V",
        "help": f"TOU slot {_slot} target voltage (20.0-30.0V)",
    }
    WRITABLE_PARAMS[f"tou_soc_{_slot}"] = {
        "register": 0x010C + _idx, "kind": "int", "min": 10, "max": 100, "scale": 1, "uom": "%",
        "help": f"TOU slot {_slot} target SOC (10-100%)",
    }
    WRITABLE_PARAMS[f"tou_grid_charge_{_slot}"] = {
        "register": 0x0112 + _idx, "mask": 0x0001, "shift": 0, "kind": "bool",
        "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": f"TOU slot {_slot} grid charge enable (0=OFF, 1=ON; preserves other flags)",
    }
    WRITABLE_PARAMS[f"tou_gen_charge_{_slot}"] = {
        "register": 0x0112 + _idx, "mask": 0x0002, "shift": 1, "kind": "bool",
        "min": 0, "max": 1, "scale": 1, "uom": "",
        "help": f"TOU slot {_slot} generator charge enable (0=OFF, 1=ON; preserves other flags)",
    }


def _parse_hhmm(raw: Any) -> int:
    if isinstance(raw, str):
        s = raw.strip()
        if ":" in s:
            parts = s.split(":")
            if len(parts) != 2:
                raise ValueError(f"Invalid time format {raw!r}, expected HH:MM or HHMM")
            hh, mm = int(parts[0]), int(parts[1])
        else:
            val = int(s)
            hh, mm = divmod(val, 100)
    elif isinstance(raw, (int, float)) and not isinstance(raw, bool):
        val = int(raw)
        hh, mm = divmod(val, 100)
    else:
        raise ValueError(f"Invalid time value: {raw!r}")

    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        raise ValueError(f"Time out of range: {hh:02d}:{mm:02d} (must be 00:00..23:59)")
    return hh * 100 + mm


def _parse_bool(raw: Any) -> int:
    if isinstance(raw, bool):
        return 1 if raw else 0
    if isinstance(raw, (int, float)):
        v = int(raw)
        if v in (0, 1):
            return v
        raise ValueError(f"Boolean value must be 0/1, got {raw!r}")
    if isinstance(raw, str):
        s = raw.strip().lower()
        if s in ("1", "true", "on", "yes", "enable", "enabled"):
            return 1
        if s in ("0", "false", "off", "no", "disable", "disabled"):
            return 0
    raise ValueError(f"Invalid boolean value: {raw!r}")


def parse_and_validate(key: str, value: Any) -> tuple[float | int, int]:
    """
    Validate a writable key & user value.
    Returns (decoded_value, encoded_field_int).
    """
    if key not in WRITABLE_PARAMS:
        raise KeyError(f"Unknown or non-writable parameter: {key!r}")

    spec = WRITABLE_PARAMS[key]
    kind = spec["kind"]
    scale = spec.get("scale", 1)

    if kind == "bool":
        decoded: float | int = _parse_bool(value)
        encoded = int(decoded)
    elif kind == "hhmm":
        decoded = _parse_hhmm(value)
        encoded = int(decoded)
    elif kind == "int":
        if isinstance(value, bool):
            raise ValueError(f"{key} expects an integer, got bool")
        fval = float(value)
        if not fval.is_integer():
            raise ValueError(f"{key} expects an integer, got {value!r}")
        decoded = int(fval)
        encoded = int(round(decoded / scale))
    elif kind == "float":
        if isinstance(value, bool):
            raise ValueError(f"{key} expects a number, got bool")
        decoded = round(float(value), 4)
        encoded = int(round(decoded / scale))
    else:
        raise ValueError(f"Unsupported kind {kind!r} for {key}")

    if not (spec["min"] <= decoded <= spec["max"]):
        raise ValueError(
            f"{key}={decoded} out of safe bounds [{spec['min']}, {spec['max']}] {spec['uom']}".strip()
        )

    return decoded, encoded


def decode_writable_raw(key: str, raw: int) -> float | int:
    """Decode a raw u16 register value according to WRITABLE_PARAMS[key]."""
    spec = WRITABLE_PARAMS[key]
    val = raw
    mask = spec.get("mask")
    shift = spec.get("shift", 0)
    if mask is not None:
        val = (val & mask) >> shift
    scale = spec.get("scale", 1)
    if scale == 1:
        return int(val)
    return round(val * scale, 4)


def format_hhmm(val: int) -> str:
    hh, mm = divmod(int(val), 100)
    return f"{hh:02d}:{mm:02d}"


class DeyeController:
    """High-level safe read/write controller backed by a thread-safe InverterClient."""

    def __init__(self, client: InverterClient):
        self.client = client

    def get(self, key: str) -> dict[str, Any]:
        if key not in WRITABLE_PARAMS:
            raise KeyError(f"Unknown writable parameter: {key!r}")
        spec = WRITABLE_PARAMS[key]
        raw = self.client.read_registers(spec["register"], 1)[0]
        return {
            "key": key,
            "register": f"0x{spec['register']:04X}",
            "raw": raw,
            "value": decode_writable_raw(key, raw),
            "uom": spec["uom"],
        }

    def get_all(self, regs: dict[int, int] | None = None) -> dict[str, Any]:
        snapshot = regs if regs is not None else self.client.read_all()
        out: dict[str, Any] = {}
        for key, spec in WRITABLE_PARAMS.items():
            raw = snapshot.get(spec["register"], 0)
            out[key] = decode_writable_raw(key, raw)
        return out

    def get_tou_schedule(self, regs: dict[int, int] | None = None) -> dict[str, Any]:
        snapshot = regs if regs is not None else self.client.read_all()
        master = (snapshot.get(0x00F8, 0) & 0x0001) == 1
        times = [snapshot.get(0x00FA + i, 0) for i in range(6)]
        slots = []
        for i in range(6):
            start_t = times[i]
            end_t = times[i + 1] if i < 5 else times[0]
            flags = snapshot.get(0x0112 + i, 0)
            slots.append({
                "slot": i + 1,
                "start": format_hhmm(start_t),
                "end": format_hhmm(end_t),
                "start_raw": start_t,
                "power_w": snapshot.get(0x0100 + i, 0),
                "voltage_v": round(snapshot.get(0x0106 + i, 0) * 0.01, 2),
                "soc_pct": snapshot.get(0x010C + i, 0),
                "grid_charge": bool(flags & 0x0001),
                "gen_charge": bool(flags & 0x0002),
                "flags_raw": flags,
            })
        return {"enabled": master, "master_raw": snapshot.get(0x00F8, 0), "slots": slots}

    def set_many(self, updates: dict[str, Any], dry_run: bool = False) -> list[dict[str, Any]]:
        """
        Validate all updates up front, then apply each safely (with RMW for bitmasks)
        and verify by reading back from the inverter.
        """
        if not updates:
            raise ValueError("No updates provided")

        # Validate EVERY key/value before touching the inverter
        parsed: list[tuple[str, float | int, int]] = []
        for key, val in updates.items():
            decoded, encoded = parse_and_validate(key, val)
            parsed.append((key, decoded, encoded))

        results: list[dict[str, Any]] = []
        for key, decoded, encoded in parsed:
            spec = WRITABLE_PARAMS[key]
            reg = spec["register"]
            mask = spec.get("mask")
            shift = spec.get("shift", 0)

            raw_before = self.client.read_registers(reg, 1)[0]
            val_before = decode_writable_raw(key, raw_before)

            if mask is not None:
                raw_target = (raw_before & ~mask) | ((encoded << shift) & mask)
            else:
                raw_target = encoded

            if dry_run:
                results.append({
                    "key": key,
                    "register": f"0x{reg:04X}",
                    "before": val_before,
                    "requested": decoded,
                    "after": decoded,
                    "raw_before": raw_before,
                    "raw_target": raw_target,
                    "verified": True,
                    "dry_run": True,
                    "uom": spec["uom"],
                })
                continue

            raw_after = self.client.write_registers(reg, [raw_target])[0]
            val_after = decode_writable_raw(key, raw_after)
            results.append({
                "key": key,
                "register": f"0x{reg:04X}",
                "before": val_before,
                "requested": decoded,
                "after": val_after,
                "raw_before": raw_before,
                "raw_after": raw_after,
                "verified": (val_after == decoded),
                "dry_run": False,
                "uom": spec["uom"],
            })

        return results
