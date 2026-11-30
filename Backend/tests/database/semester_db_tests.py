from app.models.schema import Semester, SemesterCourse
from app.models.enums import Term
from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
import pytest
from sqlmodel import select


def test_create_semester_success(semester_repo, setup_plans):
    plan = setup_plans[0]

    semester = Semester(
        plan_id=plan.id,
        term=Term.FALL,
        year=2026,
        title="Fall 2026"
    )

    result = semester_repo.createSemester(semester)

    assert result.id is not None
    assert result.plan_id == plan.id
    assert result.term == Term.FALL
    assert result.year == 2026
    assert result.title == "Fall 2026"


def test_create_semester_plan_not_found(semester_repo):
    semester = Semester(
        plan_id=999,
        term=Term.FALL,
        year=2026,
        title="Fall 2026"
    )

    with pytest.raises(EntityNotFoundException):
        semester_repo.createSemester(semester)

def test_create_multiple_semesters_same_plan(semester_repo, setup_plans, session):
    plan = setup_plans[0]

    s1 = Semester(plan_id=plan.id, term=Term.FALL, year=2026, title="Fall 2026")
    s2 = Semester(plan_id=plan.id, term=Term.SPRING, year=2027, title="Spring 2027")

    semester_repo.createSemester(s1)
    semester_repo.createSemester(s2)

    semesters = session.exec(
        select(Semester).where(Semester.plan_id == plan.id)
    ).all()

    assert len(semesters) == 2

def test_create_semester_isolated(semester_repo, setup_plans, session):
    plan1 = setup_plans[0]
    plan2 = setup_plans[1]

    semester = Semester(
        plan_id=plan1.id,
        term=Term.FALL,
        year=2026,
        title="Fall 2026"
    )

    semester_repo.createSemester(semester)

    semesters_plan1 = session.exec(
        select(Semester).where(Semester.plan_id == plan1.id)
    ).all()

    semesters_plan2 = session.exec(
        select(Semester).where(Semester.plan_id == plan2.id)
    ).all()

    assert len(semesters_plan1) == 1
    assert len(semesters_plan2) == 0

def test_get_semester_by_id_success(semester_repo, setup_semesters):
    semester = setup_semesters[0]

    result = semester_repo.getSemesterById(semester.id)

    assert result is not None
    assert result.id == semester.id
    assert result.title == semester.title

def test_get_semester_by_id_not_found(semester_repo):
    result = semester_repo.getSemesterById(999)
    assert result is None

def test_get_semesters_by_plan_id_success(semester_repo, setup_semesters):
    s1 = setup_semesters[0]
    s2 = setup_semesters[1]

    result = semester_repo.getSemestersByPlanId(s1.plan_id)

    assert len(result) == 2
    assert {s.id for s in result} == {s1.id, s2.id}

def test_get_semesters_by_plan_id_isolated(semester_repo, setup_semesters):
    s1 = setup_semesters[0]
    s3 = setup_semesters[2]

    result = semester_repo.getSemestersByPlanId(s1.plan_id)

    assert all(s.plan_id == s1.plan_id for s in result)
    assert s3.id not in [s.id for s in result]

def test_get_semesters_by_plan_id_empty(semester_repo, setup_plans):
    plan = setup_plans[0]
    result = semester_repo.getSemestersByPlanId(plan.id)
    assert result == []

def test_update_semester_success(semester_repo, setup_semesters):
    semester = setup_semesters[0]

    updated = Semester(
        id=semester.id,
        plan_id=semester.plan_id,
        term=Term.SPRING,
        year=2027,
        title="Updated Title"
    )

    result = semester_repo.updateSemester(updated)

    assert result.id == semester.id
    assert result.title == "Updated Title"
    assert result.term == Term.SPRING
    assert result.year == 2027


def test_update_semester_not_found(semester_repo):
    updated = Semester(
        id=999,
        plan_id=1,
        term=Term.FALL,
        year=2026,
        title="Does not exist"
    )

    with pytest.raises(EntityNotFoundException):
        semester_repo.updateSemester(updated)

def test_update_semester_persisted(semester_repo, setup_semesters, session):
    semester = setup_semesters[0]

    updated = Semester(
        id=semester.id,
        plan_id=semester.plan_id,
        term=Term.SPRING,
        year=2027,
        title="Updated Title"
    )

    semester_repo.updateSemester(updated)

    db_semester = session.get(Semester, semester.id)

    assert db_semester.title == "Updated Title"
    assert db_semester.term == Term.SPRING
    assert db_semester.year == 2027

def test_delete_semester_success(semester_repo, setup_semesters, session):
    semester = setup_semesters[0]
    result = semester_repo.deleteSemester(semester.id)

    assert result is True
    assert session.get(Semester, semester.id) is None

