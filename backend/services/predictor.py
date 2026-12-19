"""Business rules for 3-day battery runtime prediction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from backend.app.schemas import DailyUsageEntry, ValidationError


@dataclass(frozen=True)
class PredictionResult:
    last_3_entries: list[DailyUsageEntry]
    avg_daily_usage_wh: float
    remaining_wh: float
    remaining_days: float
    eta_value: float
    eta_unit: str

    def to_dict(self) -> dict[str, object]:
        return {
            "daily_usage_json": [entry.to_dict() for entry in self.last_3_entries],
            "avg_daily_usage_wh": round(self.avg_daily_usage_wh, 3),
            "remaining_wh": round(self.remaining_wh, 3),
            "remaining_days": round(self.remaining_days, 4),
            "eta_value": round(self.eta_value, 2),
            "eta_unit": self.eta_unit,
            "eta_display": f"{self.eta_value:.2f} {self.eta_unit}",
        }


def predict_remaining_time(
    *,
    daily_usage_entries: Sequence[DailyUsageEntry],
    remaining_wh: float,
) -> PredictionResult:
    """Compute ETA using the last 3 daily usage entries.

    Rules:
    - Take the last 3 entries' `usage_wh` from `daily_usage_json`.
    - `avg_3d = sum(last_3) / 3`.
    - Reject when fewer than 3 entries or `avg_3d <= 0`.
    - `remaining_days = remaining_wh / avg_3d`.
    - If `remaining_days > 1`, use unit `"hari"`; otherwise convert to hours
      (`remaining_days * 24`) with unit `"jam"`.
    """
    if len(daily_usage_entries) < 3:
        raise ValidationError(
            "Minimal 3 entri penggunaan harian diperlukan untuk prediksi.",
            details={"received_days": len(daily_usage_entries), "required_days": 3},
        )

    if remaining_wh < 0:
        raise ValidationError("Nilai 'remaining_wh' tidak boleh negatif.")

    last_3 = list(daily_usage_entries[-3:])
    avg_3d = sum(entry.usage_wh for entry in last_3) / 3.0

    if avg_3d <= 0:
        raise ValidationError(
            "Rata-rata penggunaan 3 hari (avg_3d) harus lebih dari 0 Wh/hari.",
            details={"avg_daily_usage_wh": avg_3d},
        )

    remaining_days = remaining_wh / avg_3d

    if remaining_days > 1.0:
        eta_value = remaining_days
        eta_unit = "hari"
    else:
        eta_value = remaining_days * 24.0
        eta_unit = "jam"

    return PredictionResult(
        last_3_entries=last_3,
        avg_daily_usage_wh=avg_3d,
        remaining_wh=remaining_wh,
        remaining_days=remaining_days,
        eta_value=eta_value,
        eta_unit=eta_unit,
    )
