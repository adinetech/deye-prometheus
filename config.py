"""
config.py — Load inverter, exporter, and optional write API settings from .env.
"""
import os
from dotenv import load_dotenv

load_dotenv()

INVERTER_IP          = os.getenv("INVERTER_IP", "192.168.0.6")
INVERTER_SERIAL      = int(os.getenv("INVERTER_SERIAL", "0"))
INVERTER_PORT        = int(os.getenv("INVERTER_PORT", "8899"))
INVERTER_MB_SLAVE_ID = int(os.getenv("INVERTER_MB_SLAVE_ID", "1"))
EXPORTER_PORT        = int(os.getenv("EXPORTER_PORT", "9105"))
POLL_INTERVAL        = int(os.getenv("POLL_INTERVAL", "5"))

# Retry settings for Solarman V5 transient socket timeouts
MODBUS_RETRIES       = int(os.getenv("MODBUS_RETRIES", "3"))
MODBUS_RETRY_DELAY   = float(os.getenv("MODBUS_RETRY_DELAY", "1.0"))

# Optional bearer/header token to enable POST /api/write on the exporter HTTP server.
# Left empty by default so remote writes stay disabled unless explicitly configured.
WRITE_API_TOKEN      = os.getenv("WRITE_API_TOKEN", "").strip()
