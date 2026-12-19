"""Flask application factory and entry point for solar-iot-monitor."""

from __future__ import annotations

import atexit
import logging

from flask import Flask, jsonify, render_template

from backend.app.config import STATIC_DIR, TEMPLATE_DIR, settings
from backend.app.database import DatabaseError, db
from backend.routes.prediction import prediction_bp
from backend.routes.telemetry import telemetry_bp
from backend.services.hardware import hardware

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(
        __name__,
        template_folder=str(TEMPLATE_DIR),
        static_folder=str(STATIC_DIR),
        static_url_path="/static",
    )
    app.config["SECRET_KEY"] = settings.secret_key
    app.config["JSON_SORT_KEYS"] = False

    app.register_blueprint(telemetry_bp)
    app.register_blueprint(prediction_bp)

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            mock_hardware=settings.mock_hardware,
            battery_capacity_wh=settings.battery_capacity_wh,
        )

    @app.get("/api/health")
    def health():
        db_ok = False
        db_error: str | None = None
        try:
            db_ok = db.ping()
        except DatabaseError as exc:
            db_error = str(exc)

        status_code = 200 if db_ok else 503
        return (
            jsonify(
                {
                    "status": "ok" if db_ok else "degraded",
                    "database": {"connected": db_ok, "error": db_error},
                    "hardware": hardware.get_status(),
                }
            ),
            status_code,
        )

    @app.errorhandler(404)
    def handle_not_found(_exc):
        return jsonify({"error": "Endpoint tidak ditemukan."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_exc):
        return jsonify({"error": "Metode HTTP tidak diizinkan."}), 405

    @app.errorhandler(500)
    def handle_internal_error(_exc):
        return jsonify({"error": "Terjadi kesalahan internal server."}), 500

    atexit.register(hardware.cleanup)
    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
