"""GET /health: liveness + database readiness probe (task 4.7).

Used by the Compose health check, scripts/integration_check.sh and the T2/T8
tests. Contract (docs/integration/contracts.md, section 3):
  200 {"status": "ok", "database": "ok"}            app up, database answering
  503 {"status": "degraded", "database": "error"}   app up, database unreachable

It needs no login and changes nothing, and it never shows error details: the
endpoint is public on port 80, so the reason goes to the app log instead.
"""
from flask import current_app, jsonify

# Keep the probe fast: the Docker health check times out after a few seconds,
# so waiting longer for a pooled connection would only turn "down" into "hung".
DB_TIMEOUT_SECONDS = 2.0


def init_app(app):
    @app.get("/health", endpoint="health")
    def health():
        pool = current_app.extensions["db_pool"]
        try:
            with pool.connection(timeout=DB_TIMEOUT_SECONDS) as conn:
                conn.execute("SELECT 1")
        except Exception:  # any failure means "not ready"; log it, don't leak it
            current_app.logger.exception("Health check: database unreachable")
            response = jsonify(status="degraded", database="error")
            response.status_code = 503
        else:
            response = jsonify(status="ok", database="ok")
        response.headers["Cache-Control"] = "no-store"
        return response
