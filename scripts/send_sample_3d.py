"""Send a sample 3-day usage JSON payload to POST /api/usage-3d."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"

try:
    from dotenv import load_dotenv

    load_dotenv(ENV_PATH)
except ImportError:
    pass

try:
    import httpx
except ImportError:
    print(
        "Paket 'httpx' belum terpasang. Jalankan: pip install -r backend/requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)


def resolve_endpoint() -> str:
    base_url = os.getenv("BACKEND_URL", "").strip()
    if not base_url:
        host = os.getenv("HOST", "127.0.0.1").strip() or "127.0.0.1"
        if host == "0.0.0.0":
            host = "127.0.0.1"
        port = os.getenv("PORT", "8000").strip() or "8000"
        base_url = f"http://{host}:{port}"
    return f"{base_url.rstrip('/')}/api/usage-3d"


SAMPLE_PAYLOAD = {
    "remaining_wh": 42.5,
    "daily_usage_json": [
        {"date": "2026-12-16", "usage_wh": 38.0},
        {"date": "2026-12-17", "usage_wh": 45.5},
        {"date": "2026-12-18", "usage_wh": 42.5},
    ],
}


def main() -> int:
    endpoint = resolve_endpoint()
    print(f"Mengirim sampel ke: {endpoint}")
    print("Payload:")
    print(json.dumps(SAMPLE_PAYLOAD, indent=2, ensure_ascii=False))

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.post(endpoint, json=SAMPLE_PAYLOAD)
    except httpx.RequestError as exc:
        print(f"\nGagal terhubung ke server Flask: {exc}", file=sys.stderr)
        return 1

    print(f"\nStatus HTTP: {response.status_code}")
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except ValueError:
        print(response.text)

    return 0 if response.is_success else 1


if __name__ == "__main__":
    raise SystemExit(main())
