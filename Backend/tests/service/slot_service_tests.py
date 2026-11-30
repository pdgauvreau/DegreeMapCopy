"""
SlotService against real (SQLite) repositories. Plan 1 has Fall 2026 and
Spring 2027; the fixture courses are CS 1410, CS 2420, MATH 1210 and CS 3500.
"""

import pytest

from app.exceptions.exceptions import EntityNotFoundException, InvalidOperationException
from app.models.schema import PlanProgram, RequirementCategory, RequirementCategoryCourse, SemesterSlot
from app.repositories.course_repository import CourseRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.repositories.semester_repository import SemesterRepository
from app.services.semester_service import SemesterService
from app.services.slot_service import SlotService


@pytest.fixture
def service(session):
    sem_repo, course_repo = SemesterRepository(session), CourseRepository(session)
    return SlotService(sem_repo, course_repo, PlanRepository(session),
                       RequirementCategoryRepository(session), SemesterService(sem_repo, course_repo))


@pytest.fixture
def plan(setup_semesters, setup_courses, session):
    fall, spring = setup_semesters[0], setup_semesters[1]
    intro, ds, calc, software = setup_courses

    def slot(label, semester=fall):
        s = SemesterSlot(semester_id=semester.id, label=label, credits=3.0)
        session.add(s)
        session.commit()
        return s

    def gen_ed(course, *codes):
        course.attributes = list(codes)
        session.add(course)
        session.commit()

    return {"plan_id": fall.plan_id, "fall": fall, "spring": spring, "slot": slot, "gen_ed": gen_ed,
            "intro": intro, "ds": ds, "calc": calc, "software": software,
            "sem_repo": SemesterRepository(session), "session": session}


def test_gen_ed_options_match_designation(service, plan):
    plan["gen_ed"](plan["calc"], "QL", "DV")
    plan["gen_ed"](plan["intro"], "HF")
    slot = plan["slot"]("Gen Ed (DV)")

    options = service.get_options(slot.id)

    assert [c.id for c in options["courses"]] == [plan["calc"].id]
    assert "DV" in options["description"]


def test_level_limit(service, plan):
    plan["gen_ed"](plan["software"], "IR")      # CS 3500
    plan["gen_ed"](plan["intro"], "IR")         # CS 1410
    slot = plan["slot"]("Gen Ed (IR, 3000+)")

    assert [c.id for c in service.get_options(slot.id)["courses"]] == [plan["software"].id]


def test_options_leave_out_planned_courses(service, plan):
    plan["gen_ed"](plan["calc"], "DV")
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["calc"].id)
    slot = plan["slot"]("Gen Ed (DV)")

    assert service.get_options(slot.id)["courses"] == []


def test_category_options_come_from_the_plans_programs(service, plan, setup_programs):
    session = plan["session"]
    program = setup_programs[0]
    category = RequirementCategory(name="CS Electives", program_id=program.id, required_credits=15)
    session.add(category)
    session.commit()
    session.add(RequirementCategoryCourse(requirement_category_id=category.id, course_id=plan["software"].id))
    session.add(PlanProgram(plan_id=plan["plan_id"], program_id=program.id))
    session.commit()
    slot = plan["slot"]("CS Elective")

    assert [c.id for c in service.get_options(slot.id)["courses"]] == [plan["software"].id]


def test_category_without_a_list_says_to_search(service, plan):
    slot = plan["slot"]("CS Elective")    # the plan has no programs

    options = service.get_options(slot.id)

    assert options["courses"] == []
    assert "Search the catalog" in options["description"]


def test_fill_places_course_and_removes_slot(service, plan):
    slot = plan["slot"]("Free Elective, if needed")

    service.fill(slot.id, plan["calc"].id)

    assert plan["calc"].id in plan["sem_repo"].getCoursesForSemester(plan["fall"].id)
    assert plan["sem_repo"].getSlotById(slot.id) is None


def test_fill_checks_prereqs_and_keeps_slot_on_failure(service, plan):
    CourseRepository(plan["session"]).addPrereq(plan["ds"].id, plan["intro"].id)
    slot = plan["slot"]("CS Elective")

    with pytest.raises(InvalidOperationException, match="CS 1410"):
        service.fill(slot.id, plan["ds"].id)

    assert plan["sem_repo"].getSlotById(slot.id) is not None


def test_fill_with_prereq_confirmation(service, plan):
    CourseRepository(plan["session"]).addPrereq(plan["ds"].id, plan["intro"].id)
    slot = plan["slot"]("CS Elective")

    service.fill(slot.id, plan["ds"].id, ignore_prereqs=True)

    assert plan["sem_repo"].getPrereqConfirmedCourses(plan["plan_id"]) == [(plan["fall"].id, plan["ds"].id)]


def test_delete_slot(service, plan):
    slot = plan["slot"]("Free Elective, if needed")

    service.delete(slot.id)

    assert plan["sem_repo"].getSlotById(slot.id) is None
    with pytest.raises(EntityNotFoundException):
        service.delete(slot.id)


def test_semesters_list_their_slots(plan):
    plan["slot"]("Gen Ed (DV)")
    plan["slot"]("CS Elective", plan["spring"])
    service = SemesterService(plan["sem_repo"], CourseRepository(plan["session"]))

    by_id = {s["id"]: s for s in service.get_semesters_with_courses(plan["plan_id"])}

    assert [s["label"] for s in by_id[plan["fall"].id]["slots"]] == ["Gen Ed (DV)"]
    assert [s["label"] for s in by_id[plan["spring"].id]["slots"]] == ["CS Elective"]


def test_deleting_semester_deletes_its_slots(plan):
    slot_id = plan["slot"]("Gen Ed (DV)").id

    plan["sem_repo"].deleteSemester(plan["fall"].id)

    assert plan["sem_repo"].getSlotById(slot_id) is None


def test_options_leave_out_transfer_credit(service, plan, setup_users):
    from app.models.schema import Plan
    from app.repositories.user_repository import UserRepository
    plan["gen_ed"](plan["calc"], "DV")
    owner = plan["session"].get(Plan, plan["plan_id"]).user_id
    UserRepository(plan["session"]).addTransferCredit(owner, plan["calc"].id)
    slot = plan["slot"]("Gen Ed (DV)")

    assert service.get_options(slot.id)["courses"] == []
