-- =============================================================================
-- BioLab Portal: minimal DEVELOPMENT data for building and demoing the booking
-- pages (Bundle 1). All people and records are synthetic.
-- The full synthetic seed for the deployment is task 5.7 (Bundle 5).
--
-- Every account's password is "biolab-dev-only" (stored as a scrypt hash), for
-- use once real login (task 2.7) exists. Never reuse it anywhere real.
-- Load after schema.sql:  psql "$DATABASE_URL" -f db/seed_dev.sql
-- =============================================================================

BEGIN;

INSERT INTO users (email, full_name, role, password_hash) VALUES
  ('tech.amira@biolab.test',   'Amira Nabil (technician)', 'technician', 'scrypt:32768:8:1$gthxi4dvWsOD08Ul$f8cb8e636d0ffea3e2c6a7a20d87d9fdd22852a4d0e5e8166d8df483ed99ade3949b21cc8adc45caa6d0d55f54b2a404994623679b53386616e1e8dad8387f0f'),
  ('student.omar@biolab.test', 'Omar Fathy',              'student',    'scrypt:32768:8:1$gthxi4dvWsOD08Ul$f8cb8e636d0ffea3e2c6a7a20d87d9fdd22852a4d0e5e8166d8df483ed99ade3949b21cc8adc45caa6d0d55f54b2a404994623679b53386616e1e8dad8387f0f'),
  ('student.laila@biolab.test','Laila Hassan',            'student',    'scrypt:32768:8:1$gthxi4dvWsOD08Ul$f8cb8e636d0ffea3e2c6a7a20d87d9fdd22852a4d0e5e8166d8df483ed99ade3949b21cc8adc45caa6d0d55f54b2a404994623679b53386616e1e8dad8387f0f'),
  ('student.youssef@biolab.test','Youssef Adel',          'student',    'scrypt:32768:8:1$gthxi4dvWsOD08Ul$f8cb8e636d0ffea3e2c6a7a20d87d9fdd22852a4d0e5e8166d8df483ed99ade3949b21cc8adc45caa6d0d55f54b2a404994623679b53386616e1e8dad8387f0f');

INSERT INTO equipment (name, category, location, description, max_booking_minutes) VALUES
  ('Refrigerated centrifuge CF-01', 'Centrifuge',        'Lab B204', 'Benchtop, 4 x 750 mL swing-bucket rotor, 4 °C capable.', 120),
  ('PCR thermocycler PCR-01',       'PCR thermocycler',  'Lab B204', '96-well block with gradient function.',                 240),
  ('Biosafety cabinet BSC-01',      'Biosafety cabinet', 'Lab B206', 'Class II A2. Closed 13:00-14:00 for UV decontamination.', 180),
  ('Compound microscope MIC-03',    'Microscope',        'Lab B201', 'Brightfield, 4x-100x objectives.',                       120),
  ('Autoclave AC-01',               'Autoclave',         'Prep room B210', 'Vertical, 50 L chamber.',                           90);

-- Opening hours: Sunday-Thursday (ISO weekdays 7,1,2,3,4), lab local time.
INSERT INTO equipment_availability (equipment_id, weekday, opens_at, closes_at)
SELECT e.id, d.weekday, w.opens_at, w.closes_at
FROM equipment e
CROSS JOIN (VALUES (7), (1), (2), (3), (4)) AS d (weekday)
JOIN (VALUES
  ('Refrigerated centrifuge CF-01', TIME '09:00', TIME '17:00'),
  ('PCR thermocycler PCR-01',       TIME '08:00', TIME '18:00'),
  ('Biosafety cabinet BSC-01',      TIME '09:00', TIME '13:00'),
  ('Biosafety cabinet BSC-01',      TIME '14:00', TIME '17:00'),
  ('Compound microscope MIC-03',    TIME '09:00', TIME '16:00'),
  ('Autoclave AC-01',               TIME '08:00', TIME '15:00')
) AS w (name, opens_at, closes_at) ON w.name = e.name;

-- SOP versions. One S3 key per device; s3_version_id values are placeholders
-- until real uploads (task 3.7) replace them.
INSERT INTO sop_versions (equipment_id, version_number, title, s3_key, s3_version_id, uploaded_by, uploaded_at, is_active)
SELECT e.id, v.version_number, v.title, 'sops/equipment-' || e.id || '/sop.pdf', 'seed-' || e.id || '-v' || v.version_number,
       (SELECT id FROM users WHERE email = 'tech.amira@biolab.test'), now() - v.age, v.is_active
