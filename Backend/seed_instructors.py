"""
Fill course_instructors with who recently taught each course, from the U's
class schedule. Their Rate My Professors ratings are looked up by the API when
a student opens a course, not here.

Run from Backend/, after sql/2026-11-08_add_instructors.sql has added the table:

    uv run python seed_instructors.py --dry-run          # show what would change
    uv run python seed_instructors.py                    # the past year's terms and the next
    uv run python seed_instructors.py --terms 1264 1268  # just Spring and Fall 2026

Every subject in the courses table is fetched for every term, one page at a
time: the schedule rate limits bursts, and a rate-limited page is retried after
a wait (see class_schedule.fetch_class_list), so a full run takes several
minutes. The table is replaced only if all of them load, so a network failure
halfway leaves it as it was. Rerun each term once its schedule is published.
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import httpx  # noqa: E402
from sqlalchemy import delete  # noqa: E402
from sqlmodel import Session, create_engine, select  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.models.schema import Course, CourseInstructor  # noqa: E402
from class_schedule import REQUEST_GAP, fetch_class_list, recent_terms  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Load recent course instructors from the class schedule.")
    ap.add_argument("--terms", type=int, nargs="+", help="Term codes, e.g. 1268 for Fall 2026.")
    ap.add_argument("--dry-run", action="store_true", help="Report what was found without writing it.")
    args = ap.parse_args()
    terms = args.terms or recent_terms(date.today())

    engine = create_engine(Settings().database_url, echo=False)
    with Session(engine) as session:
        course_ids = {(c.department, c.course_number): c.id for c in session.exec(select(Course)).all()}
        subjects = sorted({department for department, _ in course_ids})
        print(f"Fetching {len(subjects)} subjects for terms {', '.join(map(str, terms))}")

        latest: dict[tuple[int, str], int] = {}   # (course id, instructor) -> latest term
        with httpx.Client(timeout=30.0, follow_redirects=True) as http:
            for term in terms:
                sections = set()
                for subject in subjects:
                    sections |= fetch_class_list(http, term, subject)
                    time.sleep(REQUEST_GAP)
                for department, number, name in sections:
                    course_id = course_ids.get((department, number))
                    if course_id is not None:
                        key = (course_id, name)
                        latest[key] = max(latest.get(key, 0), term)
                print(f"  {term}: {len(sections)} course/instructor pairs")

        print(f"{len(latest)} instructor rows for {len({cid for cid, _ in latest})} courses")
        if args.dry_run or not latest:
            return
        session.exec(delete(CourseInstructor))
        session.add_all(CourseInstructor(course_id=cid, name=name, term_code=term) for (cid, name), term in latest.items())
        session.commit()
        print("Done.")


if __name__ == "__main__":
    main()
