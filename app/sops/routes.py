"""SOP document management - Bundle 3."""

from flask import (
    Blueprint, abort, current_app, flash,
    g, redirect, render_template, request, url_for
)
from botocore.exceptions import BotoCoreError, ClientError

from app import db
from app.auth import login_required, role_required
from app.errors import RuleViolation
from app.sop_gate import service, storage

bp = Blueprint("sops", __name__, url_prefix="/sops")


@bp.get("/")
@login_required
def index():

    with db.transaction() as conn:

        devices = conn.execute("""
            SELECT id, name
            FROM equipment
            WHERE is_active
            ORDER BY name
        """).fetchall()

        versions = conn.execute("""
            SELECT s.id, s.equipment_id,
                   s.version_number, s.title,
                   s.is_active, s.uploaded_at,
                   e.name AS equipment_name
            FROM sop_versions s
            JOIN equipment e ON e.id = s.equipment_id
            ORDER BY e.name, s.version_number DESC
        """).fetchall()

    return render_template(
        "sops/index.html",
        devices=devices,
        versions=versions
    )


@bp.post("/upload")
@role_required("technician")
def upload():

    equipment_id = request.form.get(
        "equipment_id", type=int
    )

    title = (request.form.get("title") or "").strip()
    pdf = request.files.get("file")

    if not equipment_id or not title or not pdf:
        flash("Complete all required fields.", "error")
        return redirect(url_for("sops.index"))

    if len(title) > 150:
        flash("Title is too long.", "error")
        return redirect(url_for("sops.index"))

    try:
        content = pdf.read(10 * 1024 * 1024 + 1)

        with db.transaction() as conn:

            device = conn.execute(
                "SELECT id FROM equipment WHERE id = %s AND is_active FOR UPDATE",
                (equipment_id,)
            ).fetchone()

            if device is None:
                raise ValueError("Equipment does not exist or has been retired.")

            metadata = storage.upload_sop(
                equipment_id, content
            )

            version = service.publish_sop_version(
                conn,
                equipment_id=equipment_id,
                title=title,
                uploaded_by=g.user["id"],
                **metadata
            )

    except (ValueError, RuleViolation) as error:

        flash(str(error), "error")

    except (ClientError, BotoCoreError, RuntimeError):

        current_app.logger.exception("SOP upload failed")

        flash(
            "Document upload failed. Please try again.",
            "error"
        )

    else:

        flash(
            f"SOP version {version['version_number']} published successfully.",
            "success"
        )

    return redirect(url_for("sops.index"))


@bp.get("/<int:version_id>/open")
@login_required
def open(version_id):

    with db.transaction() as conn:

        version = conn.execute("""
            SELECT s3_key, s3_version_id
            FROM sop_versions
            WHERE id = %s
        """, (version_id,)).fetchone()

    if version is None:
        abort(404)

    try:

        signed_url = storage.generate_presigned_url(
            version["s3_key"],
            version["s3_version_id"]
        )

    except (ClientError, BotoCoreError,
            RuntimeError, ValueError):

        current_app.logger.exception(
            "SOP link generation failed"
        )

        flash("Document is currently unavailable.", "error")

        return redirect(url_for("sops.index"))

    response = redirect(signed_url)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response
