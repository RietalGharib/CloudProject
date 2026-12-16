-- =============================================================================
-- BioLab Portal: database schema (PostgreSQL 16)
-- Owner: Bundle 1, task 1.1. Diagram and table notes: docs/database/schema.md
--
-- Loaded automatically on the FIRST start of an empty database volume when this
-- file is mounted into /docker-entrypoint-initdb.d/. It is not re-run on later
-- starts, so schema changes after that need a migration file (see schema.md).
-- =============================================================================

-- GiST support for "=" on plain columns, needed by the exclusion constraint
-- that forbids overlapping bookings (equipment_id WITH =, slot WITH &&).
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TYPE user_role AS ENUM ('student', 'technician');
CREATE TYPE booking_status AS ENUM ('confirmed', 'cancelled');

-- -----------------------------------------------------------------------------
-- users: students and lab technicians (synthetic accounts only)
-- password_hash is written by the login feature (Bundle 2, task 2.7).
-- -----------------------------------------------------------------------------
CREATE TABLE users (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email         TEXT        NOT NULL UNIQUE,
    full_name     TEXT        NOT NULL,
    role          user_role   NOT NULL,
    password_hash TEXT        NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT users_email_lowercase CHECK (email = lower(email))
);

-- -----------------------------------------------------------------------------
-- api_tokens: personal bearer tokens for the JSON API and the MCP server
-- (bonus, Bundle 4). Only a SHA-256 hash is stored; the token itself is shown
-- once by `flask --app wsgi create-token`. A token acts as its user, with that
-- user's role, so every rule and ownership check in the app still applies.
-- Also in db/migrations/001_api_tokens.sql for databases created earlier.
-- -----------------------------------------------------------------------------
CREATE TABLE api_tokens (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id      BIGINT      NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    token_hash   TEXT        NOT NULL UNIQUE,
    label        TEXT        NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at TIMESTAMPTZ,
    revoked_at   TIMESTAMPTZ,
    CONSTRAINT api_tokens_label_length CHECK (char_length(label) BETWEEN 1 AND 100)
);
CREATE INDEX api_tokens_user_idx ON api_tokens (user_id);

-- -----------------------------------------------------------------------------
-- equipment: bookable devices. Retired devices are deactivated, never deleted,
-- so their booking and SOP history stays intact.
-- -----------------------------------------------------------------------------
CREATE TABLE equipment (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name                TEXT        NOT NULL,
    category            TEXT        NOT NULL,   -- e.g. Centrifuge, PCR thermocycler
    location            TEXT        NOT NULL,   -- e.g. Lab B204
    description         TEXT,
    max_booking_minutes INTEGER     NOT NULL DEFAULT 240,
    is_active           BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT equipment_name_location_unique UNIQUE (name, location),
    CONSTRAINT equipment_max_booking_range CHECK (max_booking_minutes BETWEEN 15 AND 720)
);

-- -----------------------------------------------------------------------------
-- equipment_availability: weekly opening hours per device, in lab local time
-- (APP_TIMEZONE, default Africa/Cairo). A booking must fit inside one window.
-- weekday uses ISO numbering: 1 = Monday ... 7 = Sunday.
-- -----------------------------------------------------------------------------
CREATE TABLE equipment_availability (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipment_id BIGINT   NOT NULL REFERENCES equipment (id) ON DELETE CASCADE,
    weekday      SMALLINT NOT NULL,
    opens_at     TIME     NOT NULL,
    closes_at    TIME     NOT NULL,
    CONSTRAINT availability_weekday_iso CHECK (weekday BETWEEN 1 AND 7),
    CONSTRAINT availability_window_order CHECK (opens_at < closes_at),
    CONSTRAINT availability_window_unique UNIQUE (equipment_id, weekday, opens_at)
);

