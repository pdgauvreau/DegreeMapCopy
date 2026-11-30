"""
Unit tests for RequirementCategory service (business logic layer).
These tests mock the repository to test service logic in isolation.
"""

import pytest
from unittest.mock import MagicMock
from app.models.schema import RequirementCategory
from app.services.requirement_category_service import RequirementCategoryService
from app.schemas.requirement_category import RequirementCategoryCreate, RequirementCategoryUpdate
from app.exceptions.exceptions import (
    EntityNotFoundException,
    UnprocessableContentException,
    InvalidOperationException,
)


@pytest.fixture
def mock_repo():
    return MagicMock()


@pytest.fixture
def category_service(mock_repo):
    return RequirementCategoryService(mock_repo)


# ---- Create ----

def test_create_category_success(category_service, mock_repo):
    """Service should create a category when no duplicate exists in that program."""
    mock_repo.getCategoriesByProgramId.return_value = []
    mock_repo.createCategory.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )

    data = RequirementCategoryCreate(program_id=1, name="Core CS Courses", required_credits=30.0)
    result = category_service.createCategory(data)

    assert result.id == 1
    assert result.name == "Core CS Courses"
    mock_repo.createCategory.assert_called_once()


def test_create_category_duplicate_raises(category_service, mock_repo):
    """Service should raise if a category with the same name already exists for this program."""
    mock_repo.getCategoriesByProgramId.return_value = [
        RequirementCategory(id=1, program_id=1, name="Core CS Courses", required_credits=30.0)
    ]

    data = RequirementCategoryCreate(program_id=1, name="Core CS Courses", required_credits=30.0)

    with pytest.raises(UnprocessableContentException):
        category_service.createCategory(data)

    mock_repo.createCategory.assert_not_called()


def test_create_category_same_name_different_program(category_service, mock_repo):
    """Service should allow same category name under a different program."""
    mock_repo.getCategoriesByProgramId.return_value = []
    mock_repo.createCategory.return_value = RequirementCategory(
        id=2, program_id=2, name="Core CS Courses", required_credits=24.0,
    )

    data = RequirementCategoryCreate(program_id=2, name="Core CS Courses", required_credits=24.0)
    result = category_service.createCategory(data)

    assert result.program_id == 2
    mock_repo.createCategory.assert_called_once()


# ---- Get by ID ----

def test_get_category_by_id_found(category_service, mock_repo):
    """Service should return the category when it exists."""
    mock_repo.getCategoryById.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )

    result = category_service.getCategoryById(1)

    assert result.name == "Core CS Courses"
    mock_repo.getCategoryById.assert_called_once_with(1)


def test_get_category_by_id_not_found(category_service, mock_repo):
    """Service should raise EntityNotFoundException when category doesn't exist."""
    mock_repo.getCategoryById.return_value = None

    with pytest.raises(EntityNotFoundException):
        category_service.getCategoryById(9999)


# ---- Get by Program ID ----

def test_get_categories_by_program_id(category_service, mock_repo):
    """Service should delegate to repository."""
    mock_repo.getCategoriesByProgramId.return_value = [
        RequirementCategory(id=1, program_id=1, name="Core CS Courses", required_credits=30.0),
        RequirementCategory(id=2, program_id=1, name="CS Electives", required_credits=9.0),
    ]

    result = category_service.getCategoriesByProgramId(1)

    assert len(result) == 2
    mock_repo.getCategoriesByProgramId.assert_called_once_with(1)


def test_get_categories_by_program_id_empty(category_service, mock_repo):
    """Service should return empty list when program has no categories."""
    mock_repo.getCategoriesByProgramId.return_value = []

    result = category_service.getCategoriesByProgramId(99)

    assert result == []


# ---- Get All ----

def test_get_all_categories(category_service, mock_repo):
    """Service should delegate pagination to repository."""
    mock_repo.getAllCategories.return_value = [
        RequirementCategory(id=1, program_id=1, name="Core CS Courses", required_credits=30.0),
    ]

    result = category_service.getAllCategories(offset=0, limit=50)

    assert len(result) == 1
    mock_repo.getAllCategories.assert_called_once_with(0, 50)


# ---- Update ----

def test_update_category_success(category_service, mock_repo):
    """Service should update fields and delegate to repository."""
    existing = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.getCategoryById.return_value = existing
    mock_repo.updateCategory.return_value = existing

    data = RequirementCategoryUpdate(required_credits=36.0)
    result = category_service.updateCategory(1, data)

    mock_repo.updateCategory.assert_called_once()
    assert existing.required_credits == 36.0


