-- Add semester_slots: open spots in a plan's semesters for the student to fill,
-- e.g. "Gen Ed (DV)" or "CS Elective". Copied from a suggested plan's placeholders
-- when a plan starts from one; filling a slot with a course removes it.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS semester_slots (
    id          serial PRIMARY KEY,
    semester_id integer NOT NULL REFERENCES semesters(id) ON DELETE CASCADE,
    label       text NOT NULL,
    credits     double precision NOT NULL,
    sort_order  integer NOT NULL DEFAULT 0,
    is_optional boolean NOT NULL DEFAULT false
);
CREATE INDEX IF NOT EXISTS ix_semester_slots_semester_id ON semester_slots (semester_id);
