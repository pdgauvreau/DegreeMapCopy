-- Add course_ratings: students rate how demanding a course was (1-5) and,
-- optionally, hours per week outside class. Averaged, they are the workload
-- signal on course cards and in each semester's effort score.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS course_ratings (
    user_id        uuid      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id      integer   NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    difficulty     integer   NOT NULL CHECK (difficulty BETWEEN 1 AND 5),
    hours_per_week integer   CHECK (hours_per_week BETWEEN 0 AND 60),
    updated_at     timestamp NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, course_id)
);

CREATE INDEX IF NOT EXISTS ix_course_ratings_course_id ON course_ratings (course_id);
