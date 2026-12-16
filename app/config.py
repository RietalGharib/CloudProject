"""Application configuration, read from environment variables.

Skeleton written by Bundle 1 so the app runs end to end. Bundle 4 (task 4.7)
owns this file and extends it. Every variable read here must also be listed in
.env.example (see docs/integration/contracts.md, section "Environment").
"""
import os

REQUIRED = ("SECRET_KEY", "DATABASE_URL")


def _flag(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def from_environment():
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        raise RuntimeError(
            "Missing required environment variables: " + ", ".join(missing)
            + ". Copy .env.example to .env and fill it in."
        )
    return {
        "SECRET_KEY": os.environ["SECRET_KEY"],
        "DATABASE_URL": os.environ["DATABASE_URL"],
        "DB_POOL_MAX": int(os.environ.get("DB_POOL_MAX", "10")),
        "APP_TIMEZONE": os.environ.get("APP_TIMEZONE", "Africa/Cairo"),
        "AWS_REGION": os.environ.get("AWS_REGION", "us-east-1"),
        "S3_BUCKET": os.environ.get("S3_BUCKET", ""),
        "PRESIGNED_URL_TTL_SECONDS": int(os.environ.get("PRESIGNED_URL_TTL_SECONDS", "300")),
        # Reject oversized requests before Flask reads them. SOP PDFs may be up to
        # 10 MB (checked again in app/sop_gate/storage.py); 1 MB is left for the
        # rest of the form. Anything larger gets the 413 error page.
        "MAX_CONTENT_LENGTH": 11 * 1024 * 1024,
        "ENABLE_DEV_LOGIN": _flag("ENABLE_DEV_LOGIN"),
        # Bonus: the in-app AI assistant. Empty = the Assistant page is hidden.
        "AGENT_URL": os.environ.get("AGENT_URL", "").rstrip("/"),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
    }
