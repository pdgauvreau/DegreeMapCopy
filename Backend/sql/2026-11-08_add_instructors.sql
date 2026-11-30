-- Add course_instructors and professor_ratings: who recently taught each
-- course (from the U's class schedule, via seed_instructors.py) and their
-- Rate My Professors ratings, cached so RMP is asked at most once a week.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS course_instructors (
    course_id integer NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    name      varchar NOT NULL,
    term_code integer NOT NULL,
    PRIMARY KEY (course_id, name)
);

CREATE INDEX IF NOT EXISTS ix_course_instructors_course_id ON course_instructors (course_id);

CREATE TABLE IF NOT EXISTS professor_ratings (
    name             varchar   PRIMARY KEY,
    rmp_id           integer,
    department       varchar,
    avg_rating       double precision,
    avg_difficulty   double precision,
    would_take_again double precision,
    num_ratings      integer   NOT NULL DEFAULT 0,
    fetched_at       timestamp NOT NULL DEFAULT now()
);
