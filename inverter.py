"""
inverter.py — Thread-safe PySolarmanV5 client for reading and writing Deye holding registers.
"""
import threading
import time

from pysolarmanv5 import PySolarmanV5

from config import (
    INVERTER_IP,
    INVERTER_SERIAL,
    INVERTER_PORT,
    INVERTER_MB_SLAVE_ID,
    MODBUS_RETRIES,
    MODBUS_RETRY_DELAY,
)

# Register blocks to read (start, end) — covers live telemetry, settings, TOU, grid limits, and BMS (0x0138..0x013F)
REGISTER_BLOCKS = [
    (0x0003, 0x0070),
    (0x0096, 0x0148),
]

CHUNK_SIZE = 100  # max registers per Modbus request


class InverterClient:
    """
    Wraps PySolarmanV5 with:
      - a shared lock so concurrent polling & writes never collide on the Solarman V5 logger,
      - fresh TCP socket per operation (avoids stale sockets),
      - automatic retry with backoff on transient timeouts.
    """

    def __init__(self):
        self._lock = threading.Lock()

    def _connect(self) -> PySolarmanV5:
        return PySolarmanV5(
            INVERTER_IP,
            INVERTER_SERIAL,
            port=INVERTER_PORT,
            mb_slave_id=INVERTER_MB_SLAVE_ID,
            socket_timeout=8,
        )

    def _run_with_retry(self, fn):
        last_exc = None
        for attempt in range(1, max(1, MODBUS_RETRIES) + 1):
            with self._lock:
                inv = None
                try:
                    inv = self._connect()
                    return fn(inv)
                except Exception as exc:
                    last_exc = exc
                    if attempt < MODBUS_RETRIES:
                        time.sleep(MODBUS_RETRY_DELAY * attempt)
                finally:
                    if inv is not None:
                        try:
                            inv.disconnect()
                        except Exception:
                            pass
        raise last_exc  # type: ignore[misc]

    def read_all(self) -> dict[int, int]:
        """Read all configured register blocks and return a merged {addr: raw_u16} dict."""
        def _do(inv: PySolarmanV5) -> dict[int, int]:
            regs: dict[int, int] = {}
            for start, end in REGISTER_BLOCKS:
                length = end - start + 1
                for offset in range(start, start + length, CHUNK_SIZE):
                    size = min(CHUNK_SIZE, start + length - offset)
                    values = inv.read_holding_registers(offset, size)
                    for i, val in enumerate(values):
                        regs[offset + i] = val
            return regs

        return self._run_with_retry(_do)

    def read_registers(self, address: int, count: int = 1) -> list[int]:
        """Read `count` consecutive holding registers starting at `address`."""
        def _do(inv: PySolarmanV5) -> list[int]:
            return list(inv.read_holding_registers(address, count))

        return self._run_with_retry(_do)

    def write_registers(self, address: int, values: list[int]) -> list[int]:
        """
        Write one or more holding registers using Modbus FC16 (write_multiple_holding_registers),
        which Deye hybrid inverters require even for single-register writes.
        Returns the read-back values immediately after writing.
        """
        if not values:
            raise ValueError("values must be non-empty")
        for v in values:
            if not isinstance(v, int) or not (0 <= v <= 0xFFFF):
                raise ValueError(f"register value out of u16 range: {v!r}")

        def _do(inv: PySolarmanV5) -> list[int]:
            inv.write_multiple_holding_registers(address, values)
            time.sleep(0.3)
            return list(inv.read_holding_registers(address, len(values)))

        return self._run_with_retry(_do)
