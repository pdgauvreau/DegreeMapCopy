-- Add plan_annotations: notes an advisor leaves on a student's plan through its
-- advisor link -- on the whole plan, a semester, or a course in a semester.
--
-- Run once against the database. Safe to re-run.

CREATE TABLE IF NOT EXISTS plan_annotations (
    id              serial       PRIMARY KEY,
    plan_id         integer      NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    semester_id     integer      REFERENCES semesters(id) ON DELETE CASCADE,
    course_id       integer      REFERENCES courses(id) ON DELETE CASCADE,
    author_name     varchar(80)  NOT NULL,
    body            varchar(1000) NOT NULL,
    created_at      timestamp    NOT NULL DEFAULT now(),
    seen_by_student boolean      NOT NULL DEFAULT false,
    resolved        boolean      NOT NULL DEFAULT false
);

CREATE INDEX IF NOT EXISTS ix_plan_annotations_plan_id ON plan_annotations (plan_id);
