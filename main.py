#!/usr/bin/env python3
"""
main.py — Entry point for the Deye inverter Prometheus exporter & Modbus controller.

Usage:
    python main.py                                    # Print full live register snapshot
    python main.py --exporter                         # Start Prometheus (:9105/metrics) + JSON API
    python main.py --tou                              # Print live 6-slot Time-of-Use table
    python main.py --list-writable                    # List all allow-listed writable parameters
    python main.py --get <key> [<key> ...] | all      # Read live value(s) of writable parameters
    python main.py --set <key>=<val> [...] [--dry-run]# Safely write & verify register(s) via FC16
"""
import argparse
import sys

from controller import WRITABLE_PARAMS
from exporter import DeyeExporter


def _print_tou(exporter: DeyeExporter) -> None:
    tou = exporter.controller.get_tou_schedule()
    state = "ON" if tou["enabled"] else "OFF"
    print(f"\n─── TIME OF USE (Master: {state}, raw=0x{tou['master_raw']:04X}) ──────────────────────")
    print(f"  {'Slot':<4}  {'Window':<13}  {'Power':>6}  {'SOC':>4}  {'Volt':>6}  {'Grid':<4}  {'Gen':<4}")
    print("  " + "-" * 56)
    for s in tou["slots"]:
        window = f"{s['start']}->{s['end']}"
        grid = "ON" if s["grid_charge"] else "OFF"
        gen = "ON" if s["gen_charge"] else "OFF"
        print(
            f"  {s['slot']:<4}  {window:<13}  {s['power_w']:>5}W  {s['soc_pct']:>3}%  "
            f"{s['voltage_v']:>5.2f}V  {grid:<4}  {gen:<4}"
        )
    print()


def _print_writable() -> None:
    print(f"\nAllow-listed writable parameters ({len(WRITABLE_PARAMS)} total):\n")
    print(f"  {'Key':<32} {'Reg':<8} {'Range':<14} {'Unit':<5} Description")
    print("  " + "-" * 96)
    for key, spec in WRITABLE_PARAMS.items():
        rng = f"{spec['min']}..{spec['max']}"
        print(f"  {key:<32} 0x{spec['register']:04X}   {rng:<14} {spec['uom']:<5} {spec['help']}")
    print()


def _cmd_get(exporter: DeyeExporter, keys: list[str]) -> int:
    if len(keys) == 1 and keys[0].lower() == "all":
        vals = exporter.controller.get_all()
        for key, val in vals.items():
            uom = WRITABLE_PARAMS[key]["uom"]
            print(f"  {key:<32} = {val} {uom}".rstrip())
        return 0

    for key in keys:
        if key not in WRITABLE_PARAMS:
            print(f"Error: unknown writable key {key!r} (run --list-writable)", file=sys.stderr)
            return 2
        res = exporter.controller.get(key)
        print(f"  {res['key']:<32} ({res['register']}) = {res['value']} {res['uom']}".rstrip())
    return 0


def _cmd_set(exporter: DeyeExporter, pairs: list[str], dry_run: bool) -> int:
    updates = {}
    for item in pairs:
        if "=" not in item:
            print(f"Error: expected KEY=VALUE, got {item!r}", file=sys.stderr)
            return 2
        key, val = item.split("=", 1)
        updates[key.strip()] = val.strip()

    try:
        results = exporter.controller.set_many(updates, dry_run=dry_run)
    except (KeyError, ValueError) as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 2

    tag = "[DRY-RUN] " if dry_run else ""
    all_ok = True
    for r in results:
        status = "OK" if r["verified"] else "MISMATCH"
        if not r["verified"]:
            all_ok = False
        uom = f" {r['uom']}" if r["uom"] else ""
        print(
            f"{tag}{r['key']} ({r['register']}): {r['before']}{uom} -> {r['after']}{uom} "
            f"(requested {r['requested']}{uom}) [{status}]"
        )
    return 0 if all_ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Deye Inverter Prometheus Exporter & Modbus Controller")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--exporter", action="store_true", help="Run Prometheus metrics + JSON API server")
    group.add_argument("--tou", action="store_true", help="Print live 6-slot Time-of-Use schedule")
    group.add_argument("--list-writable", action="store_true", help="List all writable Modbus keys & bounds")
    group.add_argument("--get", nargs="+", metavar="KEY", help="Read writable key(s) or 'all'")
    group.add_argument("--set", nargs="+", metavar="KEY=VAL", help="Write one or more KEY=VAL settings via FC16")
    parser.add_argument("--dry-run", action="store_true", help="With --set: validate & preview without writing")

    args = parser.parse_args()

    if args.list_writable:
        _print_writable()
        return 0

    exporter = DeyeExporter()

    if args.exporter:
        exporter.setup_metrics()
        exporter.run()
        return 0
    if args.tou:
        _print_tou(exporter)
        return 0
    if args.get:
        return _cmd_get(exporter, args.get)
    if args.set:
        return _cmd_set(exporter, args.set, dry_run=args.dry_run)

    exporter.print_once()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
