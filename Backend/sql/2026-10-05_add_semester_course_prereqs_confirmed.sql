-- Add semester_courses.prereqs_confirmed: set when a student places a course with
-- "I meet this course's prerequisites". Such a course isn't flagged for missing
-- prerequisites, and its own prerequisites count as met for courses placed in
-- its semester or later. Removing the course removes the row, and the confirmation
-- with it.
--
-- Run once against the database. Safe to re-run.

ALTER TABLE semester_courses ADD COLUMN IF NOT EXISTS prereqs_confirmed boolean NOT NULL DEFAULT false;