def test_delete_semester_not_found(semester_repo):
    result = semester_repo.deleteSemester(999)
    assert result is False

def test_delete_semester_isolated(semester_repo, setup_semesters, session):
    s1 = setup_semesters[0]
    s2 = setup_semesters[1]

    semester_repo.deleteSemester(s1.id)

    assert session.get(Semester, s1.id) is None
    assert session.get(Semester, s2.id) is not None

def test_delete_semester_removes_semester_courses(semester_repo, setup_semesters, session):
    semester = setup_semesters[0]

    sc = SemesterCourse(semester_id=semester.id, course_id=1)
    session.add(sc)
    session.commit()

    semester_repo.deleteSemester(semester.id)

    result = session.exec(
        select(SemesterCourse).where(SemesterCourse.semester_id == semester.id)
    ).all()

    assert result == []

def test_delete_semester_return_value(semester_repo, setup_semesters):
    semester = setup_semesters[0]

    assert semester_repo.deleteSemester(semester.id) is True
    assert semester_repo.deleteSemester(semester.id) is False

def test_add_course_to_semester_success(session, semester_repo, setup_semesters, setup_courses_for_semester):
    semester = setup_semesters[0]
    course = setup_courses_for_semester[0]

    semester_repo.addCourseToSemester(semester.id, course.id)

    result = session.get(SemesterCourse, (semester.id, course.id))
    assert result is not None
    assert result.semester_id == semester.id
    assert result.course_id == course.id

def test_add_course_to_semester_course_not_found(session, semester_repo, setup_semesters):
    semester = setup_semesters[0]
    with pytest.raises(EntityNotFoundException):
        semester_repo.addCourseToSemester(semester.id, 999)

def test_add_course_to_semester_semester_not_found(session, semester_repo, setup_courses_for_semester):
    course = setup_courses_for_semester[0]
    with pytest.raises(EntityNotFoundException):
        semester_repo.addCourseToSemester(999, course.id)

def test_add_course_to_semester_duplicate(session, semester_repo, setup_semesters, setup_courses_for_semester):
    semester = setup_semesters[0]
    course = setup_courses_for_semester[0]

    semester_repo.addCourseToSemester(semester.id, course.id)

    with pytest.raises(UnprocessableContentException):
        semester_repo.addCourseToSemester(semester.id, course.id)

def test_add_course_already_in_another_semester_same_plan(session, semester_repo, setup_semesters, setup_courses_for_semester):
    s1 = setup_semesters[0]
    s2 = setup_semesters[1]
    course = setup_courses_for_semester[0]

    # Add the course to s1 first
    semester_repo.addCourseToSemester(s1.id, course.id)

    # Attempting to add the same course to s2 (same plan) should raise
    with pytest.raises(UnprocessableContentException):
        semester_repo.addCourseToSemester(s2.id, course.id)

def test_remove_course_from_semester_success(session, semester_repo, setup_semesters, setup_courses_for_semester):
    semester = setup_semesters[0]
    course = setup_courses_for_semester[0]

    semester_repo.addCourseToSemester(semester.id, course.id)
    result = semester_repo.removeCourseFromSemester(semester.id, course.id)

    assert result is True
    association = session.get(SemesterCourse, (semester.id, course.id))
    assert association is None

def test_remove_course_from_semester_not_found(session, semester_repo, setup_semesters, setup_courses_for_semester):
    semester = setup_semesters[0]
    course = setup_courses_for_semester[0]

    result = semester_repo.removeCourseFromSemester(semester.id, course.id)
    assert result is False

def test_remove_course_from_semester_twice(session, semester_repo, setup_semesters, setup_courses_for_semester):
    semester = setup_semesters[0]
    course = setup_courses_for_semester[0]

    semester_repo.addCourseToSemester(semester.id, course.id)

    first = semester_repo.removeCourseFromSemester(semester.id, course.id)
    second = semester_repo.removeCourseFromSemester(semester.id, course.id)

    assert first is True
    assert second is False

def test_remove_course_from_semester_invalid_ids(session, semester_repo):
    result = semester_repo.removeCourseFromSemester(999, 999)
    assert result is False

def test_get_courses_for_semester_success(
    session, semester_repo, setup_semesters, setup_courses_for_semester
):
    semester = setup_semesters[0]
    c1, c2 = setup_courses_for_semester

    semester_repo.addCourseToSemester(semester.id, c1.id)
    semester_repo.addCourseToSemester(semester.id, c2.id)

    result = semester_repo.getCoursesForSemester(semester.id)

    assert set(result) == {c1.id, c2.id}

def test_get_courses_for_empty_semester(session, semester_repo, setup_semesters):
    semester = setup_semesters[0]

    result = semester_repo.getCoursesForSemester(semester.id)
    assert result == []


def test_get_courses_for_semester_not_found(semester_repo):
    with pytest.raises(EntityNotFoundException):
        semester_repo.getCoursesForSemester(999)

