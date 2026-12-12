"""PostgreSQL connection pool shared by every blueprint."""
import atexit
from contextlib import contextmanager

from flask import current_app
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


def init_app(app):
    pool = ConnectionPool(
        app.config["DATABASE_URL"],
        min_size=1,
        max_size=app.config.get("DB_POOL_MAX", 10),
        kwargs={"row_factory": dict_row},
        open=False,
    )
    # Don't block start-up if the database container is still booting;
    # the first request waits for a connection instead.
    pool.open(wait=False)
    # Close the pool when the process exits (a gunicorn worker on SIGTERM, a CLI
    # run). Left open, Python waits ~5 s per pool thread at exit, so stopping the
    # app container took ~30 s: past Docker's 10 s stop timeout, and a crashed
    # container was restarted only half a minute later. close() is idempotent.
    atexit.register(pool.close)
    app.extensions["db_pool"] = pool


@contextmanager
def transaction():
    """One database transaction: committed if the block finishes, rolled back on any exception."""
    pool = current_app.extensions["db_pool"]
    with pool.connection() as conn:
        with conn.transaction():
            yield conn
