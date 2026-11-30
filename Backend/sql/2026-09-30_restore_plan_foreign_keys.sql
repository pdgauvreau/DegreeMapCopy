-- Restore the plan foreign keys lost when the plans table was rebuilt for UUID user ids.
--
-- schema.py declares semesters.plan_id and plan_programs.plan_id as
-- REFERENCES plans(id) ON DELETE CASCADE, but the live database had neither
-- constraint (dropping plans with CASCADE removes them, and create_all does not
-- re-add constraints to existing tables). The plans id sequence also restarted,
-- so a new plan that reused an old id picked up that plan's leftover semesters
-- and programs.
--
-- Run once against the database. Safe to re-run: the deletes only touch rows
-- with no plan, and each constraint is only added if it is missing.

BEGIN;

-- Rows whose plan no longer exists (semester_courses cascades from semesters)
DELETE FROM semesters     WHERE plan_id NOT IN (SELECT id FROM plans);
DELETE FROM plan_programs WHERE plan_id NOT IN (SELECT id FROM plans);

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'semesters_plan_id_fkey') THEN
    ALTER TABLE semesters
      ADD CONSTRAINT semesters_plan_id_fkey
      FOREIGN KEY (plan_id) REFERENCES plans(id) ON DELETE CASCADE;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'plan_programs_plan_id_fkey') THEN
    ALTER TABLE plan_programs
      ADD CONSTRAINT plan_programs_plan_id_fkey
      FOREIGN KEY (plan_id) REFERENCES plans(id) ON DELETE CASCADE;
  END IF;
END $$;

COMMIT;
