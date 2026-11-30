import pytest
from app.exceptions.exceptions import UnprocessableContentException, EntityNotFoundException


def test_create_semester_success(
    semester_service,
    mock_semester_repository,
    sample_semester_create,
    sample_semester):

    mock_semester_repository.getSemestersByPlanId.return_value = []
    mock_semester_repository.createSemester.return_value = sample_semester

    result = semester_service.create_semester(sample_semester_create)

    mock_semester_repository.getSemestersByPlanId.assert_called_once_with(
        sample_semester_create.plan_id
    )
    mock_semester_repository.createSemester.assert_called_once()

    assert result == sample_semester
    assert result.title == sample_semester_create.title
    assert result.year == sample_semester_create.year
    assert result.term == sample_semester_create.term
    assert result.plan_id == sample_semester_create.plan_id
    assert result.is_full_time == sample_semester_create.is_full_time

    created_semester = mock_semester_repository.createSemester.call_args.args[0]

    assert sample_semester_create.is_full_time is True
    assert created_semester.is_full_time is True


def test_create_semester_duplicate_raises_exception(
    semester_service,
    mock_semester_repository,
    sample_semester_create,
    sample_semester
):
    # Arrange: force duplicate
    sample_semester.term = sample_semester_create.term
    sample_semester.year = sample_semester_create.year

    mock_semester_repository.getSemestersByPlanId.return_value = [
        sample_semester
    ]

    with pytest.raises(UnprocessableContentException) as exc_info:
        semester_service.create_semester(sample_semester_create)

    mock_semester_repository.createSemester.assert_not_called()
    assert "duplicate_semester" in str(exc_info.value)


def test_create_semester_allows_same_term_different_year(
    semester_service,
    mock_semester_repository,
    sample_semester_create,
    sample_semesters_list,
    sample_semester
):
    # Arrange: same term, different year
    sample_semesters_list[0].term = sample_semester_create.term
    sample_semesters_list[0].year = sample_semester_create.year - 1

    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.createSemester.return_value = sample_semester

    # Act
    result = semester_service.create_semester(sample_semester_create)

    # Assert
    assert result == sample_semester
    mock_semester_repository.createSemester.assert_called_once()


def test_create_semester_allows_same_year_different_term(
    semester_service,
    mock_semester_repository,
    sample_semester_create,
    sample_semesters_list,
    sample_semester
):
    # Arrange: same year, different term
    sample_semesters_list[0].year = sample_semester_create.year
    sample_semesters_list[0].term = "DifferentTerm"

    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.createSemester.return_value = sample_semester

    # Act
    result = semester_service.create_semester(sample_semester_create)

    # Assert
    assert result == sample_semester
    mock_semester_repository.createSemester.assert_called_once()


def test_update_semester_success(
    semester_service,
    mock_semester_repository,
    sample_semester_update,
    sample_semester,
    sample_semesters_list,
):
    # Arrange
    mock_semester_repository.getSemesterById.return_value = sample_semester

    # Ensure no duplicates (same ID is allowed)
    sample_semesters_list[0].id = sample_semester_update.id
    sample_semesters_list[0].term = sample_semester_update.term
    sample_semesters_list[0].year = sample_semester_update.year
    sample_semesters_list[0].is_full_time = sample_semester_update.is_full_time

    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.updateSemester.return_value = sample_semester

    # Act
    result = semester_service.update_semester(sample_semester_update)

    # Assert
    mock_semester_repository.getSemesterById.assert_called_once_with(
        sample_semester_update.id
    )
    mock_semester_repository.getSemestersByPlanId.assert_called_once_with(
        sample_semester_update.plan_id
    )
    mock_semester_repository.updateSemester.assert_called_once()

    assert result == sample_semester

def test_create_semester_part_time(
    semester_service,
    mock_semester_repository,
    sample_semester_create,
):
    sample_semester_create.is_full_time = False
    mock_semester_repository.getSemestersByPlanId.return_value = []
    mock_semester_repository.createSemester.side_effect = lambda semester: semester

    result = semester_service.create_semester(sample_semester_create)

    assert result.is_full_time is False


def test_update_semester_not_found_raises_exception(
    semester_service,
    mock_semester_repository,
    sample_semester_update,
):
    # Arrange
    mock_semester_repository.getSemesterById.return_value = None

    # Act / Assert
    with pytest.raises(EntityNotFoundException):
        semester_service.update_semester(sample_semester_update)

    mock_semester_repository.updateSemester.assert_not_called()


def test_update_semester_duplicate_raises_exception(
    semester_service,
    mock_semester_repository,
    sample_semester_update,
    sample_semester,
):
    # Arrange
    mock_semester_repository.getSemesterById.return_value = sample_semester

    # Create a different semester with same term + year → duplicate
    duplicate_semester = sample_semester
    duplicate_semester.id = sample_semester_update.id + 1
    duplicate_semester.term = sample_semester_update.term
    duplicate_semester.year = sample_semester_update.year
    duplicate_semester.is_full_time = sample_semester_update.is_full_time

    mock_semester_repository.getSemestersByPlanId.return_value = [
        duplicate_semester
    ]

    # Act / Assert
    with pytest.raises(UnprocessableContentException) as exc_info:
        semester_service.update_semester(sample_semester_update)

    mock_semester_repository.updateSemester.assert_not_called()
    assert "duplicate_semester" in str(exc_info.value)


