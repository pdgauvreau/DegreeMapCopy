-- Study abroad course approval: semester_courses.abroad_approved is true once
-- the study abroad office has approved the course as this U course.
--
-- Run once against the database. Safe to re-run.

ALTER TABLE semester_courses ADD COLUMN IF NOT EXISTS abroad_approved boolean NOT NULL DEFAULT false;
