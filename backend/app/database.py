"""MySQL connection pooling and repository helpers using mysql-connector-python."""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterator

from backend.app.config import Settings, settings

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    from mysql.connector import pooling
except ImportError:
    mysql = None  # type: ignore[assignment]
    MySQLError = Exception  # type: ignore[assignment,misc]
    pooling = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)


class DatabaseError(RuntimeError):
    """Raised when MySQL is unavailable or a database operation fails."""


def _serialize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Convert Decimal, datetime, bytes, and JSON text columns into JSON-safe values."""
    serialized: dict[str, Any] = {}
    for key, value in row.items():
        if isinstance(value, Decimal):
            serialized[key] = float(value)
        elif isinstance(value, datetime):
            serialized[key] = value.isoformat()
        elif isinstance(value, (bytes, bytearray)):
            serialized[key] = value.decode("utf-8")
        elif key in {"payload_json", "daily_usage_json"} and isinstance(value, str):
            try:
                serialized[key] = json.loads(value)
            except json.JSONDecodeError:
                serialized[key] = value
        else:
            serialized[key] = value
    return serialized


class MySQLDatabase:
    """Lazy pooled MySQL database accessor."""

    def __init__(self, config: Settings = settings) -> None:
        self._config = config
        self._pool: Any = None

    def _ensure_driver(self) -> None:
        if mysql is None or pooling is None:
            raise DatabaseError(
                "Driver mysql-connector-python belum terpasang. "
                "Jalankan: pip install -r backend/requirements.txt"
            )

    def _validate_config(self) -> None:
        if not self._config.mysql_user or not self._config.mysql_database:
            raise DatabaseError(
                "Konfigurasi MySQL belum lengkap. Periksa MYSQL_USER dan "
                "MYSQL_DATABASE pada file .env."
            )

    def _get_pool(self) -> Any:
        self._ensure_driver()
        self._validate_config()
        if self._pool is None:
            try:
                self._pool = pooling.MySQLConnectionPool(
                    pool_name="solar_iot_pool",
                    pool_size=max(1, self._config.mysql_pool_size),
                    pool_reset_session=True,
                    host=self._config.mysql_host,
                    port=self._config.mysql_port,
                    user=self._config.mysql_user,
                    password=self._config.mysql_password,
                    database=self._config.mysql_database,
                    connection_timeout=self._config.mysql_connect_timeout,
                    charset="utf8mb4",
                )
            except MySQLError as exc:
                logger.exception("Failed to initialize MySQL connection pool")
                raise DatabaseError(
                    f"Gagal terhubung ke MySQL ({self._config.mysql_host}:"
                    f"{self._config.mysql_port}/{self._config.mysql_database}): {exc}"
                ) from exc
        return self._pool

    @contextmanager
    def connection(self) -> Iterator[Any]:
        """Yield a pooled MySQL connection with automatic close and rollback."""
        conn = None
        try:
            conn = self._get_pool().get_connection()
            yield conn
        except DatabaseError:
            raise
        except MySQLError as exc:
            if conn is not None and conn.is_connected():
                try:
                    conn.rollback()
                except MySQLError:
                    pass
            logger.exception("MySQL operation failed")
            raise DatabaseError(f"Kesalahan database MySQL: {exc}") from exc
        finally:
            if conn is not None and conn.is_connected():
                conn.close()

    def ping(self) -> bool:
        """Verify database connectivity."""
        with self.connection() as conn:
            conn.ping(reconnect=True, attempts=1, delay=0)
            return True

    def insert_telemetry(
        self,
        *,
        voltage_v: float,
        current_a: float,
        power_w: float,
        battery_pct: float,
        remaining_wh: float,
        led_green: bool,
        led_red: bool,
        source: str = "ina219",
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Persist a telemetry reading into `telemetry_logs` and return the saved row."""
        query = """
            INSERT INTO telemetry_logs (
                voltage_v,
                current_a,
                power_w,
                battery_pct,
                remaining_wh,
                led_green,
                led_red,
                source,
                notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            round(voltage_v, 3),
            round(current_a, 4),
            round(power_w, 3),
            round(battery_pct, 2),
            round(remaining_wh, 2),
            1 if led_green else 0,
            1 if led_red else 0,
            source,
            notes,
        )
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params)
                record_id = cursor.lastrowid
                conn.commit()
                cursor.execute("SELECT * FROM telemetry_logs WHERE id = %s", (record_id,))
                row = cursor.fetchone()
                return _serialize_row(row) if row else {"id": record_id}
            finally:
                cursor.close()

    def fetch_latest_telemetry(self) -> dict[str, Any] | None:
        """Fetch the most recent telemetry log entry, if any."""
        query = "SELECT * FROM telemetry_logs ORDER BY recorded_at DESC, id DESC LIMIT 1"
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query)
                row = cursor.fetchone()
                return _serialize_row(row) if row else None
            finally:
                cursor.close()

    def fetch_telemetry_history(self, limit: int = 30) -> list[dict[str, Any]]:
        """Fetch recent telemetry rows ordered chronologically (oldest -> newest)."""
        safe_limit = max(1, min(int(limit), 500))
        query = """
            SELECT * FROM (
                SELECT * FROM telemetry_logs
                ORDER BY recorded_at DESC, id DESC
                LIMIT %s
            ) AS recent
            ORDER BY recorded_at ASC, id ASC
        """
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, (safe_limit,))
                rows = cursor.fetchall()
                return [_serialize_row(row) for row in rows]
            finally:
                cursor.close()

    def insert_usage_3d_report(
        self,
        *,
        payload_json: dict[str, Any],
        daily_usage_json: list[dict[str, Any]],
        avg_daily_usage_wh: float,
        remaining_wh: float,
        remaining_days: float,
        eta_value: float,
        eta_unit: str,
    ) -> dict[str, Any]:
        """Persist a 3-day usage prediction report into `usage_3d_reports`."""
        query = """
            INSERT INTO usage_3d_reports (
                payload_json,
                daily_usage_json,
                avg_daily_usage_wh,
                remaining_wh,
                remaining_days,
                eta_value,
                eta_unit
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            json.dumps(payload_json, ensure_ascii=False),
            json.dumps(daily_usage_json, ensure_ascii=False),
            round(avg_daily_usage_wh, 3),
            round(remaining_wh, 3),
            round(remaining_days, 4),
            round(eta_value, 2),
            eta_unit,
        )
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params)
                record_id = cursor.lastrowid
                conn.commit()
                cursor.execute("SELECT * FROM usage_3d_reports WHERE id = %s", (record_id,))
                row = cursor.fetchone()
                return _serialize_row(row) if row else {"id": record_id}
            finally:
                cursor.close()

    def fetch_latest_usage_3d_report(self) -> dict[str, Any] | None:
        """Return the latest saved 3-day usage report."""
        query = "SELECT * FROM usage_3d_reports ORDER BY created_at DESC, id DESC LIMIT 1"
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query)
                row = cursor.fetchone()
                return _serialize_row(row) if row else None
            finally:
                cursor.close()

    def fetch_usage_3d_reports(self, limit: int = 10) -> list[dict[str, Any]]:
        """Return recent 3-day usage reports ordered newest first."""
        safe_limit = max(1, min(int(limit), 100))
        query = "SELECT * FROM usage_3d_reports ORDER BY created_at DESC, id DESC LIMIT %s"
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, (safe_limit,))
                rows = cursor.fetchall()
                return [_serialize_row(row) for row in rows]
            finally:
                cursor.close()


db = MySQLDatabase()