def test_update_category_not_found(category_service, mock_repo):
    """Service should raise EntityNotFoundException when category doesn't exist."""
    mock_repo.getCategoryById.return_value = None

    data = RequirementCategoryUpdate(name="New Name")

    with pytest.raises(EntityNotFoundException):
        category_service.updateCategory(9999, data)

    mock_repo.updateCategory.assert_not_called()


def test_update_category_duplicate_name_raises(category_service, mock_repo):
    """Service should raise if renaming would create a duplicate within the same program."""
    existing = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.getCategoryById.return_value = existing
    mock_repo.getCategoriesByProgramId.return_value = [
        existing,
        RequirementCategory(id=2, program_id=1, name="CS Electives", required_credits=9.0),
    ]

    data = RequirementCategoryUpdate(name="CS Electives")

    with pytest.raises(UnprocessableContentException):
        category_service.updateCategory(1, data)

    mock_repo.updateCategory.assert_not_called()


def test_update_category_same_name_no_conflict(category_service, mock_repo):
    """Service should allow update when name doesn't change."""
    existing = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.getCategoryById.return_value = existing
    mock_repo.updateCategory.return_value = existing

    data = RequirementCategoryUpdate(required_credits=36.0)
    result = category_service.updateCategory(1, data)

    mock_repo.updateCategory.assert_called_once()
    mock_repo.getCategoriesByProgramId.assert_not_called()


# ---- Delete ----

def test_delete_category_success(category_service, mock_repo):
    """Service should delete when category exists."""
    mock_repo.getCategoryById.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.deleteCategory.return_value = True

    result = category_service.deleteCategory(1)

    assert result is True
    mock_repo.deleteCategory.assert_called_once_with(1)


def test_delete_category_not_found(category_service, mock_repo):
    """Service should raise EntityNotFoundException when category doesn't exist."""
    mock_repo.getCategoryById.return_value = None

    with pytest.raises(EntityNotFoundException):
        category_service.deleteCategory(9999)

    mock_repo.deleteCategory.assert_not_called()


# ---- Course Association ----

def test_add_course_to_category_success(category_service, mock_repo):
    """Service should add course when category exists and course isn't already in it."""
    mock_repo.getCategoryById.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.getCoursesForCategory.return_value = []

    category_service.addCourseToCategory(1, 10)

    mock_repo.addCourseToCategory.assert_called_once_with(1, 10)


def test_add_course_to_category_already_exists(category_service, mock_repo):
    """Service should raise if course is already in the category."""
    mock_repo.getCategoryById.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.getCoursesForCategory.return_value = [10]

    with pytest.raises(InvalidOperationException):
        category_service.addCourseToCategory(1, 10)

    mock_repo.addCourseToCategory.assert_not_called()


def test_add_course_to_category_not_found(category_service, mock_repo):
    """Service should raise if the category doesn't exist."""
    mock_repo.getCategoryById.return_value = None

    with pytest.raises(EntityNotFoundException):
        category_service.addCourseToCategory(9999, 10)

    mock_repo.addCourseToCategory.assert_not_called()


def test_remove_course_from_category_success(category_service, mock_repo):
    """Service should remove when category exists."""
    mock_repo.getCategoryById.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.removeCourseFromCategory.return_value = True

    result = category_service.removeCourseFromCategory(1, 10)

    assert result is True
    mock_repo.removeCourseFromCategory.assert_called_once_with(1, 10)


def test_remove_course_from_category_not_found(category_service, mock_repo):
    """Service should raise if the category doesn't exist."""
    mock_repo.getCategoryById.return_value = None

    with pytest.raises(EntityNotFoundException):
        category_service.removeCourseFromCategory(9999, 10)


def test_get_courses_for_category_success(category_service, mock_repo):
    """Service should return course IDs when category exists."""
    mock_repo.getCategoryById.return_value = RequirementCategory(
        id=1, program_id=1, name="Core CS Courses", required_credits=30.0,
    )
    mock_repo.getCoursesForCategory.return_value = [1, 2, 3]

    result = category_service.getCoursesForCategory(1)

    assert result == [1, 2, 3]
    mock_repo.getCoursesForCategory.assert_called_once_with(1)


def test_get_courses_for_category_not_found(category_service, mock_repo):
    """Service should raise if the category doesn't exist."""
    mock_repo.getCategoryById.return_value = None

    with pytest.raises(EntityNotFoundException):
        category_service.getCoursesForCategory(9999)