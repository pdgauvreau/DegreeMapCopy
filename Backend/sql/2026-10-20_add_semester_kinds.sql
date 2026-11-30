-- Study abroad and gap semesters.
--
-- semesters.kind: 'regular', 'abroad' (study abroad) or 'gap' (no classes: an
-- internship, co-op or leave). semesters.note: optional, e.g. "Utah Asia
-- Campus, Korea". semester_slots.is_placeholder: credits a student expects to
-- earn abroad, not matched to a U course yet; these count toward credits.
--
-- Run once against the database. Safe to re-run.

BEGIN;

ALTER TABLE semesters ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'regular';
ALTER TABLE semesters ADD COLUMN IF NOT EXISTS note varchar(120);
ALTER TABLE semester_slots ADD COLUMN IF NOT EXISTS is_placeholder boolean NOT NULL DEFAULT false;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'semesters_kind_check') THEN
    ALTER TABLE semesters
      ADD CONSTRAINT semesters_kind_check CHECK (kind IN ('regular', 'abroad', 'gap'));
  END IF;
END $$;

COMMIT;
