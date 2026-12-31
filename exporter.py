"""
exporter.py — Prometheus metrics exporter + JSON state & safe write HTTP API on :9105.

Endpoints served on EXPORTER_PORT (default 9105):
  GET  /metrics       — Prometheus exposition format (100% backwards compatible)
  GET  /health        — JSON health & last poll age
  GET  /api/state     — JSON snapshot of latest metrics, serial/RTC, and TOU schedule
  GET  /api/writable  — JSON schema of allow-listed writable parameters & bounds
  POST /api/write     — Token-authenticated safe Modbus write (requires WRITE_API_TOKEN)
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import re
import threading
import time
from urllib.parse import urlparse

from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest

from config import EXPORTER_PORT, POLL_INTERVAL, WRITE_API_TOKEN
from controller import DeyeController, WRITABLE_PARAMS
from decoders import decode, decode_ascii, decode_rtc
from inverter import InverterClient
from parameters import PARAMETERS


def _sanitize(name: str) -> str:
    """Convert a human-readable parameter name to a valid Prometheus metric name."""
    name = name.lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    return "deye_" + name


class DeyeExporter:
    """Sets up and runs the Prometheus metrics exporter and optional HTTP control API."""

    def __init__(self):
        self.client = InverterClient()
        self.controller = DeyeController(self.client)
        self.gauges: dict[str, Gauge] = {}
        self._poll_success_gauge: Gauge | None = None
        self._last_poll_ts_gauge: Gauge | None = None

        self._state_lock = threading.Lock()
        self._last_regs: dict[int, int] = {}
        self._last_values: dict[str, float] = {}
        self._last_poll_ts: float = 0.0
        self._last_error: str | None = None

    def setup_metrics(self) -> None:
        """Register all numeric parameters as Prometheus Gauge metrics."""
        for p in PARAMETERS:
            if p.get("isstr", False) or p.get("rule", 1) == 5:
                continue
            metric_name = _sanitize(p["name"])
            uom = p.get("uom", "")
            description = p.get("help", p["name"])
            if uom:
                description += f" [{uom}]"
            self.gauges[p["name"]] = Gauge(metric_name, description)

        self._poll_success_gauge = Gauge(
            "deye_exporter_poll_success",
            "1 if the most recent inverter poll succeeded, else 0",
        )
        self._last_poll_ts_gauge = Gauge(
            "deye_exporter_last_poll_timestamp",
            "Unix timestamp of the last successful inverter poll [s]",
        )

    def collect(self) -> dict[int, int]:
        """Poll the inverter, update all gauges, and cache the latest snapshot."""
        try:
            regs = self.client.read_all()
        except Exception as exc:
            with self._state_lock:
                self._last_error = str(exc)
            if self._poll_success_gauge is not None:
                self._poll_success_gauge.set(0)
            raise

        values: dict[str, float] = {}
        for p in PARAMETERS:
            value = decode(p, regs)
            if value is None:
                continue
            metric_name = _sanitize(p["name"])
            values[metric_name] = value
            gauge = self.gauges.get(p["name"])
            if gauge is not None:
                gauge.set(value)

        now = time.time()
        with self._state_lock:
            self._last_regs = regs
            self._last_values = values
            self._last_poll_ts = now
            self._last_error = None

        if self._poll_success_gauge is not None:
            self._poll_success_gauge.set(1)
        if self._last_poll_ts_gauge is not None:
            self._last_poll_ts_gauge.set(now)

        return regs

    def _build_state_payload(self) -> dict:
        with self._state_lock:
            regs = dict(self._last_regs)
            values = dict(self._last_values)
            ts = self._last_poll_ts
            err = self._last_error

        return {
            "ok": err is None and ts > 0,
            "last_poll_ts": ts,
            "last_poll_age_s": round(time.time() - ts, 1) if ts > 0 else None,
            "last_error": err,
            "inverter_serial": decode_ascii(regs, [0x0003, 0x0004, 0x0005, 0x0006, 0x0007]) if regs else None,
            "inverter_rtc": decode_rtc(regs) if regs else None,
            "tou": self.controller.get_tou_schedule(regs) if regs else None,
            "metrics": values,
        }

    def _make_handler(self):
        exporter = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                # Keep systemd journal quiet on normal Prometheus scrapes
                pass

            def _send_json(self, status: int, payload: dict) -> None:
                body = json.dumps(payload, indent=2).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _check_write_auth(self) -> tuple[bool, int, str]:
                if not WRITE_API_TOKEN:
                    return False, 403, "Remote write API disabled (set WRITE_API_TOKEN in .env to enable)"
                token = self.headers.get("X-API-Token", "").strip()
                if not token:
                    auth = self.headers.get("Authorization", "").strip()
                    if auth.lower().startswith("bearer "):
                        token = auth[7:].strip()
                if not token or not hmac.compare_digest(token, WRITE_API_TOKEN):
                    return False, 401, "Invalid or missing API token"
                return True, 200, ""

            def do_GET(self) -> None:
                path = urlparse(self.path).path
                if path in ("/metrics", "/"):
                    with exporter._state_lock:
                        ready = exporter._last_poll_ts > 0
                    if not ready:
                        body = b"# Waiting for initial inverter poll\n"
                        self.send_response(503)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    body = generate_latest()
                    self.send_response(200)
                    self.send_header("Content-Type", CONTENT_TYPE_LATEST)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                elif path == "/health":
                    with exporter._state_lock:
                        ts = exporter._last_poll_ts
                        err = exporter._last_error
                    ok = err is None and ts > 0
                    self._send_json(200 if ok else 503, {
                        "ok": ok,
                        "last_poll_ts": ts,
                        "last_poll_age_s": round(time.time() - ts, 1) if ts > 0 else None,
                        "last_error": err,
                        "metrics_count": len(exporter.gauges),
                        "write_api_enabled": bool(WRITE_API_TOKEN),
                    })
                elif path == "/api/state":
                    self._send_json(200, exporter._build_state_payload())
                elif path == "/api/writable":
                    schema = {
                        k: {
                            "register": f"0x{v['register']:04X}",
                            "kind": v["kind"],
                            "min": v["min"],
                            "max": v["max"],
                            "uom": v["uom"],
                            "help": v["help"],
                        }
                        for k, v in WRITABLE_PARAMS.items()
                    }
                    self._send_json(200, {
                        "write_api_enabled": bool(WRITE_API_TOKEN),
                        "parameters": schema,
                    })
                else:
                    self._send_json(404, {"error": f"Not found: {path}"})

            def do_POST(self) -> None:
                path = urlparse(self.path).path
                if path != "/api/write":
                    self._send_json(404, {"error": f"Not found: {path}"})
                    return

                ok, code, msg = self._check_write_auth()
                if not ok:
                    self._send_json(code, {"error": msg})
                    return

                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length <= 0 or length > 65536:
                        raise ValueError("Invalid Content-Length")
                    body = json.loads(self.rfile.read(length).decode("utf-8"))
                    if not isinstance(body, dict):
                        raise ValueError("JSON body must be an object")
                    updates = body.get("updates")
                    if not isinstance(updates, dict) or not updates:
                        raise ValueError("'updates' must be a non-empty object of {param: value}")
                    dry_run = bool(body.get("dry_run", False))
                except Exception as exc:
                    self._send_json(400, {"error": f"Bad request: {exc}"})
                    return

                try:
                    results = exporter.controller.set_many(updates, dry_run=dry_run)
                    if not dry_run:
                        # Refresh Prometheus gauges asynchronously so HTTP response isn't delayed by a full poll
                        def _bg_refresh():
                            try:
                                exporter.collect()
                            except Exception as poll_exc:
                                print(f"[deye-exporter] Post-write refresh warning: {poll_exc}")
                        threading.Thread(target=_bg_refresh, daemon=True).start()
                    self._send_json(200, {
                        "ok": all(r["verified"] for r in results),
                        "dry_run": dry_run,
                        "results": results,
                    })
                except (KeyError, ValueError) as exc:
                    self._send_json(400, {"error": str(exc)})
                except Exception as exc:
                    self._send_json(502, {"error": f"Inverter write error: {exc}"})

        return Handler

    def run(self) -> None:
        """Start the HTTP server immediately (/metrics returns 503 until first poll) and run the poll loop."""
        server = ThreadingHTTPServer(("0.0.0.0", EXPORTER_PORT), self._make_handler())
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        write_state = "ENABLED (token set)" if WRITE_API_TOKEN else "DISABLED (set WRITE_API_TOKEN to enable)"
        print(f"[deye-exporter] Prometheus metrics running on :{EXPORTER_PORT}/metrics")
        print(f"[deye-exporter] JSON state API on :{EXPORTER_PORT}/api/state | Write API: {write_state}")
        print(f"[deye-exporter] Exposing {len(self.gauges)} inverter gauges — polling every {POLL_INTERVAL}s\n")

        while True:
            try:
                self.collect()
            except Exception as exc:
                print(f"[deye-exporter] Poll error: {exc}")
            time.sleep(POLL_INTERVAL)

    def print_once(self) -> None:
        """Debug mode: read registers once and print all values to stdout."""
        regs = self.client.read_all()
        serial = decode_ascii(regs, [0x0003, 0x0004, 0x0005, 0x0006, 0x0007])
        rtc = decode_rtc(regs)
        print("\n─── DEYE INVERTER SNAPSHOT ─────────────────────────────────────")
        if serial or rtc:
            print(f"  Serial: {serial or '?'}  |  Inverter RTC: {rtc or '?'}")
        current_group = None
        for p in PARAMETERS:
            if p.get("group") != current_group:
                current_group = p.get("group", "")
                print(f"\n  [{current_group.upper()}]")
            value = decode(p, regs)
            uom = p.get("uom", "")
            if value is None:
                print(f"    {p['name']:35} (string/unsupported)")
            else:
                print(f"    {p['name']:35} {value:>12.3f}  {uom}")
        print("\n────────────────────────────────────────────────────────────────\n")
