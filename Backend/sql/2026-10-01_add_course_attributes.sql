-- Add courses.attributes: the gen-ed and bachelor's degree designations each
-- course satisfies (e.g. {DV,HF}), for the plan editor's General Education
-- section. schema.py declares the column, but create_all does not add columns
-- to an existing table.
--
-- Run once against the database, BEFORE deploying code that includes the
-- column in the Course model (every course query selects it). Then fill it:
--     uv run python seed_gen_ed.py
--
-- Safe to re-run.

ALTER TABLE courses ADD COLUMN IF NOT EXISTS attributes text[] NOT NULL DEFAULT '{}';