def test_update_semester_allows_same_term_different_year(
    semester_service,
    mock_semester_repository,
    sample_semester_update,
    sample_semester,
    sample_semesters_list,
):
    # Arrange
    mock_semester_repository.getSemesterById.return_value = sample_semester

    sample_semesters_list[0].id = 999  # different semester
    sample_semesters_list[0].term = sample_semester_update.term
    sample_semesters_list[0].year = sample_semester_update.year - 1
    sample_semesters_list[0].is_full_time = sample_semester_update.is_full_time

    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.updateSemester.return_value = sample_semester

    # Act
    result = semester_service.update_semester(sample_semester_update)

    # Assert
    assert result == sample_semester
    mock_semester_repository.updateSemester.assert_called_once()


def test_update_semester_allows_same_year_different_term(
    semester_service,
    mock_semester_repository,
    sample_semester_update,
    sample_semester,
    sample_semesters_list,
):
    # Arrange
    mock_semester_repository.getSemesterById.return_value = sample_semester

    sample_semesters_list[0].id = 999  # different semester
    sample_semesters_list[0].year = sample_semester_update.year
    sample_semesters_list[0].term = "DifferentTerm"
    sample_semesters_list[0].is_full_time = sample_semester_update.is_full_time

    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.updateSemester.return_value = sample_semester

    # Act
    result = semester_service.update_semester(sample_semester_update)

    # Assert
    assert result == sample_semester
    mock_semester_repository.updateSemester.assert_called_once()


def test_remove_course_from_semester_success(
    semester_service,
    mock_semester_repository,
):
    # Arrange
    semester_id = 1
    course_id = 100
    mock_semester_repository.removeCourseFromSemester.return_value = True

    # Act
    result = semester_service.remove_course_from_semester(
        semester_id, course_id
    )

    # Assert
    mock_semester_repository.removeCourseFromSemester.assert_called_once_with(
        semester_id, course_id
    )
    assert result is True


def test_remove_course_from_semester_not_found_raises_exception(
    semester_service,
    mock_semester_repository,
):
    # Arrange
    semester_id = 1
    course_id = 100
    mock_semester_repository.removeCourseFromSemester.return_value = False

    # Act / Assert
    with pytest.raises(EntityNotFoundException) as exc_info:
        semester_service.remove_course_from_semester(
            semester_id, course_id
        )

    mock_semester_repository.removeCourseFromSemester.assert_called_once_with(
        semester_id, course_id
    )
    assert "SemesterCourse" in str(exc_info.value)

def test_get_semesters_with_courses_success(
    semester_service,
    mock_semester_repository,
    sample_semesters_list,
):
    # Arrange
    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.getCourseIdsBySemesterForPlan.return_value = {
        sample_semesters_list[0].id: [1, 2, 3],
        sample_semesters_list[1].id: [4, 5],
    }

    # Act
    result = semester_service.get_semesters_with_courses(plan_id=10)

    # Assert
    mock_semester_repository.getSemestersByPlanId.assert_called_once_with(10)
    mock_semester_repository.getCourseIdsBySemesterForPlan.assert_called_once_with(10)   # one query, not one per semester

    assert result[0]["id"] == sample_semesters_list[0].id
    assert result[0]["courses"] == [1, 2, 3]
    assert result[1]["id"] == sample_semesters_list[1].id
    assert result[1]["courses"] == [4, 5]


def test_get_semesters_with_courses_empty_plan(
    semester_service,
    mock_semester_repository,
):
    # Arrange
    mock_semester_repository.getSemestersByPlanId.return_value = []

    # Act
    result = semester_service.get_semesters_with_courses(plan_id=10)

    # Assert
    mock_semester_repository.getSemestersByPlanId.assert_called_once_with(10)
    mock_semester_repository.getCourseIdsBySemesterForPlan.assert_not_called()
    assert result == []


def test_get_semesters_with_courses_no_courses_in_semester(
    semester_service,
    mock_semester_repository,
    sample_semesters_list,
):
    # Arrange
    mock_semester_repository.getSemestersByPlanId.return_value = sample_semesters_list
    mock_semester_repository.getCourseIdsBySemesterForPlan.return_value = {}

    # Act
    result = semester_service.get_semesters_with_courses(plan_id=10)

    # Assert
    assert result[0]["courses"] == []
    assert result[1]["courses"] == []


def test_get_semesters_with_courses_plan_not_found(
    semester_service,
    mock_semester_repository,
):
    # Arrange
    mock_semester_repository.getSemestersByPlanId.side_effect = EntityNotFoundException("Plan", 999)

    # Act / Assert
    with pytest.raises(EntityNotFoundException):
        semester_service.get_semesters_with_courses(plan_id=999)

    mock_semester_repository.getCoursesForSemester.assert_not_called()

def test_duplicate_semester_message_reads_like_a_term():
    from unittest.mock import MagicMock
    from app.services.semester_service import SemesterService
    from app.schemas.semester import SemesterCreate
    from app.models.schema import Semester
    from app.models.enums import Term
    repo = MagicMock()
    repo.getSemestersByPlanId.return_value = [Semester(id=1, plan_id=1, title="Fall 2026", term=Term.FALL, year=2026)]
    service = SemesterService(repo, MagicMock())
    with pytest.raises(UnprocessableContentException) as err:
        service.create_semester(SemesterCreate(plan_id=1, title="Fall 2026", term=Term.FALL, year=2026))
    assert "Fall 2026 already exists for this plan" in str(err.value.__dict__) + str(err.value)
