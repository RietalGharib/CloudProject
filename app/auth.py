"""Authentication contract and a development-only login placeholder.

CONTRACT (docs/integration/contracts.md). Bundle 2, task 2.7 replaces the
login/logout views with real email + password login and must keep:
  * session["user_id"]  -> id of the signed-in user
  * g.user              -> None, or a dict with keys id, email, full_name, role
                           where role is "student" or "technician"
  * @login_required and @role_required("technician") decorators
  * endpoint names auth.login and auth.logout (templates link to them)

PLACEHOLDER: the login view below lets you pick a seeded user WITHOUT a
password so Bundle 1 pages can be built and tested before 2.7 lands. It only
works when ENABLE_DEV_LOGIN=1, which must never be set on the EC2 deployment
(checked by scripts/integration_check.sh).
"""
import functools

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for

from app import db
from app.security import safe_next

bp = Blueprint("auth", __name__)


def load_current_user():
    g.user = None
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


@bp.route("/login", methods=["GET", "POST"])
def login():
    if not current_app.config.get("ENABLE_DEV_LOGIN"):
        abort(404, description="Login is provided by task 2.7 and is not installed yet.")
    if request.method == "POST":
        session.clear()
        session["user_id"] = int(request.form["user_id"])
        return redirect(safe_next(request.form.get("next"), url_for("index")))
    with db.transaction() as conn:
        users = conn.execute(
            "SELECT id, email, full_name, role::text AS role FROM users ORDER BY role, full_name"
        ).fetchall()
    return render_template("auth/dev_login.html", users=users, next=request.args.get("next", ""))


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
