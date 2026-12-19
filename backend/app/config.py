"""Application configuration loaded from environment variables (.env)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
TEMPLATE_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"

load_dotenv(ENV_PATH)


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw.strip(), 0)


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw.strip())


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings derived from environment variables."""

    # Flask
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = _get_int("PORT", 8000)
    debug: bool = _get_bool("FLASK_DEBUG", False)
    secret_key: str = os.getenv("SECRET_KEY", "dev-insecure-secret-key")

    # MySQL credentials must come from environment variables.
    mysql_host: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    mysql_port: int = _get_int("MYSQL_PORT", 3306)
    mysql_user: str = os.getenv("MYSQL_USER", "")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "")
    mysql_database: str = os.getenv("MYSQL_DATABASE", "solar_iot_monitor")
    mysql_pool_size: int = _get_int("MYSQL_POOL_SIZE", 5)
    mysql_connect_timeout: int = _get_int("MYSQL_CONNECT_TIMEOUT", 5)

    # Hardware mode
    mock_hardware: bool = _get_bool("MOCK_HARDWARE", True)

    # INA219 sensor
    ina219_i2c_bus: int = _get_int("INA219_I2C_BUS", 1)
    ina219_i2c_address: int = _get_int("INA219_I2C_ADDRESS", 0x40)

    # LCD I2C
    lcd_i2c_bus: int = _get_int("LCD_I2C_BUS", 1)
    lcd_i2c_address: int = _get_int("LCD_I2C_ADDRESS", 0x27)
    lcd_cols: int = _get_int("LCD_COLS", 16)
    lcd_rows: int = _get_int("LCD_ROWS", 2)

    # LED GPIO pins (BCM numbering)
    led_green_pin: int = _get_int("LED_GREEN_PIN", 17)
    led_red_pin: int = _get_int("LED_RED_PIN", 27)

    # Default voltage curve for a 12V battery system.
    battery_empty_voltage: float = _get_float("BATTERY_EMPTY_VOLTAGE", 10.5)
    battery_full_voltage: float = _get_float("BATTERY_FULL_VOLTAGE", 12.6)
    battery_capacity_wh: float = _get_float("BATTERY_CAPACITY_WH", 120.0)

    # Worker / scripts
    poll_interval_seconds: float = _get_float("TELEMETRY_POLL_INTERVAL_SECONDS", 5.0)
    backend_url: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


def get_settings() -> Settings:
    return Settings()


settings = get_settings()
