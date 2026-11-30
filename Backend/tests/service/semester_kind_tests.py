"""
Study abroad and gap semesters in SemesterService, run against real (SQLite)
repositories. The plan has Fall 2026 and Spring 2027 semesters.
"""

import pytest

from app.exceptions.exceptions import UnprocessableContentException
from app.models.enums import SemesterKind, Term
from app.models.schema import SemesterSlot
from app.repositories.course_repository import CourseRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.semester_repository import SemesterRepository
from app.schemas.semester import SemesterCreate
from app.services.semester_service import SemesterService


@pytest.fixture
def service(session):
    return SemesterService(SemesterRepository(session), CourseRepository(session))


@pytest.fixture
def plan(setup_semesters, setup_courses, session):
    fall, spring = setup_semesters[0], setup_semesters[1]
    return {"plan_id": fall.plan_id, "fall": fall, "spring": spring,
            "courses": setup_courses, "sem_repo": SemesterRepository(session), "session": session}


# -------------------- creating and changing kinds --------------------

def test_new_semesters_are_regular(service, plan):
    sem = service.create_semester(SemesterCreate(plan_id=plan["plan_id"], title="Summer 2027",
                                                 term=Term.SUMMER, year=2027))
    assert sem.kind == "regular" and sem.note is None


def test_create_a_gap_semester_with_a_note(service, plan):
    sem = service.create_semester(SemesterCreate(plan_id=plan["plan_id"], title="Summer 2027",
                                                 term=Term.SUMMER, year=2027,
                                                 kind=SemesterKind.GAP, note="  Internship at Adobe  "))
    assert sem.kind == "gap" and sem.note == "Internship at Adobe"


def test_make_a_semester_study_abroad(service, plan):
    sem = service.set_kind(plan["fall"].id, SemesterKind.ABROAD, "Utah Asia Campus, Korea")
    assert sem.kind == "abroad" and sem.note == "Utah Asia Campus, Korea"


def test_a_blank_note_is_cleared(service, plan):
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, "Korea")
    assert service.set_kind(plan["fall"].id, SemesterKind.ABROAD, "   ").note is None


def test_a_semester_with_courses_cannot_become_a_gap(service, plan):
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["courses"][0].id)

    with pytest.raises(UnprocessableContentException, match="courses first"):
        service.set_kind(plan["fall"].id, SemesterKind.GAP, None)


def test_a_semester_with_open_slots_cannot_become_a_gap(service, plan):
    plan["session"].add(SemesterSlot(semester_id=plan["fall"].id, label="Gen Ed (DV)", credits=3))
    plan["session"].commit()

    with pytest.raises(UnprocessableContentException):
        service.set_kind(plan["fall"].id, SemesterKind.GAP, None)


def test_an_empty_semester_can_become_a_gap(service, plan):
    assert service.set_kind(plan["spring"].id, SemesterKind.GAP, "Co-op").kind == "gap"


# -------------------- gap semesters have no classes --------------------

def test_cannot_add_a_course_to_a_gap_semester(service, plan):
    service.set_kind(plan["spring"].id, SemesterKind.GAP, None)

    with pytest.raises(UnprocessableContentException, match="gap semester"):
        service.add_course_to_semester(plan["spring"].id, plan["courses"][0].id)
    assert plan["sem_repo"].getCoursesForSemester(plan["spring"].id) == []


def test_cannot_move_a_course_into_a_gap_semester(service, plan):
    course = plan["courses"][0]
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)
    service.set_kind(plan["spring"].id, SemesterKind.GAP, None)

    with pytest.raises(UnprocessableContentException, match="gap semester"):
        service.move_course_to_semester(plan["fall"].id, plan["spring"].id, course.id)
    assert plan["sem_repo"].getCoursesForSemester(plan["fall"].id) == [course.id]


# -------------------- study abroad --------------------

def test_add_placeholder_credits_abroad(service, plan):
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, None)

    first = service.add_placeholder(plan["fall"].id, " Abroad elective ", 3)
    second = service.add_placeholder(plan["fall"].id, "Korean language", 4)

    assert (first.label, first.credits, first.is_placeholder) == ("Abroad elective", 3, True)
    assert second.sort_order > first.sort_order


