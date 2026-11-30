-- Replace requirement_credits (a whole requirement met outside the plan) with
-- transfer_credits: individual courses a student already has credit for from
-- outside their plans (transfer credit, AP, IB, concurrent enrollment). Each counts
-- as completed in every one of that student's plans.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS transfer_credits (
    user_id   uuid    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id integer NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, course_id)
);

DROP TABLE IF EXISTS requirement_credits;