def test_get_courses_for_correct_semester_only(
    session, semester_repo, setup_semesters, setup_courses_for_semester
):
    s1 = setup_semesters[0]
    s2 = setup_semesters[1]
    c1, c2 = setup_courses_for_semester

    semester_repo.addCourseToSemester(s1.id, c1.id)
    semester_repo.addCourseToSemester(s2.id, c2.id)

    result = semester_repo.getCoursesForSemester(s1.id)

    assert result == [c1.id]


def test_get_planned_course_ids_by_plan_id_collects_courses_from_all_semesters(
    semester_repo, setup_semesters, setup_courses_for_semester
):
    first_semester = setup_semesters[0]
    second_semester = setup_semesters[1]
    first_course, second_course = setup_courses_for_semester

    semester_repo.addCourseToSemester(first_semester.id, first_course.id)
    semester_repo.addCourseToSemester(second_semester.id, second_course.id)

    result = semester_repo.getPlannedCourseIdsByPlanId(first_semester.plan_id)

    assert isinstance(result, set)
    assert result == {first_course.id, second_course.id}


def test_get_planned_course_ids_by_plan_id_excludes_courses_from_other_plans(
    semester_repo, setup_semesters, setup_courses_for_semester
):
    semester_in_first_plan = setup_semesters[0]
    semester_in_second_plan = setup_semesters[2]
    course_in_first_plan, course_in_second_plan = setup_courses_for_semester

    semester_repo.addCourseToSemester(
        semester_in_first_plan.id,
        course_in_first_plan.id,
    )
    semester_repo.addCourseToSemester(
        semester_in_second_plan.id,
        course_in_second_plan.id,
    )

    result = semester_repo.getPlannedCourseIdsByPlanId(
        semester_in_first_plan.plan_id
    )

    assert result == {course_in_first_plan.id}


def test_get_planned_course_ids_by_plan_id_returns_empty_set_for_empty_plan(
    semester_repo, setup_plans
):
    plan_without_courses = setup_plans[2]

    result = semester_repo.getPlannedCourseIdsByPlanId(plan_without_courses.id)

    assert result == set()


def test_get_planned_course_ids_by_plan_id_raises_when_plan_not_found(
    semester_repo,
):
    with pytest.raises(EntityNotFoundException):
        semester_repo.getPlannedCourseIdsByPlanId(999)


def test_create_semester_with_courses(semester_repo, setup_plans, setup_courses_for_semester, session):
    plan = setup_plans[0]
    course_ids = [c.id for c in setup_courses_for_semester[:2]]

    result = semester_repo.createSemesterWithCourses(
        Semester(plan_id=plan.id, term=Term.FALL, year=2026, title="Fall 2026"), course_ids
    )

    assert result.id is not None
    assert sorted(semester_repo.getCoursesForSemester(result.id)) == sorted(course_ids)


def test_create_semester_with_courses_plan_not_found(semester_repo):
    with pytest.raises(EntityNotFoundException):
        semester_repo.createSemesterWithCourses(
            Semester(plan_id=999, term=Term.FALL, year=2026), []
        )


# -------------------- Unscheduled holding tray --------------------

def test_delete_semester_moves_courses_to_tray(semester_repo, setup_semesters, setup_courses_for_semester):
    fall = setup_semesters[0]
    course = setup_courses_for_semester[0]
    semester_repo.addCourseToSemester(fall.id, course.id, prereqs_confirmed=True)
    plan_id = fall.plan_id

    semester_repo.deleteSemester(fall.id)

    assert semester_repo.getUnscheduledCourseIds(plan_id) == [course.id]


def test_placing_a_tray_course_takes_it_out_of_the_tray(semester_repo, setup_semesters, setup_courses_for_semester):
    fall, spring = setup_semesters[0], setup_semesters[1]
    course = setup_courses_for_semester[0]
    semester_repo.addCourseToSemester(fall.id, course.id)
    semester_repo.deleteSemester(fall.id)

    semester_repo.addCourseToSemester(spring.id, course.id)

    assert semester_repo.getUnscheduledCourseIds(spring.plan_id) == []
    assert semester_repo.getCoursesForSemester(spring.id) == [course.id]


def test_remove_unscheduled_course(semester_repo, setup_semesters, setup_courses_for_semester):
    fall = setup_semesters[0]
    course = setup_courses_for_semester[0]
    semester_repo.addCourseToSemester(fall.id, course.id)
    semester_repo.deleteSemester(fall.id)

    assert semester_repo.removeUnscheduledCourse(fall.plan_id, course.id) is True
    assert semester_repo.removeUnscheduledCourse(fall.plan_id, course.id) is False
    assert semester_repo.getUnscheduledCourseIds(fall.plan_id) == []
