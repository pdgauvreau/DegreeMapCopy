"""
Prerequisite checks in SemesterService, run against real (SQLite) repositories
so the ordering and grouping rules are exercised end to end.
"""

import pytest

from app.exceptions.exceptions import InvalidOperationException, EntityNotFoundException
from app.repositories.course_repository import CourseRepository
from app.repositories.semester_repository import SemesterRepository
from app.services.semester_service import SemesterService


@pytest.fixture
def service(session):
    return SemesterService(SemesterRepository(session), CourseRepository(session))


@pytest.fixture
def plan(setup_semesters, setup_courses, session):
    # Fall 2026 (earlier) and Spring 2027 (later), both in plan 1
    fall, spring = setup_semesters[0], setup_semesters[1]
    intro, data_structures, calc, software = setup_courses
    return {
        "plan_id": fall.plan_id,
        "fall": fall, "spring": spring,
        "intro": intro, "ds": data_structures, "calc": calc, "software": software,
        "sem_repo": SemesterRepository(session),
        "course_repo": CourseRepository(session),
    }


def test_no_issues_when_prereq_in_earlier_semester(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["ds"].id)

    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_issue_when_prereq_missing_from_plan(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    # Written directly to the repo, as if the prereq were removed afterwards
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["ds"].id)

    assert service.get_prereq_issues(plan["plan_id"]) == [
        {"semester_id": plan["spring"].id, "course_id": plan["ds"].id, "missing": ["CS 1410"]}
    ]


def test_issue_when_prereq_in_same_or_later_semester(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["ds"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["intro"].id)

    issues = service.get_prereq_issues(plan["plan_id"])
    assert [(i["course_id"], i["missing"]) for i in issues] == [(plan["ds"].id, ["CS 1410"])]


def test_or_group_satisfied_by_any_member(service, plan):
    repo = plan["course_repo"]
    repo.addPrereq(plan["software"].id, plan["intro"].id, group_id=1)
    repo.addPrereq(plan["software"].id, plan["calc"].id, group_id=1)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["calc"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["software"].id)

    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_or_group_reported_together_when_unmet(service, plan):
    repo = plan["course_repo"]
    repo.addPrereq(plan["software"].id, plan["intro"].id, group_id=1)
    repo.addPrereq(plan["software"].id, plan["calc"].id, group_id=1)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["software"].id)

    [issue] = service.get_prereq_issues(plan["plan_id"])
    assert sorted(issue["missing"][0].split(" or ")) == ["CS 1410", "MATH 1210"]


def test_add_course_still_rejects_unmet_prereq(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)

    with pytest.raises(InvalidOperationException, match="CS 1410"):
        service.add_course_to_semester(plan["spring"].id, plan["ds"].id)


def test_add_course_allows_met_prereq(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["intro"].id)

    service.add_course_to_semester(plan["spring"].id, plan["ds"].id)
    assert plan["ds"].id in plan["sem_repo"].getCoursesForSemester(plan["spring"].id)


# -- "I meet this course's prerequisites" ------------------------------------
# The fixtures mirror the catalog: CS 2420 needs CS 1410, and CS 3500 needs
# CS 1410 and CS 2420.