def test_placeholders_are_only_for_study_abroad(service, plan):
    with pytest.raises(UnprocessableContentException, match="study abroad"):
        service.add_placeholder(plan["fall"].id, "Abroad elective", 3)


def test_no_term_warnings_abroad(service, plan):
    course = plan["courses"][0]
    course.terms_offered = "Spring"
    plan["session"].add(course)
    plan["session"].commit()
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)
    assert len(service.get_term_warnings(plan["plan_id"])) == 1

    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, None)

    assert service.get_term_warnings(plan["plan_id"]) == []


def test_semesters_list_their_kind_and_placeholders(service, plan):
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, "Korea")
    service.add_placeholder(plan["fall"].id, "Abroad elective", 3)

    fall = next(s for s in service.get_semesters_with_courses(plan["plan_id"]) if s["id"] == plan["fall"].id)

    assert fall["kind"] == "abroad" and fall["note"] == "Korea"
    assert [(s["label"], s["is_placeholder"]) for s in fall["slots"]] == [("Abroad elective", True)]


def test_duplicate_keeps_kinds_and_placeholders(service, plan):
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, "Korea")
    service.add_placeholder(plan["fall"].id, "Abroad elective", 3)
    service.set_kind(plan["spring"].id, SemesterKind.GAP, "Co-op")

    copy = PlanRepository(plan["session"]).duplicatePlan(plan["plan_id"], "copy")

    sems = {s["title"]: s for s in service.get_semesters_with_courses(copy.id)}
    assert (sems["Fall 2026"]["kind"], sems["Fall 2026"]["note"]) == ("abroad", "Korea")
    assert [s["is_placeholder"] for s in sems["Fall 2026"]["slots"]] == [True]
    assert sems["Spring 2027"]["kind"] == "gap"


def test_a_placeholder_is_filled_by_searching(service, plan, session):
    from unittest.mock import MagicMock
    from app.services.slot_service import SlotService
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, None)
    slot = service.add_placeholder(plan["fall"].id, "Abroad elective", 3)
    slots = SlotService(plan["sem_repo"], CourseRepository(session), MagicMock(), MagicMock(), service)

    options = slots.get_options(slot.id)
    assert options["courses"] == [] and "U course" in options["description"]

    slots.fill(slot.id, plan["courses"][0].id, ignore_prereqs=True)
    assert plan["sem_repo"].getCoursesForSemester(plan["fall"].id) == [plan["courses"][0].id]
    assert plan["sem_repo"].getSlotById(slot.id) is None


# -------------------- study abroad approval --------------------

def test_approve_a_study_abroad_course(service, plan):
    course = plan["courses"][0]
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, None)

    service.set_abroad_approved(plan["fall"].id, course.id, True)
    fall = next(s for s in service.get_semesters_with_courses(plan["plan_id"]) if s["id"] == plan["fall"].id)
    assert fall["approved_courses"] == [course.id]

    service.set_abroad_approved(plan["fall"].id, course.id, False)
    fall = next(s for s in service.get_semesters_with_courses(plan["plan_id"]) if s["id"] == plan["fall"].id)
    assert fall["approved_courses"] == []


def test_approval_is_only_for_study_abroad(service, plan):
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["courses"][0].id)
    with pytest.raises(UnprocessableContentException, match="study abroad"):
        service.set_abroad_approved(plan["fall"].id, plan["courses"][0].id, True)


def test_approving_a_course_not_in_the_semester(service, plan):
    from app.exceptions.exceptions import EntityNotFoundException
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, None)
    with pytest.raises(EntityNotFoundException):
        service.set_abroad_approved(plan["fall"].id, plan["courses"][0].id, True)


def test_moving_a_course_out_clears_its_approval(service, plan):
    course = plan["courses"][0]
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)
    service.set_kind(plan["fall"].id, SemesterKind.ABROAD, None)
    service.set_abroad_approved(plan["fall"].id, course.id, True)
    service.set_kind(plan["spring"].id, SemesterKind.ABROAD, None)

    service.move_course_to_semester(plan["fall"].id, plan["spring"].id, course.id, ignore_prereqs=True)

    assert plan["sem_repo"].getAbroadApprovedCourses(plan["plan_id"]) == []
