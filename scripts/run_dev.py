"""Run the portal locally against a local PostgreSQL, with the development login.

  python scripts/run_dev.py            # http://127.0.0.1:5055

Defaults match the local database started in tests/conftest.py. Any variable
already set in the environment wins. For local development only: on EC2 the
app runs under gunicorn inside Docker Compose with values from .env.
"""
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ.setdefault("DATABASE_URL", "postgresql://biolab:biolab-local@127.0.0.1:55432/biolab")
os.environ.setdefault("SECRET_KEY", secrets.token_hex(32))
os.environ.setdefault("ENABLE_DEV_LOGIN", "1")
os.environ.setdefault("APP_TIMEZONE", "Africa/Cairo")

from app import create_app  # noqa: E402

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5055"))
    create_app().run(host="127.0.0.1", port=port, debug=False)
