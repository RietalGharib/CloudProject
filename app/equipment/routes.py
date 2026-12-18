
"""Equipment management - Bundle 5, task 5.7."""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app import db
from app.auth import role_required

bp = Blueprint("equipment", __name__, url_prefix="/equipment")


@bp.get("/")
@role_required("technician")
def index():
    with db.transaction() as conn:
        devices = conn.execute("""
            SELECT id, name, category, location, description,
                   max_booking_minutes, is_active
            FROM equipment
            ORDER BY name
        """).fetchall()

    return render_template("equipment/index.html", devices=devices)


@bp.post("/add")
@role_required("technician")
def add():
    name = (request.form.get("name") or "").strip()
    category = (request.form.get("category") or "").strip()
    location = (request.form.get("location") or "").strip()
    description = (request.form.get("description") or "").strip()
    max_minutes = request.form.get("max_booking_minutes", type=int)

    if not name or not category or not location:
        flash("Please complete all required fields.", "error")
        return redirect(url_for("equipment.index"))

    if max_minutes is None or not 15 <= max_minutes <= 720:
        flash("Booking duration must be between 15 and 720 minutes.", "error")
        return redirect(url_for("equipment.index"))

    try:
        with db.transaction() as conn:
            conn.execute("""
                INSERT INTO equipment
                    (name, category, location, description,
                     max_booking_minutes)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                name, category, location,
                description or None, max_minutes
            ))
    except Exception:
        current_app.logger.exception("Equipment creation failed")
        flash("Could not add equipment. Check for duplicate name and location.", "error")
        return redirect(url_for("equipment.index"))

    flash("Equipment added successfully.", "success")
    return redirect(url_for("equipment.index"))


@bp.post("/<int:equipment_id>/toggle")
@role_required("technician")
def toggle(equipment_id):
    with db.transaction() as conn:
        device = conn.execute("""
            UPDATE equipment
            SET is_active = NOT is_active
            WHERE id = %s
            RETURNING name, is_active
        """, (equipment_id,)).fetchone()

    if device is None:
        flash("Equipment not found.", "error")
    else:
        status = "activated" if device["is_active"] else "deactivated"
        flash(f"{device['name']} {status}.", "success")

    return redirect(url_for("equipment.index"))


@bp.post("/<int:equipment_id>/edit")
@role_required("technician")
def edit(equipment_id):
    name = (request.form.get("name") or "").strip()
    category = (request.form.get("category") or "").strip()
    location = (request.form.get("location") or "").strip()
    description = (request.form.get("description") or "").strip()
    max_minutes = request.form.get("max_booking_minutes", type=int)

    if not name or not category or not location:
        flash("Please complete all required fields.", "error")
        return redirect(url_for("equipment.index"))

    if max_minutes is None or not 15 <= max_minutes <= 720:
        flash("Booking duration must be between 15 and 720 minutes.", "error")
        return redirect(url_for("equipment.index"))

    try:
        with db.transaction() as conn:
            device = conn.execute("""
                UPDATE equipment
                SET name = %s,
                    category = %s,
                    location = %s,
                    description = %s,
                    max_booking_minutes = %s
                WHERE id = %s
                RETURNING id
            """, (
                name, category, location,
                description or None, max_minutes, equipment_id
            )).fetchone()
    except Exception:
        current_app.logger.exception("Equipment update failed")
        flash("Could not update equipment. Check for duplicate name and location.", "error")
        return redirect(url_for("equipment.index"))

    if device is None:
        flash("Equipment not found.", "error")
    else:
        flash("Equipment updated successfully.", "success")

    return redirect(url_for("equipment.index"))
