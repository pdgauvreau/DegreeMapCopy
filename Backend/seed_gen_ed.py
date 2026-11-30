"""
Fill courses.attributes (gen-ed and bachelor's designations) from the catalog.

Run from Backend/, after sql/2026-10-01_add_course_attributes.sql has added
the column:

    uv run python seed_gen_ed.py --dry-run   # show what would change
    uv run python seed_gen_ed.py

Only the attributes column is written; nothing else in the database changes.
seed_db.py fills the same column when it seeds courses, so a fresh database
doesn't need this. It exists to backfill a database seeded before the column.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import update  # noqa: E402
from sqlmodel import Session, create_engine, select  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.models.schema import Course  # noqa: E402
from gen_ed_codes import gen_ed_codes  # noqa: E402

COURSES_FILE = Path(__file__).parent.parent / "output" / "courses.json"


def main() -> None:
    ap = argparse.ArgumentParser(description="Backfill courses.attributes from the catalog.")
    ap.add_argument("--dry-run", action="store_true", help="Report changes without writing them.")
    args = ap.parse_args()

    catalog = {
        (row["department"], int(row["course_number"])): gen_ed_codes(row.get("gen_ed"))
        for row in json.loads(COURSES_FILE.read_text(encoding="utf-8"))
    }

    engine = create_engine(Settings().database_url, echo=False)
    with Session(engine) as session:
        changes = []
        for course in session.exec(select(Course)).all():
            codes = catalog.get((course.department, course.course_number))
            if codes is not None and list(course.attributes or []) != codes:
                changes.append({"id": course.id, "attributes": codes})

        tally = Counter(code for row in changes for code in row["attributes"])
        print(f"{len(changes)} courses to update")
        for code, n in sorted(tally.items()):
            print(f"  {code}: {n}")

        if args.dry_run or not changes:
            return
        session.execute(update(Course), changes, execution_options={"synchronize_session": False})
        session.commit()
        print("Done.")


if __name__ == "__main__":
    main()
