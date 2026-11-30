"""
Unit tests for Course service (business logic layer).
These tests mock the repository to test service logic in isolation —
duplicate detection, exception handling, validation, and delegation behavior.
"""

import pytest
from unittest.mock import MagicMock
from app.models.schema import Course
from app.services.course_service import CourseService
from app.schemas.course import CourseCreate, CourseUpdate
from app.exceptions.exceptions import (
    EntityNotFoundException,
    UnprocessableContentException,
    InvalidOperationException,
)


@pytest.fixture
def mock_repo():
    return MagicMock()


@pytest.fixture
def course_service(mock_repo):
    return CourseService(mock_repo)


# ---- Create ----

def test_create_course_success(course_service, mock_repo):
    """Service should create a course when no duplicate exists."""
    mock_repo.getCourseByNum.return_value = None
    mock_repo.createCourse.return_value = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )

    data = CourseCreate(
        department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )
    result = course_service.createCourse(data)

    assert result.id == 1
    assert result.department == "CS"
    mock_repo.getCourseByNum.assert_called_once_with("CS", 1410)
    mock_repo.createCourse.assert_called_once()


def test_create_course_duplicate_raises(course_service, mock_repo):
    """Service should raise if department + course_number already exists."""
    mock_repo.getCourseByNum.return_value = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )

    data = CourseCreate(
        department="CS", course_number=1410,
        name="Duplicate", credits=3.0, description="Already exists"
    )

    with pytest.raises(UnprocessableContentException):
        course_service.createCourse(data)

    mock_repo.createCourse.assert_not_called()


# ---- Get by ID ----

def test_get_course_by_id_found(course_service, mock_repo):
    """Service should return the course when it exists."""
    mock_repo.getCourseById.return_value = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )

    result = course_service.getCourseById(1)

    assert result.department == "CS"
    assert result.course_number == 1410
    mock_repo.getCourseById.assert_called_once_with(1)


def test_get_course_by_id_not_found(course_service, mock_repo):
    """Service should raise EntityNotFoundException when course doesn't exist."""
    mock_repo.getCourseById.return_value = None

    with pytest.raises(EntityNotFoundException):
        course_service.getCourseById(9999)


# ---- Get by Department + Number ----

def test_get_course_by_num_found(course_service, mock_repo):
    """Service should return the course when dept + number matches."""
    mock_repo.getCourseByNum.return_value = Course(
        id=2, department="CS", course_number=2420,
        name="Data Structures", credits=3.0, description="Arrays, trees"
    )

    result = course_service.getCourseByNum("CS", 2420)

    assert result.name == "Data Structures"
    mock_repo.getCourseByNum.assert_called_once_with("CS", 2420)


def test_get_course_by_num_not_found(course_service, mock_repo):
    """Service should raise UnprocessableContentException when not found."""
    mock_repo.getCourseByNum.return_value = None

    with pytest.raises(UnprocessableContentException):
        course_service.getCourseByNum("CS", 9999)


# ---- Get by Department ----

def test_get_courses_by_department(course_service, mock_repo):
    """Service should delegate to repository."""
    mock_repo.getCoursesByDepartment.return_value = [
        Course(id=1, department="CS", course_number=1410, name="Intro", credits=3.0, description=""),
        Course(id=2, department="CS", course_number=2420, name="DS", credits=3.0, description=""),
    ]

    result = course_service.getCoursesByDepartment("CS")

    assert len(result) == 2
    mock_repo.getCoursesByDepartment.assert_called_once_with("CS")


def test_get_courses_by_department_empty(course_service, mock_repo):
    """Service should return empty list when department has no courses."""
    mock_repo.getCoursesByDepartment.return_value = []

    result = course_service.getCoursesByDepartment("HIST")

    assert result == []


# ---- Search ----

def test_search_courses(course_service, mock_repo):
    """Service should delegate search to repository."""
    mock_repo.searchCourses.return_value = [
        Course(id=2, department="CS", course_number=2420, name="Data Structures", credits=3.0, description="Arrays")
    ]

    result = course_service.searchCourses("Data", "CS", 10)

    assert len(result) == 1
    assert result[0].name == "Data Structures"
    mock_repo.searchCourses.assert_called_once_with("Data", "CS", 10)


def test_search_courses_no_results(course_service, mock_repo):
    """Service should return empty list when nothing matches."""
    mock_repo.searchCourses.return_value = []

    result = course_service.searchCourses("nonexistent")

    assert result == []


# ---- Update ----

def test_update_course_success(course_service, mock_repo):
    """Service should update fields and delegate to repository."""
    existing = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )
    mock_repo.getCourseById.return_value = existing
    mock_repo.updateCourse.return_value = existing

    data = CourseUpdate(name="Introduction to Computer Science")
    result = course_service.updateCourse(1, data)

    mock_repo.updateCourse.assert_called_once()
    assert existing.name == "Introduction to Computer Science"


def test_update_course_not_found(course_service, mock_repo):
    """Service should raise EntityNotFoundException when course doesn't exist."""
    mock_repo.getCourseById.return_value = None

    data = CourseUpdate(name="New Name")

    with pytest.raises(EntityNotFoundException):
        course_service.updateCourse(9999, data)

    mock_repo.updateCourse.assert_not_called()


def test_update_course_duplicate_dept_number(course_service, mock_repo):
    """Service should raise if updating department+number would create a duplicate."""
    existing = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )
    duplicate = Course(
        id=2, department="CS", course_number=2420,
        name="Data Structures", credits=3.0, description="Arrays"
    )
    mock_repo.getCourseById.return_value = existing
    mock_repo.getCourseByNum.return_value = duplicate

    data = CourseUpdate(department="CS", course_number=2420)

    with pytest.raises(UnprocessableContentException):
        course_service.updateCourse(1, data)

    mock_repo.updateCourse.assert_not_called()