def _real_prereqs(plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["course_repo"].addPrereq(plan["software"].id, plan["intro"].id, group_id=0)
    plan["course_repo"].addPrereq(plan["software"].id, plan["ds"].id, group_id=1)


def test_confirmed_course_is_placed_and_not_flagged(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)

    service.add_course_to_semester(plan["spring"].id, plan["ds"].id, ignore_prereqs=True)

    assert plan["ds"].id in plan["sem_repo"].getCoursesForSemester(plan["spring"].id)
    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_confirmed_prereqs_count_for_later_courses(service, plan):
    _real_prereqs(plan)
    # Student says they meet CS 2420's prerequisites; CS 1410 is not in the plan
    service.add_course_to_semester(plan["fall"].id, plan["ds"].id, ignore_prereqs=True)

    # CS 3500 needs CS 1410 and CS 2420: both count as met in a later semester
    service.add_course_to_semester(plan["spring"].id, plan["software"].id)

    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_confirmed_prereqs_dont_count_before_that_semester(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["course_repo"].addPrereq(plan["software"].id, plan["intro"].id)
    service.add_course_to_semester(plan["spring"].id, plan["ds"].id, ignore_prereqs=True)

    # CS 1410 was only vouched for as of Spring, not the Fall before it
    with pytest.raises(InvalidOperationException, match="CS 1410"):
        service.add_course_to_semester(plan["fall"].id, plan["software"].id)


def test_confirmation_doesnt_cover_unrelated_prereqs(service, plan):
    _real_prereqs(plan)
    plan["course_repo"].addPrereq(plan["software"].id, plan["calc"].id, group_id=2)
    service.add_course_to_semester(plan["fall"].id, plan["ds"].id, ignore_prereqs=True)

    # MATH 1210 isn't a prerequisite of CS 2420, so confirming CS 2420 doesn't cover it
    with pytest.raises(InvalidOperationException, match="MATH 1210"):
        service.add_course_to_semester(plan["spring"].id, plan["software"].id)


def test_removing_confirmed_course_removes_its_credit(service, plan):
    _real_prereqs(plan)
    service.add_course_to_semester(plan["fall"].id, plan["ds"].id, ignore_prereqs=True)
    service.add_course_to_semester(plan["spring"].id, plan["software"].id)

    service.remove_course_from_semester(plan["fall"].id, plan["ds"].id)

    # Already-placed CS 3500 is flagged again...
    [issue] = service.get_prereq_issues(plan["plan_id"])
    assert issue["course_id"] == plan["software"].id
    assert set(issue["missing"]) == {"CS 1410", "CS 2420"}
    # ...and re-adding CS 2420 normally doesn't bring the confirmation back
    service.remove_course_from_semester(plan["spring"].id, plan["software"].id)
    with pytest.raises(InvalidOperationException, match="CS 1410"):
        service.add_course_to_semester(plan["fall"].id, plan["ds"].id)


# -------------------- move_course_to_semester --------------------

def test_move_course_between_semesters(service, plan):
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["intro"].id)

    service.move_course_to_semester(plan["fall"].id, plan["spring"].id, plan["intro"].id)

    assert plan["sem_repo"].getCoursesForSemester(plan["fall"].id) == []
    assert plan["sem_repo"].getCoursesForSemester(plan["spring"].id) == [plan["intro"].id]


def test_move_course_rejects_unmet_prereq_and_leaves_course_in_place(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["ds"].id)

    # Moving DS into Fall would put it alongside its prereq, not after it
    with pytest.raises(InvalidOperationException, match="CS 1410"):
        service.move_course_to_semester(plan["spring"].id, plan["fall"].id, plan["ds"].id)

    assert plan["sem_repo"].getCoursesForSemester(plan["spring"].id) == [plan["ds"].id]


def test_move_course_override_skips_prereq_check(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["ds"].id)

    service.move_course_to_semester(plan["spring"].id, plan["fall"].id, plan["ds"].id, ignore_prereqs=True)

    assert plan["sem_repo"].getCoursesForSemester(plan["fall"].id) == [plan["ds"].id]


def test_move_course_later_flags_dependents_instead_of_blocking(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["ds"].id)

    service.move_course_to_semester(plan["fall"].id, plan["spring"].id, plan["intro"].id)

    assert [i["course_id"] for i in service.get_prereq_issues(plan["plan_id"])] == [plan["ds"].id]


def test_move_course_not_in_source_semester(service, plan):
    with pytest.raises(EntityNotFoundException):
        service.move_course_to_semester(plan["fall"].id, plan["spring"].id, plan["intro"].id)


def test_move_course_to_missing_semester(service, plan):
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["intro"].id)

    with pytest.raises(EntityNotFoundException):
        service.move_course_to_semester(plan["fall"].id, 9999, plan["intro"].id)


def test_move_keeps_prereq_confirmation(service, plan):
    _real_prereqs(plan)
    service.add_course_to_semester(plan["fall"].id, plan["ds"].id, ignore_prereqs=True)

    # Moved without the override: the confirmation comes along, so no error or flag
    service.move_course_to_semester(plan["fall"].id, plan["spring"].id, plan["ds"].id)

    assert plan["sem_repo"].getPrereqConfirmedCourses(plan["plan_id"]) == [(plan["spring"].id, plan["ds"].id)]
    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_move_with_override_confirms_prereqs(service, plan):
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    plan["sem_repo"].addCourseToSemester(plan["spring"].id, plan["ds"].id)

    service.move_course_to_semester(plan["spring"].id, plan["fall"].id, plan["ds"].id, ignore_prereqs=True)

    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_move_counts_confirmed_prereqs(service, plan):
    _real_prereqs(plan)
    service.add_course_to_semester(plan["fall"].id, plan["ds"].id, ignore_prereqs=True)
    plan["sem_repo"].addCourseToSemester(plan["fall"].id, plan["software"].id)

    # CS 3500 into Spring, after confirmed CS 2420: CS 1410 counts as met
    service.move_course_to_semester(plan["fall"].id, plan["spring"].id, plan["software"].id)

    assert service.get_prereq_issues(plan["plan_id"]) == []


# -- Transfer credit counts as taken before every semester --------------------

def test_transfer_credit_satisfies_prereqs(service, plan, session):
    from app.repositories.user_repository import UserRepository
    from app.models.schema import Plan
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    owner = session.get(Plan, plan["plan_id"]).user_id
    UserRepository(session).addTransferCredit(owner, plan["intro"].id)   # CS 1410 by transfer

    service.add_course_to_semester(plan["fall"].id, plan["ds"].id)       # CS 2420 in the first semester

    assert service.get_prereq_issues(plan["plan_id"]) == []


def test_another_users_transfer_credit_doesnt_count(service, plan, session, setup_users):
    from app.repositories.user_repository import UserRepository
    plan["course_repo"].addPrereq(plan["ds"].id, plan["intro"].id)
    UserRepository(session).addTransferCredit(setup_users[1].id, plan["intro"].id)

    with pytest.raises(InvalidOperationException, match="CS 1410"):
        service.add_course_to_semester(plan["fall"].id, plan["ds"].id)
