"""CSRF protection for every state-changing request.

Forms include {{ csrf_field() }}. JSON clients send the token in the
X-CSRF-Token header; every page exposes it in <meta name="csrf-token">.
"""
import hmac
import secrets

from flask import abort, request, session
from markupsafe import Markup, escape

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def csrf_field():
    return Markup('<input type="hidden" name="csrf_token" value="%s">' % escape(csrf_token()))


def safe_next(target, fallback):
    """Follow only same-site relative paths, never "//evil.example" or full URLs."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return fallback


def init_app(app):
    @app.before_request
    def check_csrf():
        if request.method not in UNSAFE_METHODS:
            return
        # API requests authenticated with a bearer token carry no cookie, so a
        # forged cross-site request can't use them: CSRF doesn't apply. The
        # token itself is checked in auth.load_current_user.
        if request.path.startswith("/api/") and request.headers.get("Authorization", "").lower().startswith("bearer "):
            return
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")
        if not expected or not hmac.compare_digest(sent, expected):
            abort(400, description="Your form expired or was not sent from this site. Reload the page and try again.")

    app.jinja_env.globals.update(csrf_token=csrf_token, csrf_field=csrf_field)