def test_update_course_same_dept_number_no_conflict(course_service, mock_repo):
    """Service should allow update when dept+number doesn't change."""
    existing = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )
    mock_repo.getCourseById.return_value = existing
    mock_repo.updateCourse.return_value = existing

    data = CourseUpdate(name="Updated Name")
    result = course_service.updateCourse(1, data)

    mock_repo.updateCourse.assert_called_once()
    # getCourseByNum should NOT be called since dept/number didn't change
    mock_repo.getCourseByNum.assert_not_called()


# ---- Delete ----

def test_delete_course_success(course_service, mock_repo):
    """Service should delete when course exists."""
    mock_repo.getCourseById.return_value = Course(
        id=1, department="CS", course_number=1410,
        name="Intro to CS", credits=3.0, description="Fundamentals"
    )
    mock_repo.deleteCourse.return_value = True

    result = course_service.deleteCourse(1)

    assert result is True
    mock_repo.deleteCourse.assert_called_once_with(1)


def test_delete_course_not_found(course_service, mock_repo):
    """Service should raise EntityNotFoundException when course doesn't exist."""
    mock_repo.getCourseById.return_value = None

    with pytest.raises(EntityNotFoundException):
        course_service.deleteCourse(9999)

    mock_repo.deleteCourse.assert_not_called()


# ---- Prerequisites ----

def test_add_prerequisite_success(course_service, mock_repo):
    """Service should add prereq when both courses exist and no circular dependency."""
    course = Course(id=1, department="CS", course_number=2420, name="DS", credits=3.0, description="")
    prereq = Course(id=2, department="CS", course_number=1410, name="Intro", credits=3.0, description="")

    mock_repo.getCourseById.side_effect = lambda cid: course if cid == 1 else prereq if cid == 2 else None
    mock_repo.getPrerequisites.return_value = []

    course_service.addPrerequisites(1, 2)

    mock_repo.addPrereq.assert_called_once_with(1, 2)


def test_add_prerequisite_self_raises(course_service, mock_repo):
    """Service should raise if a course is set as its own prerequisite."""
    with pytest.raises(InvalidOperationException):
        course_service.addPrerequisites(1, 1)

    mock_repo.addPrereq.assert_not_called()


def test_add_prerequisite_course_not_found(course_service, mock_repo):
    """Service should raise if the course doesn't exist."""
    mock_repo.getCourseById.return_value = None

    with pytest.raises(EntityNotFoundException):
        course_service.addPrerequisites(9999, 1)

    mock_repo.addPrereq.assert_not_called()


def test_add_prerequisite_prereq_not_found(course_service, mock_repo):
    """Service should raise if the prerequisite course doesn't exist."""
    course = Course(id=1, department="CS", course_number=2420, name="DS", credits=3.0, description="")
    mock_repo.getCourseById.side_effect = lambda cid: course if cid == 1 else None

    with pytest.raises(EntityNotFoundException):
        course_service.addPrerequisites(1, 9999)

    mock_repo.addPrereq.assert_not_called()


def test_add_prerequisite_circular_raises(course_service, mock_repo):
    """Service should raise if adding would create a circular dependency."""
    course = Course(id=1, department="CS", course_number=2420, name="DS", credits=3.0, description="")
    prereq = Course(id=2, department="CS", course_number=1410, name="Intro", credits=3.0, description="")

    mock_repo.getCourseById.side_effect = lambda cid: course if cid == 1 else prereq if cid == 2 else None
    # prereq (id=2) already requires course (id=1), so adding 1->2 would be circular
    mock_repo.getPrerequisites.return_value = [course]

    with pytest.raises(InvalidOperationException):
        course_service.addPrerequisites(1, 2)

    mock_repo.addPrereq.assert_not_called()


def test_get_prerequisites_success(course_service, mock_repo):
    """Service should return prerequisites when course exists."""
    mock_repo.getCourseById.return_value = Course(
        id=1, department="CS", course_number=2420, name="DS", credits=3.0, description=""
    )
    mock_repo.getPrerequisites.return_value = [
        Course(id=2, department="CS", course_number=1410, name="Intro", credits=3.0, description="")
    ]

    result = course_service.getPrerequisites(1)

    assert len(result) == 1
    assert result[0].course_number == 1410


def test_get_prerequisites_course_not_found(course_service, mock_repo):
    """Service should raise if the course doesn't exist."""
    mock_repo.getCourseById.return_value = None

    with pytest.raises(EntityNotFoundException):
        course_service.getPrerequisites(9999)


# -------------------- getPrerequisiteGroups --------------------

def test_get_prerequisite_groups_groups_alternatives(course_service, mock_repo):
    from types import SimpleNamespace as NS
    mock_repo.getCourseById.return_value = NS(id=1)
    mock_repo.getPrerequisiteLinks.return_value = [
        (NS(department="CS", course_number=1400), NS(group_id=0, is_corequisite=False)),
        (NS(department="CS", course_number=1420), NS(group_id=0, is_corequisite=False)),
        (NS(department="MATH", course_number=1210), NS(group_id=1, is_corequisite=True)),
    ]

    assert course_service.getPrerequisiteGroups(1) == [
        {"courses": ["CS 1400", "CS 1420"], "corequisite": False},
        {"courses": ["MATH 1210"], "corequisite": True},
    ]


def test_get_prerequisite_groups_unknown_course(course_service, mock_repo):
    mock_repo.getCourseById.return_value = None
    with pytest.raises(EntityNotFoundException):
        course_service.getPrerequisiteGroups(99)

