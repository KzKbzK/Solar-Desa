"""Periodic collector script to read INA219 (or mock), drive LCD/LED, and send telemetry."""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import httpx

from backend.app.config import settings
from backend.services.hardware import SolarHardwareManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] solar_monitor: %(message)s",
)
logger = logging.getLogger(__name__)


def build_backend_url() -> str:
    if settings.backend_url:
        return settings.backend_url.rstrip("/")
    return f"http://{settings.host}:{settings.port}"


def run_monitor(interval_seconds: float | None = None, once: bool = False) -> None:
    interval = interval_seconds if interval_seconds is not None else settings.poll_interval_seconds
    endpoint = f"{build_backend_url()}/api/telemetry"
    hw = SolarHardwareManager(settings)

    logger.info(
        "Memulai collector solar_monitor (mock=%s, interval=%.1fs, target=%s)",
        hw.mock_mode,
        interval,
        endpoint,
    )

    try:
        with httpx.Client(timeout=10.0) as client:
            while True:
                reading = hw.read_ina219()
                payload = {
                    "voltage_v": reading.voltage_v,
                    "current_a": reading.current_a,
                    "power_w": reading.power_w,
                    "battery_pct": reading.battery_pct,
                    "remaining_wh": reading.remaining_wh,
                    "source": reading.source,
                    "notes": "Dikirim oleh backend/data/solar_monitor.py",
                }
                try:
                    response = client.post(endpoint, json=payload)
                    if response.is_success:
                        logger.info(
                            "Terkirim: %.2fV %.3fA %.2fW (%.1f%%) G=%s R=%s",
                            reading.voltage_v,
                            reading.current_a,
                            reading.power_w,
                            reading.battery_pct,
                            reading.led_green,
                            reading.led_red,
                        )
                    else:
                        logger.warning(
                            "Server mengembalikan HTTP %s: %s",
                            response.status_code,
                            response.text,
                        )
                except httpx.RequestError as exc:
                    logger.error("Gagal mengirim ke %s: %s", endpoint, exc)

                if once:
                    break
                time.sleep(max(1.0, interval))
    except KeyboardInterrupt:
        logger.info("Collector dihentikan oleh pengguna.")
    finally:
        hw.cleanup()


if __name__ == "__main__":
    run_once = "--once" in sys.argv
    run_monitor(once=run_once)