-- -----------------------------------------------------------------------------
-- sop_versions: every uploaded SOP PDF, one row per version.
-- The file lives in the private S3 bucket under ONE key per device
-- (sops/equipment-<id>/sop.pdf); S3 versioning keeps each upload and
-- s3_version_id pins the exact object version this row describes.
-- Exactly one version per device is active (partial unique index below).
-- -----------------------------------------------------------------------------
CREATE TABLE sop_versions (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipment_id   BIGINT      NOT NULL REFERENCES equipment (id) ON DELETE RESTRICT,
    version_number INTEGER     NOT NULL,
    title          TEXT        NOT NULL,
    s3_key         TEXT        NOT NULL,
    s3_version_id  TEXT,                       -- VersionId returned by S3 PutObject
    file_sha256    CHAR(64),                   -- integrity check of the uploaded PDF
    uploaded_by    BIGINT      NOT NULL REFERENCES users (id),
    uploaded_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    is_active      BOOLEAN     NOT NULL DEFAULT FALSE,
    CONSTRAINT sop_version_number_positive CHECK (version_number > 0),
    CONSTRAINT sop_version_number_unique UNIQUE (equipment_id, version_number),
    -- Lets bookings reference (version, device) together, see bookings below.
    CONSTRAINT sop_version_equipment_unique UNIQUE (id, equipment_id)
);

CREATE UNIQUE INDEX sop_one_active_version_per_equipment
    ON sop_versions (equipment_id)
    WHERE is_active;

-- -----------------------------------------------------------------------------
-- sop_acknowledgements: "user X confirmed they read SOP version Y".
-- Tied to a version id, not a device: publishing a new version makes every
-- earlier acknowledgement stale for NEW bookings without deleting history.
-- -----------------------------------------------------------------------------
CREATE TABLE sop_acknowledgements (
    user_id         BIGINT      NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    sop_version_id  BIGINT      NOT NULL REFERENCES sop_versions (id) ON DELETE RESTRICT,
    acknowledged_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, sop_version_id)
);

-- -----------------------------------------------------------------------------
-- bookings: one reserved time slot on one device.
-- slot is a half-open range [start, end): a booking ending at 11:00 and one
-- starting at 11:00 do not overlap.
-- -----------------------------------------------------------------------------
CREATE TABLE bookings (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipment_id   BIGINT         NOT NULL REFERENCES equipment (id) ON DELETE RESTRICT,
    user_id        BIGINT         NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    sop_version_id BIGINT         NOT NULL,   -- SOP version acknowledged when booked
    slot           TSTZRANGE      NOT NULL,
    purpose        TEXT,
    status         booking_status NOT NULL DEFAULT 'confirmed',
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    cancelled_at   TIMESTAMPTZ,
    cancelled_by   BIGINT         REFERENCES users (id),
    cancel_reason  TEXT,

    CONSTRAINT booking_slot_bounded CHECK (
        NOT isempty(slot)
        AND NOT lower_inf(slot) AND NOT upper_inf(slot)
        AND lower_inc(slot) AND NOT upper_inc(slot)
    ),
    CONSTRAINT booking_cancel_fields CHECK (
        (status = 'cancelled') = (cancelled_at IS NOT NULL)
    ),

    -- Task 1.5, enforced by the database: a booking can only exist if this user
    -- acknowledged this exact SOP version, and that version belongs to this device.
    CONSTRAINT booking_requires_acknowledgement
        FOREIGN KEY (user_id, sop_version_id)
        REFERENCES sop_acknowledgements (user_id, sop_version_id),
    CONSTRAINT booking_sop_matches_equipment
        FOREIGN KEY (sop_version_id, equipment_id)
        REFERENCES sop_versions (id, equipment_id),

    -- Task 1.4, enforced by the database: no two CONFIRMED bookings of the same
    -- device may overlap. Cancelled bookings free their slot.
    CONSTRAINT no_overlapping_bookings
        EXCLUDE USING gist (equipment_id WITH =, slot WITH &&)
        WHERE (status = 'confirmed')
);

-- "My bookings" page and per-user lookups.
CREATE INDEX bookings_user_idx ON bookings (user_id, lower(slot));
-- Technician schedule: all bookings in a date range. The exclusion constraint's
-- GiST index already serves equipment_id + slot lookups.
CREATE INDEX bookings_slot_idx ON bookings USING gist (slot);
