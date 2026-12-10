"""Version-specific SOP acknowledgement gate (task 1.5).

Rules:
  * Each device has at most one ACTIVE SOP version.
  * A student acknowledges one exact version (sop_acknowledgements row).
  * A new booking needs an acknowledgement of the version that is active at
    the moment of booking. Publishing a new version therefore makes earlier
    acknowledgements stale for new bookings.
  * Existing bookings keep the version they were made under and stay valid.

The database backs this up: bookings has a foreign key to
sop_acknowledgements (user_id, sop_version_id), so a booking without a
matching acknowledgement cannot be inserted even by buggy code.
"""
from app.errors import NotFound, RuleViolation


class SopGateError(RuleViolation):
    pass


class NoActiveSop(SopGateError):
    def __init__(self):
        super().__init__(
            "No safety procedure (SOP) has been published for this device yet, so it "
            "cannot be booked. Please ask a lab technician."
        )


class SopNotAcknowledged(SopGateError):
    def __init__(self, version):
        self.version = version
        super().__init__(
            f"Before booking, read and acknowledge SOP version {version['version_number']} "
            f"(\"{version['title']}\") for this device."
        )


class SopVersionNotActive(SopGateError):
    def __init__(self):
        super().__init__(
            "That SOP version has been replaced by a newer one. Open the current version and acknowledge it instead."
        )


def active_sop_version(conn, equipment_id, *, lock=False):
    """The device's active SOP version row, or None.

    lock=True takes a FOR SHARE row lock, so a technician publishing a new
    version (which UPDATEs this row) waits until the booking transaction that
    relied on it has committed.
    """
    sql = """
        SELECT id, equipment_id, version_number, title, s3_key, s3_version_id, uploaded_at
        FROM sop_versions
        WHERE equipment_id = %s AND is_active
    """
    if lock:
        sql += " FOR SHARE"
    row = conn.execute(sql, (equipment_id,)).fetchone()
    if row is None and lock:
        # Under READ COMMITTED, if a publish committed while we waited for the
        # lock, the old row no longer matches and the new row is not in this
        # statement's snapshot. A fresh statement sees the new active version.
        row = conn.execute(sql, (equipment_id,)).fetchone()
    return row


def acknowledgement_for(conn, *, user_id, sop_version_id):
    """The acknowledgement row (with acknowledged_at), or None."""
    return conn.execute(
        "SELECT acknowledged_at FROM sop_acknowledgements WHERE user_id = %s AND sop_version_id = %s",
        (user_id, sop_version_id),
    ).fetchone()


def require_current_acknowledgement(conn, *, user_id, equipment_id):
    """Return the active SOP version if the user acknowledged it, else raise."""
    version = active_sop_version(conn, equipment_id, lock=True)
    if version is None:
        raise NoActiveSop()
    if acknowledgement_for(conn, user_id=user_id, sop_version_id=version["id"]) is None:
        raise SopNotAcknowledged(version)
    return version


def acknowledge(conn, *, user_id, sop_version_id):
    """Record that the user read this SOP version. Only the active version can be acknowledged.

    Returns (version_row, newly_recorded).
    """
    version = conn.execute(
        """
        SELECT s.id, s.equipment_id, s.version_number, s.title, s.is_active, e.name AS equipment_name
        FROM sop_versions s JOIN equipment e ON e.id = s.equipment_id
        WHERE s.id = %s
        FOR SHARE OF s
        """,
        (sop_version_id,),
    ).fetchone()
    if version is None:
        raise NotFound("That SOP version does not exist.")
    if not version["is_active"]:
        raise SopVersionNotActive()
    inserted = conn.execute(
        """
        INSERT INTO sop_acknowledgements (user_id, sop_version_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, sop_version_id) DO NOTHING
        """,
        (user_id, sop_version_id),
    ).rowcount
    return version, inserted == 1


def publish_sop_version(conn, *, equipment_id, title, s3_key, s3_version_id, uploaded_by, file_sha256=None):
    """Make a newly uploaded PDF the device's active SOP version.

    Integration point for Bundle 3 (task 3.7): call this AFTER S3 PutObject
    succeeds, passing the VersionId S3 returned. Runs in the caller's
    transaction; the old version is deactivated and the new one activated
    atomically, so there is never a moment with two (or zero) active versions.
    """
    device = conn.execute(
        "SELECT id FROM equipment WHERE id = %s FOR UPDATE", (equipment_id,)
    ).fetchone()
    if device is None:
        raise NotFound("That device does not exist.")
    next_number = conn.execute(
        "SELECT COALESCE(MAX(version_number), 0) + 1 AS n FROM sop_versions WHERE equipment_id = %s",
        (equipment_id,),
    ).fetchone()["n"]
    conn.execute(
        "UPDATE sop_versions SET is_active = FALSE WHERE equipment_id = %s AND is_active",
        (equipment_id,),
    )
    return conn.execute(
        """
        INSERT INTO sop_versions
            (equipment_id, version_number, title, s3_key, s3_version_id, file_sha256, uploaded_by, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE)
        RETURNING id, equipment_id, version_number, title, s3_key, s3_version_id, uploaded_at
        """,
        (equipment_id, next_number, title, s3_key, s3_version_id, file_sha256, uploaded_by),
    ).fetchone()
