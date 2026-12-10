"""Recording SOP acknowledgements (task 1.5)."""
from flask import Blueprint, flash, g, redirect, request, url_for

from app import db
from app.auth import login_required
from app.errors import RuleViolation
from app.security import safe_next
from app.sop_gate import service

bp = Blueprint("sop_gate", __name__)


@bp.post("/acknowledgements")
@login_required
def acknowledge():
    back = safe_next(request.form.get("next"), url_for("index"))
    version_id = request.form.get("sop_version_id", type=int)
    if not request.form.get("confirm"):
        flash("Tick the box to confirm you have read this SOP version.", "error")
        return redirect(back)
    try:
        with db.transaction() as conn:
            version, _ = service.acknowledge(conn, user_id=g.user["id"], sop_version_id=version_id)
    except RuleViolation as error:
        flash(str(error), "error")
        return redirect(back)
    flash(
        f"Acknowledgement recorded for SOP version {version['version_number']} of "
        f"{version['equipment_name']}. You can book it now.",
        "success",
    )
    return redirect(back)