FROM equipment e
JOIN (VALUES
  ('Refrigerated centrifuge CF-01', 1, 'Centrifuge operation and rotor balancing',          INTERVAL '40 days', FALSE),
  ('Refrigerated centrifuge CF-01', 2, 'Centrifuge operation and rotor balancing (rev. 2)', INTERVAL '3 days',  TRUE),
  ('PCR thermocycler PCR-01',       1, 'Thermocycler use and hot-lid safety',               INTERVAL '30 days', TRUE),
  ('Biosafety cabinet BSC-01',      1, 'Working in a Class II biosafety cabinet',           INTERVAL '25 days', TRUE),
  ('Autoclave AC-01',               1, 'Autoclave loading, cycles and burn prevention',     INTERVAL '20 days', TRUE)
) AS v (name, version_number, title, age, is_active) ON v.name = e.name;
-- The microscope deliberately has no SOP yet, to show the "not bookable" state.

-- Acknowledgements:
--   Omar: centrifuge v1 only (stale after v2), PCR v1, autoclave v1
--   Laila: centrifuge v2, PCR v1, BSC v1
INSERT INTO sop_acknowledgements (user_id, sop_version_id, acknowledged_at)
SELECT u.id, s.id, now() - INTERVAL '1 day'
FROM (VALUES
  ('student.omar@biolab.test',  'Refrigerated centrifuge CF-01', 1),
  ('student.omar@biolab.test',  'PCR thermocycler PCR-01',       1),
  ('student.omar@biolab.test',  'Autoclave AC-01',               1),
  ('student.laila@biolab.test', 'Refrigerated centrifuge CF-01', 2),
  ('student.laila@biolab.test', 'PCR thermocycler PCR-01',       1),
  ('student.laila@biolab.test', 'Biosafety cabinet BSC-01',      1)
) AS a (email, device, version_number)
JOIN users u ON u.email = a.email
JOIN equipment e ON e.name = a.device
JOIN sop_versions s ON s.equipment_id = e.id AND s.version_number = a.version_number;

-- Bookings on the next two lab working days (Sunday-Thursday), relative to
-- today in Cairo, so the schedule always has something to show.
WITH next_days AS (
  SELECT d::date AS day, row_number() OVER (ORDER BY d) AS n
  FROM generate_series((now() AT TIME ZONE 'Africa/Cairo')::date + 1,
                       (now() AT TIME ZONE 'Africa/Cairo')::date + 7, INTERVAL '1 day') AS d
  WHERE extract(isodow FROM d) IN (7, 1, 2, 3, 4)
),
wanted (email, device, version_number, n, starts, ends, purpose) AS (VALUES
  ('student.omar@biolab.test',  'PCR thermocycler PCR-01',       1, 1, TIME '09:00', TIME '12:00', 'PCR for BIO-302 practical'),
  ('student.laila@biolab.test', 'PCR thermocycler PCR-01',       1, 1, TIME '13:00', TIME '15:30', 'Gradient optimisation'),
  ('student.laila@biolab.test', 'Refrigerated centrifuge CF-01', 2, 1, TIME '10:00', TIME '11:00', 'Cell pellet spin-down'),
  ('student.laila@biolab.test', 'Biosafety cabinet BSC-01',      1, 2, TIME '09:30', TIME '11:30', 'Tissue culture passage'),
  ('student.omar@biolab.test',  'Autoclave AC-01',               1, 2, TIME '08:30', TIME '10:00', 'Sterilise media bottles')
)
INSERT INTO bookings (equipment_id, user_id, sop_version_id, slot, purpose)
SELECT e.id, u.id, s.id,
       tstzrange((nd.day + w.starts) AT TIME ZONE 'Africa/Cairo', (nd.day + w.ends) AT TIME ZONE 'Africa/Cairo', '[)'),
       w.purpose
FROM wanted w
JOIN next_days nd ON nd.n = w.n
JOIN users u ON u.email = w.email
JOIN equipment e ON e.name = w.device
JOIN sop_versions s ON s.equipment_id = e.id AND s.version_number = w.version_number;

COMMIT;
