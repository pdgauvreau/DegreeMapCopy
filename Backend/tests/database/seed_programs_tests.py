"""seed_db.sync_categories makes a program's requirement categories match programs.json exactly."""
from sqlmodel import select

from app.models.schema import RequirementCategory, RequirementCategoryCourse
from seed_db import sync_categories


def _state(session, program):
    cats = session.exec(select(RequirementCategory).where(RequirementCategory.program_id == program.id)).all()
    out = {}
    for c in cats:
        ids = session.exec(select(RequirementCategoryCourse.course_id)
                           .where(RequirementCategoryCourse.requirement_category_id == c.id)).all()
        out[c.name] = (c.required_credits, sorted(ids))
    return out


def test_sync_adds_updates_removes(session, setup_programs, setup_courses):
    program = setup_programs[0]
    intro, ds, calc, software = setup_courses
    lookup = {(c.department, c.course_number): c.id for c in setup_courses}

    sync_categories(session, program, [
        {"name": "Old Group", "required_credits": 3, "courses": ["CS 1410"]},
        {"name": "Core", "required_credits": 6, "courses": ["CS 1410", "CS 2420"]},
    ], lookup)
    session.commit()

    sync_categories(session, program, [
        {"name": "Core", "required_credits": 7, "courses": ["CS 2420", "CS 3500", "XYZ 9999"]},
        {"name": "Math", "required_credits": 4, "courses": ["MATH 1210"]},
    ], lookup)
    session.commit()

    assert _state(session, program) == {
        "Core": (7.0, sorted([ds.id, software.id])),     # credits updated, CS 1410 unlinked, unknown code skipped
        "Math": (4.0, [calc.id]),                          # added
    }                                                      # "Old Group" removed


def test_sync_leaves_other_programs_alone(session, setup_programs, setup_courses):
    major, minor = setup_programs[0], setup_programs[1]
    lookup = {(c.department, c.course_number): c.id for c in setup_courses}
    sync_categories(session, minor, [{"name": "Minor Core", "required_credits": 3, "courses": ["CS 1410"]}], lookup)
    session.commit()

    sync_categories(session, major, [{"name": "Core", "required_credits": 3, "courses": ["CS 2420"]}], lookup)
    session.commit()

    assert list(_state(session, minor)) == ["Minor Core"]
