"""Authentication: email + password login (task 2.7).

CONTRACT (docs/integration/contracts.md), unchanged from the Bundle 1 placeholder:
  * session["user_id"]  -> id of the signed-in user
  * g.user              -> None, or a dict with keys id, email, full_name, role
                           where role is "student" or "technician"
  * @login_required and @role_required("technician") decorators
  * endpoint names auth.login and auth.logout (templates link to them)

Passwords are stored as Werkzeug scrypt hashes (users.password_hash); accounts
are created with `flask --app wsgi create-user` (app/cli.py). There is no
self-registration: all accounts are synthetic and issued by the team.

The one-click development login is kept for local work only, at its own
endpoint auth.dev_login (/login/dev). It returns 404 unless ENABLE_DEV_LOGIN=1,
which must never be set on EC2 (checked by scripts/deploy.sh and
scripts/integration_check.sh).
"""
import functools
import threading
import time

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app import api_tokens, db
from app.security import safe_next

bp = Blueprint("auth", __name__)

LOGIN_FAILED = "Incorrect email or password."

# Compared against when the email is unknown, so a wrong email takes as long as
# a wrong password and response times don't reveal which accounts exist.
_DUMMY_HASH = generate_password_hash("no-such-user-placeholder")


# ------------------------------------------------------------------ throttling

class LoginThrottle:
    """Slow down password guessing: after MAX_FAILURES failed attempts for one
    (client address, email) pair within WINDOW seconds, refuse further
    attempts until the window has passed. A success clears the counter.

    Kept in memory, per gunicorn worker (2 workers -> up to 2x the limit) and
    reset on restart. Enough to stop naive guessing against a demo with
    synthetic accounts; a shared store (database table or Redis) would be the
    production answer. See report section 3 (limitations).
    """

    MAX_FAILURES = 5
    WINDOW = 15 * 60

    def __init__(self):
        self._failures = {}
        self._lock = threading.Lock()

    def _recent(self, key, now):
        recent = [t for t in self._failures.get(key, ()) if now - t < self.WINDOW]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def retry_after(self, key, now=None):
        """Seconds until another attempt is allowed, or 0 if allowed now."""
        now = time.monotonic() if now is None else now
        with self._lock:
            recent = self._recent(key, now)
            if len(recent) < self.MAX_FAILURES:
                return 0
            return int(self.WINDOW - (now - recent[0])) + 1

    def failed(self, key, now=None):
        now = time.monotonic() if now is None else now
        with self._lock:
            self._failures.setdefault(key, []).append(now)
            self._recent(key, now)

    def succeeded(self, key):
        with self._lock:
            self._failures.pop(key, None)


throttle = LoginThrottle()


# -------------------------------------------------------------- current user

def bearer_token():
    """The token from "Authorization: Bearer <token>" on an /api/ request, else None.

    Tokens are accepted on the JSON API only, never on the HTML pages.
    """
    if not request.path.startswith("/api/"):
        return None
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer":
        return None
    return token.strip()


def load_current_user():
    g.user = None
    token = bearer_token()
    if token is not None:
        # A request that sends a token is judged by the token alone: an invalid
        # one gives 401 even if the browser also has a signed-in session.
        with db.transaction() as conn:
            g.user = api_tokens.user_for_token(conn, token)
        return
    user_id = session.get("user_id")
    if user_id is None:
        return
    with db.transaction() as conn:
        g.user = conn.execute(
            "SELECT id, email, full_name, role::text AS role FROM users WHERE id = %s",
            (user_id,),
        ).fetchone()
    if g.user is None:
        session.clear()


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapped


def role_required(role):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login", next=request.full_path))
            if g.user["role"] != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def _start_session(user_id):
    # A fresh session on every sign-in (session-fixation defence); the CSRF
    # token is regenerated lazily on the next page.
    session.clear()
    session["user_id"] = user_id


# ------------------------------------------------------------------- views

@bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = request.values.get("next", "")
    if request.method == "GET" and g.user is not None:
        return redirect(safe_next(next_url, url_for("index")))

    email = ""
    status = 200
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        key = (request.remote_addr or "?", email)
        wait = throttle.retry_after(key)
        if wait:
            minutes = max(1, round(wait / 60))
            flash(f"Too many failed sign-in attempts. Try again in about {minutes} minute(s).", "error")
            status = 429
        else:
            with db.transaction() as conn:
                user = conn.execute(
                    "SELECT id, password_hash FROM users WHERE email = %s", (email,)
                ).fetchone() if email else None
            stored = user["password_hash"] if user else _DUMMY_HASH
            if check_password_hash(stored, password) and user is not None:
                throttle.succeeded(key)
                _start_session(user["id"])
                return redirect(safe_next(next_url, url_for("index")))
            throttle.failed(key)
            current_app.logger.info("Failed sign-in for %r from %s", email, request.remote_addr)
            flash(LOGIN_FAILED, "error")
            status = 401

    dev_users = []
    if current_app.config.get("ENABLE_DEV_LOGIN"):
        with db.transaction() as conn:
            dev_users = conn.execute(
                "SELECT id, email, full_name, role::text AS role FROM users ORDER BY role, full_name"
            ).fetchall()
    return render_template("auth/login.html", email=email, next=next_url, dev_users=dev_users), status


@bp.post("/login/dev")
def dev_login():
    """One-click sign-in as any seeded user. Local development only."""
    if not current_app.config.get("ENABLE_DEV_LOGIN"):
        abort(404)
    _start_session(int(request.form["user_id"]))
    return redirect(safe_next(request.form.get("next"), url_for("index")))


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
