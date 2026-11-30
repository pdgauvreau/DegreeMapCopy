"""
Load the premade plans (data/premade_plans.json) into the suggested-plan tables.

The app reads pre-made plans from degree_programs, plan_templates and plan_template_items
(GET /plans/templates, and POST /plans/ with template_id copies one into a student's plan).
This script fills those tables from the JSON:

    degree_programs      one row per program, e.g. DS -> "Data Science"
    plan_templates       one row per plan: duration, track, semester count, credits, source
    plan_template_items  one row per course (kind "course", copied into new plans) or open
                         slot (kind "placeholder", e.g. Gen Ed, left for the student)

It replaces the templates of every program in the JSON, so it is safe to re-run. Nothing
is saved if a course is missing from the catalog.

Run from Backend/, after seed_db.py (courses and programs must already exist):
    uv run python seed_premade_plans.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from sqlmodel import Session, create_engine, delete, select  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.models.enums import ProgramType  # noqa: E402
from app.models.schema import (  # noqa: E402
    Course,
    DegreeProgram,
    PlanTemplate,
    PlanTemplateItem,
    Program,
)

PLANS_FILE = Path(__file__).parent / "data" / "premade_plans.json"

# e.g. "DS-Plan-4year.pdf (Track B, updated Summer 2024)"
SOURCE_PATTERN = re.compile(r"^(?P<file>.+?) \(Track (?P<track>\w+), updated (?P<updated>.+)\)$")


def program_code(name: str) -> str:
    """"Data Science" -> "DS", "Computer Science" -> "CS"."""
    return "".join(word[0] for word in name.split()).upper()


def slot_category(label: str) -> str:
    """"Math/Science Elective" -> "math_science_elective"."""
    label = re.sub(r",?\s*if needed$", "", label, flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def delete_templates(session: Session, code: str) -> None:
    template_ids = session.exec(select(PlanTemplate.id).where(PlanTemplate.program_code == code)).all()
    if template_ids:
        session.exec(delete(PlanTemplateItem).where(PlanTemplateItem.template_id.in_(template_ids)))
        session.exec(delete(PlanTemplate).where(PlanTemplate.id.in_(template_ids)))
        session.flush()


def load_plan(session: Session, spec: dict) -> list[str]:
    """Adds one plan's template and items. Returns course codes missing from the catalog."""
    program = session.exec(
        select(Program).where(Program.name == spec["program"], Program.type == ProgramType.MAJOR)
    ).first()
    if program is None:
        raise SystemExit(f"  ERROR: major '{spec['program']}' not in programs. Run seed_db.py first.")

    source = SOURCE_PATTERN.match(spec["source"])
    if source is None:
        raise SystemExit(f"  ERROR: can't read file/track/date from source '{spec['source']}'.")

    code = program_code(program.name)
    degree = session.get(DegreeProgram, code)
    if degree is None:
        session.add(DegreeProgram(code=code, name=program.name, catalog_program_name=program.name))
    else:
        # catalog_program_name must equal Program.name: the new-plan form matches on it
        degree.catalog_program_name = program.name
    session.flush()

    semester_count = len(spec["semesters"])
    template = PlanTemplate(
        program_code=code,
        duration=f"{semester_count / 2:g}",
        track=source["track"],
        track_description=spec.get(
            "track_description", f"Track {source['track']} from the School of Computing's suggested plan"
        ),
        semester_count=semester_count,
        stated_total_credits=0,       # set below once the items are summed
        computed_total_credits=0.0,
        source_file=source["file"],
        source_updated=source["updated"],
    )
    session.add(template)
    session.flush()

    missing: list[str] = []
    total = 0.0
    for semester_index, sem in enumerate(spec["semesters"], start=1):
        order = 0
        for course_code in sem["courses"]:
            dept, num = course_code.rsplit(" ", 1)
            course = session.exec(
                select(Course).where(Course.department == dept, Course.course_number == int(num))
            ).first()
            if course is None:
                missing.append(course_code)
                continue
            order += 1
            total += course.credits
            session.add(PlanTemplateItem(
                template_id=template.id,
                semester_index=semester_index,
                year_index=sem["year_index"],
                term=sem["term"],
                sort_order=order,
                kind="course",
                display_label=course_code,
                credits=course.credits,
                course_code=course_code,
                department=course.department,
                course_number=course.course_number,
                course_title=course.name,
            ))
        for slot in sem.get("slots", []):
            order += 1
            optional = "if needed" in slot["label"].lower()
            if not optional:
                total += slot["credits"]
            session.add(PlanTemplateItem(
                template_id=template.id,
                semester_index=semester_index,
                year_index=sem["year_index"],
                term=sem["term"],
                sort_order=order,
                kind="placeholder",
                display_label=slot["label"],
                credits=slot["credits"],
                placeholder_category=slot_category(slot["label"]),
                is_optional=optional,
            ))

    # The stated total is the one printed on the PDF; without it, fall back to the computed one
    template.computed_total_credits = total
    template.stated_total_credits = spec.get("stated_total_credits", round(total))
    session.flush()
    print(f"  {spec['name']}: template {template.id} ({code}, {template.duration} yr, "
          f"Track {template.track}), {semester_count} semesters, {total:g} credits")
    return missing


def load_all(session: Session, data: dict) -> None:
    """Replaces the templates of every program in `data`. Commits only if every course exists."""
    for name in {spec["program"] for spec in data["plans"]}:
        delete_templates(session, program_code(name))

    missing: list[str] = []
    for spec in data["plans"]:
        missing += load_plan(session, spec)
    if missing:
        session.rollback()
        raise SystemExit(f"  ERROR: courses not in catalog: {sorted(set(missing))}. Nothing was saved.")
    session.commit()


def main() -> None:
    data = json.loads(PLANS_FILE.read_text())
    engine = create_engine(Settings().database_url)

    print("-- Premade plans --")
    with Session(engine) as session:
        load_all(session, data)
    print("Done.")


if __name__ == "__main__":
    main()
