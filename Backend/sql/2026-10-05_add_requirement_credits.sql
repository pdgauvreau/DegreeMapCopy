-- Add requirement_credits: requirements a student has already met outside their
-- plans (AP, IB, concurrent enrollment, transfer credit). One row per user and
-- requirement, keyed "gen-ed:<code>" (a gen-ed in data/gen_ed.json) or
-- "category:<id>" (a program's requirement category). It counts as met in every
-- one of that student's plans.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS requirement_credits (
    user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    requirement text NOT NULL,
    PRIMARY KEY (user_id, requirement)
);
