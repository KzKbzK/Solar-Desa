"""Telemetry routes for INA219 sensor readings, LCD/LED status, and history."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.app.database import DatabaseError, db
from backend.app.schemas import ValidationError, validate_telemetry_payload
from backend.services.hardware import (
    calculate_battery_pct,
    calculate_remaining_wh,
    hardware,
)

telemetry_bp = Blueprint("telemetry", __name__, url_prefix="/api/telemetry")


@telemetry_bp.get("/latest")
def get_latest_telemetry():
    """Return the latest persisted telemetry log plus current hardware indicator status."""
    try:
        latest = db.fetch_latest_telemetry()
    except DatabaseError as exc:
        return jsonify({"error": str(exc), "code": "database_unavailable"}), 503

    return jsonify(
        {
            "data": latest,
            "hardware": hardware.get_status(),
        }
    )


@telemetry_bp.get("/history")
def get_telemetry_history():
    """Return chronological telemetry history for charting."""
    raw_limit = request.args.get("limit", "30")
    try:
        limit = int(raw_limit)
    except ValueError:
        return jsonify({"error": "Parameter 'limit' harus berupa bilangan bulat."}), 400

    limit = max(1, min(limit, 500))
    try:
        rows = db.fetch_telemetry_history(limit=limit)
    except DatabaseError as exc:
        return jsonify({"error": str(exc), "code": "database_unavailable"}), 503

    return jsonify({"count": len(rows), "data": rows})


@telemetry_bp.post("/read")
def read_and_store_sensor():
    """Trigger an INA219 (or mock) sensor read, update LCD/LED, and save to MySQL."""
    reading = hardware.read_ina219()
    try:
        saved = db.insert_telemetry(
            voltage_v=reading.voltage_v,
            current_a=reading.current_a,
            power_w=reading.power_w,
            battery_pct=reading.battery_pct,
            remaining_wh=reading.remaining_wh,
            led_green=reading.led_green,
            led_red=reading.led_red,
            source=reading.source,
            notes="Pembacaan langsung sensor" if not reading.mock_mode else "Simulasi mock mode",
        )
    except DatabaseError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "database_unavailable",
                    "reading": reading.to_dict(),
                }
            ),
            503,
        )

    return (
        jsonify(
            {
                "message": "Pembacaan sensor berhasil disimpan.",
                "data": saved,
                "hardware": hardware.get_status(),
            }
        ),
        201,
    )


@telemetry_bp.post("")
def ingest_telemetry():
    """Accept a telemetry JSON payload from a worker script or Raspberry Pi node."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Request body harus berupa JSON yang valid."}), 400

    try:
        parsed = validate_telemetry_payload(payload)
    except ValidationError as exc:
        return jsonify({"error": exc.message, "details": exc.details}), 422

    power_w = parsed.power_w if parsed.power_w is not None else parsed.voltage_v * parsed.current_a
    battery_pct = (
        parsed.battery_pct
        if parsed.battery_pct is not None
        else calculate_battery_pct(parsed.voltage_v)
    )
    remaining_wh = (
        parsed.remaining_wh
        if parsed.remaining_wh is not None
        else calculate_remaining_wh(battery_pct)
    )
    led_green, led_red = hardware.apply_indicators(battery_pct=battery_pct, power_w=power_w)

    try:
        saved = db.insert_telemetry(
            voltage_v=parsed.voltage_v,
            current_a=parsed.current_a,
            power_w=power_w,
            battery_pct=battery_pct,
            remaining_wh=remaining_wh,
            led_green=led_green,
            led_red=led_red,
            source=parsed.source,
            notes=parsed.notes,
        )
    except DatabaseError as exc:
        return jsonify({"error": str(exc), "code": "database_unavailable"}), 503

    return (
        jsonify(
            {
                "message": "Data telemetri berhasil disimpan.",
                "data": saved,
                "hardware": hardware.get_status(),
            }
        ),
        201,
    )
