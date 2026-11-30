"""
DegreeMap Database Seeder (v2)
==============================
Loads the output of parse_catalog.py into the database.

WHAT WAS BROKEN IN v1 (read this before reviewing)
--------------------------------------------------
The schema has supported OR-groups since the spring:

    class CoursePrerequisite:
        group_id: int = Field(default=0)      # same group  = OR
        is_corequisite: bool = Field(default=False)

...and semester_service.py already reads them correctly. But v1 of this seeder
never set group_id, so every row landed in group 0. Because "same group = OR",
that meant **every prerequisite of every course was an alternative to every
other one**. CS 3500 would pass validation with MATH 1210 alone and no CS
courses at all. The engine was right; the data lied to it.

v1 also applied a rule it called "pure OR -> keep only the first course ref,"
which silently deleted real alternatives: "MATH 1050 OR 1060 OR 1080" became
"MATH 1050 required."

v2 writes one group per OR-clause, exactly as parse_catalog.py emits them.

WHAT THIS SCRIPT DOES
---------------------
    1. courses          from output/courses.json, with their gen-ed
                        designations (courses.attributes, see gen_ed_codes.py)
                        and the terms each is usually offered (courses.terms_offered)
    2. prerequisites    from output/prerequisites.json, with real group_ids
    3. programs and requirement categories from data/programs.json
       (a fresh clone otherwise demos with an empty sidebar)

HOW TO RUN (from Backend/)
--------------------------
    uv run python parse_catalog.py     # first, to regenerate output/
    uv run python seed_db.py           # then this

    Flags:
      --wipe-prereqs   delete existing prerequisite rows before inserting.
                       Use this whenever the parser changed, or you will be
                       mixing old bad edges with new good ones.
      --skip-programs  courses and prereqs only.

Requires Backend/.env with DATABASE_URL (copy .env.example; ask Hudson for the
password).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import insert, update  # noqa: E402
from sqlmodel import Session, SQLModel, create_engine, delete, select  # noqa: E402

from app.core.config import Settings  # noqa: E402
from gen_ed_codes import gen_ed_codes  # noqa: E402
from app.models.enums import ProgramType  # noqa: E402
from app.models.schema import (  # noqa: E402,F401  (import registers the tables)
    CompletedCourse,
    Course,
    CoursePrerequisite,
    Plan,
    PlanProgram,
    Program,
    RequirementCategory,
    RequirementCategoryCourse,
    Semester,
    SemesterCourse,
    User,
)

OUTPUT_DIR = Path(__file__).parent.parent / "output"
DATA_DIR = Path(__file__).parent / "data"
COURSES_FILE = OUTPUT_DIR / "courses.json"
PREREQS_FILE = OUTPUT_DIR / "prerequisites.json"
PROGRAMS_FILE = DATA_DIR / "programs.json"

CourseKey = tuple[str, int]

# Rows per INSERT statement. The seeder talks to Supabase over the network, so
# what costs time is the number of round trips, not the number of rows. Inserting
# one course at a time meant ~18,000 round trips and roughly half an hour;
# batching makes it about twenty round trips and a few seconds.
CHUNK = 1000


def _chunks(rows: list, size: int = CHUNK):
    for i in range(0, len(rows), size):
        yield rows[i:i + size]


def load_json(path: Path, required: bool = True) -> list | dict | None:
    if not path.exists():
        if not required:
            return None
        print(f"\nERROR: {path} not found.")
        print("Run `uv run python parse_catalog.py` first.")
        sys.exit(1)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ── COURSES ───────────────────────────────────────────────────────────────────

def seed_courses(session: Session, courses_data: list[dict]) -> dict[CourseKey, int]:
    print("\n-- Courses --")
    existing = {
        (c.department, c.course_number): c
        for c in session.exec(select(Course)).all()
    }

    to_insert: list[dict] = []
    to_update: list[dict] = []

    for row in courses_data:
        key: CourseKey = (row["department"], int(row["course_number"]))
        name = row.get("name") or f"{key[0]} {key[1]}"
        credits = float(row.get("credits") or 0.0)
        description = row.get("description") or ""
        attributes = gen_ed_codes(row.get("gen_ed"))
        # "-" in the export means the catalog doesn't say
        terms_offered = (row.get("terms_offered") or "").strip()
        terms_offered = None if terms_offered in ("", "-") else terms_offered

        course = existing.get(key)
        if course is None:
            to_insert.append({
                "department": key[0],
                "course_number": key[1],
                "name": name,
                "credits": credits,
                "description": description,
                "attributes": attributes,
                "terms_offered": terms_offered,
            })
            continue

        # Only overwrite a placeholder name; never clobber a human's edit.
        changes: dict = {}
        if course.name in ("", f"{key[0]} {key[1]}") and name != course.name:
            changes["name"] = name
        if credits and course.credits != credits:
            changes["credits"] = credits
        if description and not course.description:
            changes["description"] = description
        # Designations come only from the catalog, so it always wins
        if list(course.attributes or []) != attributes:
            changes["attributes"] = attributes
        # Offerings come only from the catalog, so it always wins
        if course.terms_offered != terms_offered:
            changes["terms_offered"] = terms_offered
        if changes:
            to_update.append({"id": course.id, **changes})

    for batch in _chunks(to_insert):
        session.execute(insert(Course), batch)

    # Grouped by which columns change, so each group is one executemany.
    #
    # These are "ORM bulk updates by primary key": each dict carries `id` plus
    # the columns to change, and SQLAlchemy builds the WHERE clause from the
    # primary key itself. Writing that WHERE by hand instead raises
    # "bulk synchronize of persistent objects not supported", because the
    # session is already holding those rows and cannot reconcile them.
    by_shape: dict[tuple, list[dict]] = defaultdict(list)
    for row in to_update:
        by_shape[tuple(sorted(k for k in row if k != "id"))].append(row)
    for _cols, rows in by_shape.items():
        for batch in _chunks(rows):
            session.execute(
                update(Course),
                batch,
                execution_options={"synchronize_session": False},
            )

    session.commit()

    id_lookup = {
        (c.department, c.course_number): c.id
        for c in session.exec(select(Course)).all()
    }

    placeholder = sum(1 for r in courses_data if not r.get("has_real_name"))
    print(f"  inserted {len(to_insert)}, updated {len(to_update)}, "
          f"already correct {len(courses_data) - len(to_insert) - len(to_update)}")
    if placeholder:
        print(f"  WARNING: {placeholder} courses still have a code as their name.")
        print("           This export has no title column. See parse_report.txt.")
    return id_lookup


# ── PREREQUISITES ─────────────────────────────────────────────────────────────

def seed_prerequisites(
    session: Session,
    prereq_rows: list[dict],
    id_lookup: dict[CourseKey, int],
    wipe: bool,
    include_low: bool = False,
) -> None:
    print("\n-- Prerequisites --")

    if wipe:
        removed = session.exec(select(CoursePrerequisite)).all()
        session.exec(delete(CoursePrerequisite))
        session.commit()
        print(f"  wiped {len(removed)} existing prerequisite rows")

    if prereq_rows and "group_index" not in prereq_rows[0]:
        print("\nERROR: prerequisites.json is in the old format (no group_index).")
        print("Re-run parse_catalog.py — this seeder needs v2 output.")
        sys.exit(1)

    if not include_low:
        before = len(prereq_rows)
        prereq_rows = [r for r in prereq_rows if r.get("confidence") != "low"]
        dropped = before - len(prereq_rows)
        if dropped:
            print(f"  skipped {dropped} low-confidence rows "
                  f"(pass --include-low-confidence to write them anyway)")

    # (course_id, prereq_id) -> row, so a duplicate pair keeps its first group.
    to_insert: dict[tuple[int, int], CoursePrerequisite] = {}
    skipped_missing = 0
    group_counts: dict[int, int] = defaultdict(int)

    for row in prereq_rows:
        c_key: CourseKey = (row["course_dept"], int(row["course_number"]))
        r_key: CourseKey = (row["requisite_dept"], int(row["requisite_number"]))
        if c_key not in id_lookup or r_key not in id_lookup:
            skipped_missing += 1
            continue
        c_id, r_id = id_lookup[c_key], id_lookup[r_key]
        if c_id == r_id:
            continue
        pair = (c_id, r_id)
        if pair in to_insert:
            continue
        to_insert[pair] = CoursePrerequisite(
            course_id=c_id,
            prerequisite_id=r_id,
            group_id=int(row["group_index"]),
            is_corequisite=bool(row.get("is_corequisite", False)),
        )
        group_counts[c_id] += 1

    already = {
        (p.course_id, p.prerequisite_id)
        for p in session.exec(select(CoursePrerequisite)).all()
    }
    rows_to_write = [
        {
            "course_id": obj.course_id,
            "prerequisite_id": obj.prerequisite_id,
            "group_id": obj.group_id,
            "is_corequisite": obj.is_corequisite,
        }
        for pair, obj in to_insert.items() if pair not in already
    ]
    duplicate = len(to_insert) - len(rows_to_write)
    for batch in _chunks(rows_to_write):
        session.execute(insert(CoursePrerequisite), batch)
    session.commit()
    inserted = len(rows_to_write)

    or_groups = len({
        (r["course_dept"], r["course_number"], r["group_index"])
        for r in prereq_rows if r.get("group_size", 1) > 1
    })
    coreqs = sum(1 for o in to_insert.values() if o.is_corequisite)
    print(f"  inserted {inserted}, duplicates skipped {duplicate}, "
          f"target course not in DB {skipped_missing}")
    print(f"  OR-groups written: {or_groups}   corequisite rows: {coreqs}")


# ── PROGRAMS ──────────────────────────────────────────────────────────────────

def seed_programs(session: Session, id_lookup: dict[CourseKey, int]) -> None:
    print("\n-- Programs and requirement categories --")
    data = load_json(PROGRAMS_FILE, required=False)
    if data is None:
        print(f"  {PROGRAMS_FILE} not found — skipping.")
        print("  Without this, the requirement sidebar renders empty on a fresh clone.")
        return

    if data.get("placeholder"):
        print("  NOTE: programs.json is marked placeholder:true.")
        print("        The numbers are a scaffold, NOT verified degree requirements.")
        print("        Do not demo this to advisors until it is checked and the flag removed.")

    for prog in data["programs"]:
        # Match on name AND type. A CS major and a CS minor share a name, so
        # matching on name alone attached the minor's requirement categories to
        # the major and left the minor empty.
        prog_type = ProgramType(prog["type"])
        existing = session.exec(
            select(Program).where(
                Program.name == prog["name"],
                Program.type == prog_type,
            )
        ).first()
        if existing:
            program = existing
            print(f"  {prog['name']} ({prog_type.value}): already present")
        else:
            program = Program(name=prog["name"], type=prog_type)
            session.add(program)
            session.flush()
            print(f"  {prog['name']} ({prog_type.value}): created")

        sync_categories(session, program, prog.get("categories", []), id_lookup)

    session.commit()


def sync_categories(session: Session, program: Program, categories: list[dict],
                    id_lookup: dict[CourseKey, int]) -> None:
    """
    Makes the program's requirement categories match `categories` exactly:
    adds missing ones, updates credit totals, removes categories no longer
    listed, and sets each category's courses to exactly the listed ones.
    (Adding only, as this used to, left renamed categories behind and
    double-counted them in the sidebar.)
    """
    wanted = {cat["name"]: cat for cat in categories}
    current = {c.name: c for c in session.exec(
        select(RequirementCategory).where(RequirementCategory.program_id == program.id)).all()}

    for name, category in current.items():
        if name not in wanted:
            session.exec(delete(RequirementCategoryCourse)
                         .where(RequirementCategoryCourse.requirement_category_id == category.id))
            session.delete(category)
            print(f"    {name}: removed (no longer listed)")
    session.flush()

    for name, cat in wanted.items():
        category = current.get(name)
        credits = float(cat["required_credits"])
        if category is None:
            category = RequirementCategory(program_id=program.id, name=name, required_credits=credits)
            session.add(category)
            session.flush()
        elif category.required_credits != credits:
            category.required_credits = credits
            session.add(category)

        want_ids, missing = set(), 0
        for code in cat.get("courses", []):
            dept, num = code.rsplit(" ", 1)
            key: CourseKey = (dept.strip().upper(), int(num))
            if key in id_lookup:
                want_ids.add(id_lookup[key])
            else:
                missing += 1
        have_ids = set(session.exec(
            select(RequirementCategoryCourse.course_id)
            .where(RequirementCategoryCourse.requirement_category_id == category.id)).all())
        if have_ids - want_ids:
            session.exec(delete(RequirementCategoryCourse).where(
                RequirementCategoryCourse.requirement_category_id == category.id,
                RequirementCategoryCourse.course_id.in_(have_ids - want_ids)))
        for course_id in want_ids - have_ids:
            session.add(RequirementCategoryCourse(requirement_category_id=category.id, course_id=course_id))
        note = f" ({missing} course codes not in catalog)" if missing else ""
        print(f"    {name}: {credits:g} credits, {len(want_ids)} courses "
              f"(+{len(want_ids - have_ids)} -{len(have_ids - want_ids)}){note}")


# ── SANITY CHECK ──────────────────────────────────────────────────────────────

def verify(session: Session, id_lookup: dict[CourseKey, int]) -> None:
    print("\n-- Sanity check --")
    print("  Groups joined by AND; alternatives inside a group joined by OR.\n")
    for dept, num in [("CS", 1410), ("CS", 2420), ("CS", 3500), ("CS", 3505),
                      ("CS", 4150), ("CS", 4400)]:
        key: CourseKey = (dept, num)
        if key not in id_lookup:
            print(f"  {dept} {num}: not in catalog")
            continue
        rows = session.exec(
            select(CoursePrerequisite).where(
                CoursePrerequisite.course_id == id_lookup[key]
            )
        ).all()
        if not rows:
            print(f"  {dept} {num}: (no prerequisites)")
            continue
        groups: dict[int, list[str]] = defaultdict(list)
        coreq: dict[int, bool] = {}
        for r in rows:
            p = session.get(Course, r.prerequisite_id)
            if p:
                groups[r.group_id].append(f"{p.department} {p.course_number}")
                coreq[r.group_id] = r.is_corequisite
        parts = []
        for gid in sorted(groups):
            inner = " OR ".join(sorted(groups[gid]))
            label = f"({inner})" if len(groups[gid]) > 1 else inner
            if coreq.get(gid):
                label += "*"
            parts.append(label)
        print(f"  {dept} {num}: {' AND '.join(parts)}")
    print("\n  * = corequisite, may be taken in the same semester")


# ── ENTRY POINT ───────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(description="Seed the DegreeMap database.")
    ap.add_argument("--wipe-prereqs", action="store_true",
                    help="Delete existing prerequisite rows first. Use after a parser change.")
    ap.add_argument("--skip-programs", action="store_true")
    ap.add_argument("--include-low-confidence", action="store_true",
                    help="Also write prerequisite rows the parser flagged 'low'. "
                         "Off by default: a wrong red card on a student's plan is "
                         "worse than a missing one. The skipped entries are listed "
                         "in output/parse_report.txt.")
    args = ap.parse_args()

    print("DegreeMap DB Seeder v2")
    print("=" * 50)

    courses_data = load_json(COURSES_FILE)
    prereq_rows = load_json(PREREQS_FILE)
    print(f"Loaded {len(courses_data)} courses, {len(prereq_rows)} prerequisite member rows")

    settings = Settings()
    engine = create_engine(settings.database_url, echo=False)
    SQLModel.metadata.create_all(engine)
    print("Connected; tables verified.")

    with Session(engine) as session:
        id_lookup = seed_courses(session, courses_data)
        seed_prerequisites(session, prereq_rows, id_lookup, args.wipe_prereqs,
                           include_low=args.include_low_confidence)
        if not args.skip_programs:
            seed_programs(session, id_lookup)
        verify(session, id_lookup)

    print("\nDone.")


if __name__ == "__main__":
    main()
