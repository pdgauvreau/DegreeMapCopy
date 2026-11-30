"""
Tests for RequirementCategory repository (data access layer).
These tests use a real in-memory SQLite database to verify SQL queries and ORM behavior.
"""

from app.models.schema import RequirementCategory


# --- Create ---
def test_create_category(req_category_repo, setup_programs):
    category = RequirementCategory(
        program_id=setup_programs[0].id,
        name="Science Courses",
        required_credits=8.0,
    )
    created = req_category_repo.createCategory(category)
    assert created.id is not None
    assert created.name == "Science Courses"
    assert created.required_credits == 8.0
    assert created.program_id == setup_programs[0].id


# --- Get by ID ---
def test_get_category_by_id_found(req_category_repo, setup_categories):
    category = req_category_repo.getCategoryById(setup_categories[0].id)
    assert category is not None
    assert category.name == "Core CS Courses"


def test_get_category_by_id_not_found(req_category_repo):
    category = req_category_repo.getCategoryById(9999)
    assert category is None


# --- Get by Program ID ---
def test_get_categories_by_program_id(req_category_repo, setup_categories, setup_programs):
    categories = req_category_repo.getCategoriesByProgramId(setup_programs[0].id)
    assert len(categories) == 2
    names = [c.name for c in categories]
    assert "Core CS Courses" in names
    assert "CS Electives" in names


def test_get_categories_by_program_id_empty(req_category_repo, setup_programs):
    categories = req_category_repo.getCategoriesByProgramId(setup_programs[2].id)
    assert categories == []


# --- Get All ---
def test_get_all_categories(req_category_repo, setup_categories):
    categories = req_category_repo.getAllCategories()
    assert len(categories) == 3


def test_get_all_categories_with_limit(req_category_repo, setup_categories):
    categories = req_category_repo.getAllCategories(limit=2)
    assert len(categories) == 2


def test_get_all_categories_empty(req_category_repo):
    categories = req_category_repo.getAllCategories()
    assert categories == []


# --- Update ---
def test_update_category(req_category_repo, setup_categories):
    category = setup_categories[0]
    category.required_credits = 36.0
    updated = req_category_repo.updateCategory(category)
    assert updated.required_credits == 36.0

    fetched = req_category_repo.getCategoryById(category.id)
    assert fetched.required_credits == 36.0


# --- Delete ---
def test_delete_category_success(req_category_repo, setup_categories):
    category_id = setup_categories[0].id
    result = req_category_repo.deleteCategory(category_id)
    assert result is True

    deleted = req_category_repo.getCategoryById(category_id)
    assert deleted is None


def test_delete_category_not_found(req_category_repo):
    result = req_category_repo.deleteCategory(9999)
    assert result is False


# --- Course Association ---
def test_add_and_get_courses_for_category(req_category_repo, setup_categories, setup_courses):
    req_category_repo.addCourseToCategory(setup_categories[0].id, setup_courses[0].id)
    req_category_repo.addCourseToCategory(setup_categories[0].id, setup_courses[1].id)

    course_ids = req_category_repo.getCoursesForCategory(setup_categories[0].id)
    assert len(course_ids) == 2
    assert setup_courses[0].id in course_ids
    assert setup_courses[1].id in course_ids


def test_get_courses_for_category_empty(req_category_repo, setup_categories):
    course_ids = req_category_repo.getCoursesForCategory(setup_categories[0].id)
    assert course_ids == []


def test_remove_course_from_category_success(req_category_repo, setup_categories, setup_courses):
    req_category_repo.addCourseToCategory(setup_categories[0].id, setup_courses[0].id)
    result = req_category_repo.removeCourseFromCategory(setup_categories[0].id, setup_courses[0].id)
    assert result is True

    course_ids = req_category_repo.getCoursesForCategory(setup_categories[0].id)
    assert course_ids == []


def test_remove_course_from_category_not_found(req_category_repo, setup_categories, setup_courses):
    result = req_category_repo.removeCourseFromCategory(setup_categories[0].id, setup_courses[0].id)
    assert result is False