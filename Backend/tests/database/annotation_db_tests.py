import pytest

from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
from app.models.enums import Term
from app.models.schema import Semester, SemesterCourse
from app.services.annotation_service import (
    AnnotationService, make_advisor_token, plan_id_from_advisor_token,
)


@pytest.fixture
def service(session):
    return AnnotationService(session)


@pytest.fixture
def semester(session, setup_plans, setup_courses):
    sem = Semester(plan_id=setup_plans[0].id, title="Fall 2026", term=Term.FALL, year=2026)
    session.add(sem)
    session.commit()
    session.add(SemesterCourse(semester_id=sem.id, course_id=setup_courses[0].id))
    session.commit()
    return sem


def test_advisor_token_round_trips():
    token, _ = make_advisor_token(42)
    assert plan_id_from_advisor_token(token) == 42


def test_a_garbage_token_is_not_found():
    with pytest.raises(EntityNotFoundException):
        plan_id_from_advisor_token("not-a-token")


def test_notes_on_the_plan_a_semester_and_a_course(service, semester, setup_plans, setup_courses):
    plan_id = setup_plans[0].id
    service.add(plan_id, None, None, "Dr. Lee", "Looks good overall")
    service.add(plan_id, semester.id, None, "Dr. Lee", "Heavy semester")
    service.add(plan_id, semester.id, setup_courses[0].id, "Dr. Lee", "Recommend CS 4150 before this")
    notes = service.list_for_student(plan_id, setup_plans[0].user_id)
    assert [(n.semester_id, n.course_id) for n in notes] == [
        (None, None), (semester.id, None), (semester.id, setup_courses[0].id),
    ]


def test_a_course_not_in_that_semester_is_refused(service, semester, setup_plans, setup_courses):
    with pytest.raises(EntityNotFoundException):
        service.add(setup_plans[0].id, semester.id, setup_courses[1].id, "Dr. Lee", "Hm")


def test_a_semester_of_another_plan_is_refused(service, semester, setup_plans):
    with pytest.raises(EntityNotFoundException):
        service.add(setup_plans[1].id, semester.id, None, "Dr. Lee", "Hm")


def test_blank_notes_are_refused(service, setup_plans):
    with pytest.raises(UnprocessableContentException):
        service.add(setup_plans[0].id, None, None, "  ", "text")


def test_new_notes_count_until_the_student_opens_the_plan(service, setup_plans):
    plan = setup_plans[0]
    service.add(plan.id, None, None, "Dr. Lee", "One")
    service.add(plan.id, None, None, "Dr. Lee", "Two")
    assert service.unseen_counts(plan.user_id) == [{"plan_id": plan.id, "count": 2}]
    service.mark_seen(plan.id, plan.user_id)
    assert service.unseen_counts(plan.user_id) == []


def test_only_the_owner_reads_or_resolves(service, setup_plans, setup_users):
    plan = setup_plans[0]
    note = service.add(plan.id, None, None, "Dr. Lee", "One")
    with pytest.raises(EntityNotFoundException):
        service.list_for_student(plan.id, setup_users[1].id)
    with pytest.raises(EntityNotFoundException):
        service.set_resolved(plan.id, note.id, True, setup_users[1].id)
    assert service.set_resolved(plan.id, note.id, True, plan.user_id).resolved


def test_deleting_a_note_of_another_plan_is_refused(service, setup_plans):
    note = service.add(setup_plans[0].id, None, None, "Dr. Lee", "One")
    with pytest.raises(EntityNotFoundException):
        service.delete(setup_plans[1].id, note.id)
    service.delete(setup_plans[0].id, note.id)
    assert service.list_for_plan(setup_plans[0].id) == []
