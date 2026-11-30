-- Add unscheduled_courses: each plan's Unscheduled holding tray. Removing a
-- semester moves its courses here instead of deleting them; placing a course in
-- a semester takes it out again.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS unscheduled_courses (
    plan_id           integer NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    course_id         integer NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    prereqs_confirmed boolean NOT NULL DEFAULT false,
    PRIMARY KEY (plan_id, course_id)
);
