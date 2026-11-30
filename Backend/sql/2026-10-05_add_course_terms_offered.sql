-- Add courses.terms_offered: when the catalog says each course is usually taught,
-- e.g. "Fall and Spring" or "Spring Odd Year". NULL when the catalog doesn't say.
-- The plan editor uses it to warn about a course placed in a term it isn't offered.
--
-- Run once against the database, then fill it from the catalog export:
--     uv run python parse_catalog.py
--     uv run python seed_db.py
-- Safe to re-run.

ALTER TABLE courses ADD COLUMN IF NOT EXISTS terms_offered text;
