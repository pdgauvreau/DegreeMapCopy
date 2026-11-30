"""
Term-offering warnings in SemesterService, run against real (SQLite)
repositories. The plan has Fall 2026 and Spring 2027 semesters.
"""

import pytest

from app.models.enums import Term
from app.models.schema import Semester
from app.repositories.course_repository import CourseRepository
from app.repositories.semester_repository import SemesterRepository
from app.services.semester_service import SemesterService


@pytest.fixture
def service(session):
    return SemesterService(SemesterRepository(session), CourseRepository(session))


@pytest.fixture
def plan(setup_semesters, setup_courses, session):
    fall, spring = setup_semesters[0], setup_semesters[1]

    def offered(course, text):
        course.terms_offered = text
        session.add(course)
        session.commit()
        return course

    return {
        "plan_id": fall.plan_id, "fall": fall, "spring": spring,
        "courses": setup_courses, "offered": offered,
        "sem_repo": SemesterRepository(session), "session": session,
    }


def test_no_warning_when_offered_that_term(service, plan):
    course = plan["offered"](plan["courses"][0], "Fall and Spring")
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)

    assert service.get_term_warnings(plan["plan_id"]) == []


def test_warns_when_not_offered_that_term(service, plan):
    course = plan["offered"](plan["courses"][0], "Spring")
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)

    assert service.get_term_warnings(plan["plan_id"]) == [
        {"semester_id": plan["fall"].id, "course_id": course.id, "terms_offered": "Spring"}
    ]


def test_warning_follows_the_course_between_semesters(service, plan):
    course = plan["offered"](plan["courses"][0], "Spring")
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, course.id)

    assert service.get_term_warnings(plan["plan_id"]) == []


def test_odd_even_year_uses_the_semesters_year(service, plan):
    # Fall 2026 is an even year
    even = plan["offered"](plan["courses"][0], "Fall Even Year")
    odd = plan["offered"](plan["courses"][1], "Fall Odd Year")
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, even.id)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, odd.id)

    assert [w["course_id"] for w in service.get_term_warnings(plan["plan_id"])] == [odd.id]


def test_no_warning_when_offering_unknown(service, plan):
    course = plan["courses"][0]          # terms_offered left unset
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, course.id)

    assert service.get_term_warnings(plan["plan_id"]) == []


def test_no_warning_in_unsure_semester(service, plan):
    unsure = Semester(plan_id=plan["plan_id"], term=Term.UNSURE, year=2027, title="Unsure")
    plan["session"].add(unsure)
    plan["session"].commit()
    course = plan["offered"](plan["courses"][0], "Spring")
    plan["sem_repo"].addCourseToSemester(unsure.id, course.id)

    assert service.get_term_warnings(plan["plan_id"]) == []


def test_add_course_is_not_blocked_by_offering(service, plan):
    course = plan["offered"](plan["courses"][0], "Spring")

    service.add_course_to_semester(plan["fall"].id, course.id)

    assert course.id in plan["sem_repo"].getCoursesForSemester(plan["fall"].id)
