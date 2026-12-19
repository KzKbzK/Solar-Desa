"""Prediction routes for 3-day daily usage reports and remaining-time ETA."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.app.database import DatabaseError, db
from backend.app.schemas import ValidationError, validate_usage_3d_payload
from backend.services.predictor import predict_remaining_time

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api")


@prediction_bp.post("/usage-3d")
def submit_usage_3d():
    """Validate 3-day usage JSON, compute remaining ETA, and persist to MySQL."""
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Request body harus berupa JSON yang valid."}), 400

    try:
        parsed = validate_usage_3d_payload(payload)
        result = predict_remaining_time(
            daily_usage_entries=parsed.daily_usage_json,
            remaining_wh=parsed.remaining_wh,
        )
    except ValidationError as exc:
        return (
            jsonify(
                {
                    "error": exc.message,
                    "details": exc.details,
                }
            ),
            422,
        )

    prediction_data = result.to_dict()
    try:
        saved = db.insert_usage_3d_report(
            payload_json=parsed.raw_payload,
            daily_usage_json=prediction_data["daily_usage_json"],  # type: ignore[arg-type]
            avg_daily_usage_wh=result.avg_daily_usage_wh,
            remaining_wh=result.remaining_wh,
            remaining_days=result.remaining_days,
            eta_value=result.eta_value,
            eta_unit=result.eta_unit,
        )
    except DatabaseError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "database_unavailable",
                    "prediction": prediction_data,
                }
            ),
            503,
        )

    return (
        jsonify(
            {
                "message": "Prediksi 3 hari berhasil dihitung dan disimpan.",
                "data": saved,
                "prediction": prediction_data,
            }
        ),
        201,
    )


@prediction_bp.get("/usage-3d/latest")
def get_latest_usage_3d():
    """Return the most recent 3-day prediction report."""
    try:
        latest = db.fetch_latest_usage_3d_report()
    except DatabaseError as exc:
        return jsonify({"error": str(exc), "code": "database_unavailable"}), 503

    return jsonify({"data": latest})


@prediction_bp.get("/usage-3d/history")
def get_usage_3d_history():
    """Return recent 3-day usage reports."""
    raw_limit = request.args.get("limit", "10")
    try:
        limit = int(raw_limit)
    except ValueError:
        return jsonify({"error": "Parameter 'limit' harus berupa bilangan bulat."}), 400

    limit = max(1, min(limit, 100))
    try:
        rows = db.fetch_usage_3d_reports(limit=limit)
    except DatabaseError as exc:
        return jsonify({"error": str(exc), "code": "database_unavailable"}), 503

    return jsonify({"count": len(rows), "data": rows})
