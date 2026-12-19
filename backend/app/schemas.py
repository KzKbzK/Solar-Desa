"""Payload validation schemas and helpers for telemetry and 3-day prediction APIs."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


class ValidationError(ValueError):
    """Raised when an incoming API JSON payload fails validation."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


def _to_finite_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValidationError(f"Field '{field_name}' harus berupa angka valid.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Field '{field_name}' harus berupa angka valid.") from exc
    if not math.isfinite(number):
        raise ValidationError(f"Field '{field_name}' harus berupa angka berhingga.")
    return number


@dataclass(frozen=True)
class TelemetryInput:
    voltage_v: float
    current_a: float
    power_w: float | None
    battery_pct: float | None
    remaining_wh: float | None
    source: str
    notes: str | None


@dataclass(frozen=True)
class DailyUsageEntry:
    date: str
    usage_wh: float

    def to_dict(self) -> dict[str, Any]:
        return {"date": self.date, "usage_wh": round(self.usage_wh, 3)}


@dataclass(frozen=True)
class Usage3DInput:
    remaining_wh: float
    daily_usage_json: list[DailyUsageEntry]
    raw_payload: dict[str, Any]


def validate_telemetry_payload(payload: Any) -> TelemetryInput:
    """Validate payload for POST /api/telemetry."""
    if not isinstance(payload, dict):
        raise ValidationError("Body request harus berupa objek JSON.")

    if "voltage_v" not in payload or "current_a" not in payload:
        raise ValidationError("Field 'voltage_v' dan 'current_a' wajib diisi.")

    voltage_v = _to_finite_float(payload.get("voltage_v"), "voltage_v")
    current_a = _to_finite_float(payload.get("current_a"), "current_a")

    if voltage_v < 0:
        raise ValidationError("Field 'voltage_v' tidak boleh bernilai negatif.")
    if current_a < 0:
        raise ValidationError("Field 'current_a' tidak boleh bernilai negatif.")

    power_w: float | None = None
    if payload.get("power_w") is not None:
        power_w = _to_finite_float(payload.get("power_w"), "power_w")
        if power_w < 0:
            raise ValidationError("Field 'power_w' tidak boleh bernilai negatif.")

    battery_pct: float | None = None
    if payload.get("battery_pct") is not None:
        battery_pct = _to_finite_float(payload.get("battery_pct"), "battery_pct")
        if not 0 <= battery_pct <= 100:
            raise ValidationError("Field 'battery_pct' harus berada di rentang 0 hingga 100.")

    remaining_wh: float | None = None
    if payload.get("remaining_wh") is not None:
        remaining_wh = _to_finite_float(payload.get("remaining_wh"), "remaining_wh")
        if remaining_wh < 0:
            raise ValidationError("Field 'remaining_wh' tidak boleh bernilai negatif.")

    source = str(payload.get("source") or "api").strip()[:32] or "api"
    notes_raw = payload.get("notes")
    notes = str(notes_raw).strip()[:255] if notes_raw is not None else None

    return TelemetryInput(
        voltage_v=voltage_v,
        current_a=current_a,
        power_w=power_w,
        battery_pct=battery_pct,
        remaining_wh=remaining_wh,
        source=source,
        notes=notes,
    )


def validate_usage_3d_payload(payload: Any) -> Usage3DInput:
    """Validate payload for POST /api/usage-3d.

    Accepts `daily_usage_json` as a list of objects with `usage_wh` (and optional `date`).
    Requires at least 3 entries so the last 3 days can be averaged.
    """
    if not isinstance(payload, dict):
        raise ValidationError("Body request harus berupa objek JSON.")

    if "remaining_wh" not in payload:
        raise ValidationError("Field 'remaining_wh' wajib diisi.")
    remaining_wh = _to_finite_float(payload.get("remaining_wh"), "remaining_wh")
    if remaining_wh < 0:
        raise ValidationError("Field 'remaining_wh' tidak boleh bernilai negatif.")

    raw_daily = payload.get("daily_usage_json")
    if not isinstance(raw_daily, list):
        raise ValidationError(
            "Field 'daily_usage_json' wajib berupa array JSON berisi minimal 3 entri."
        )
    if len(raw_daily) < 3:
        raise ValidationError(
            f"Data penggunaan kurang dari 3 hari (diterima {len(raw_daily)} entri). "
            "Sediakan minimal 3 entri pada 'daily_usage_json'.",
            details={"received_days": len(raw_daily), "required_days": 3},
        )

    entries: list[DailyUsageEntry] = []
    for idx, item in enumerate(raw_daily):
        if isinstance(item, dict):
            if "usage_wh" not in item:
                raise ValidationError(
                    f"Entri daily_usage_json[{idx}] wajib memiliki field 'usage_wh'."
                )
            usage_wh = _to_finite_float(item.get("usage_wh"), f"daily_usage_json[{idx}].usage_wh")
            date_str = str(item.get("date") or f"Hari-{idx + 1}").strip()
        else:
            raise ValidationError(
                f"Entri daily_usage_json[{idx}] harus berupa objek JSON "
                "dengan key 'usage_wh' (dan opsional 'date')."
            )

        if usage_wh < 0:
            raise ValidationError(
                f"Entri daily_usage_json[{idx}].usage_wh tidak boleh bernilai negatif."
            )

        entries.append(DailyUsageEntry(date=date_str, usage_wh=usage_wh))

    return Usage3DInput(
        remaining_wh=remaining_wh,
        daily_usage_json=entries,
        raw_payload=payload,
    )
