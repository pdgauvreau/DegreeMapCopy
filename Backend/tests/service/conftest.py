import pytest
from unittest.mock import MagicMock
from uuid import UUID

from app.services.user_service import UserService
from app.models.schema import User, Plan, Semester
from app.services.plan_service import PlanService
from app.schemas.plan import PlanCreate
from app.services.semester_service import SemesterService
from app.schemas.semester import SemesterCreate, SemesterUpdate
from app.models.enums import Term

# Users are identified by their Supabase Auth id
USER_ID = UUID("00000000-0000-0000-0000-000000000123")


@pytest.fixture
def user_id():
    return USER_ID


@pytest.fixture
def mock_user_repository():
    return MagicMock()

@pytest.fixture
def mock_course_repository():
    return MagicMock()

@pytest.fixture
def mock_plan_repository():
    return MagicMock()

@pytest.fixture
def mock_semester_repository():
    return MagicMock()


@pytest.fixture
def semester_service(mock_semester_repository, mock_course_repository):
    return SemesterService(
        repository=mock_semester_repository,
        course_repository=mock_course_repository,
    )


@pytest.fixture
def mock_requirement_category_repository():
    return MagicMock()


@pytest.fixture
def plan_service(
    mock_plan_repository,
    mock_requirement_category_repository,
    mock_semester_repository,
    mock_user_repository,
    mock_course_repository,
    mock_plan_template_repository,
):
    return PlanService(
        repository=mock_plan_repository,
        requirement_category_repository=mock_requirement_category_repository,
        semester_repository=mock_semester_repository,
        user_repository=mock_user_repository,
        course_repository=mock_course_repository,
        plan_template_repository=mock_plan_template_repository,
    )

@pytest.fixture
def mock_plan_template_repository():
    return MagicMock()

@pytest.fixture
def user_service(mock_user_repository, mock_course_repository):
    return UserService(
        repository=mock_user_repository,
        course_repository=mock_course_repository,
    )


@pytest.fixture
def sample_user():
    return User(
        id=USER_ID,
        first_name="John",
        last_name="Doe",
        email="john@example.com",
    )


@pytest.fixture
def sample_plan():
    return Plan(
        id=1,
        name="Test Plan",
        user_id=USER_ID
    )


@pytest.fixture
def sample_plan_create():
    return PlanCreate(
        name="Test Plan",
    )


@pytest.fixture
def sample_plan_list():
    return [
        Plan(id=1, name="Plan A", user_id=USER_ID),
        Plan(id=2, name="Plan B", user_id=USER_ID),
    ]


@pytest.fixture
def sample_program_ids():
    return [10, 20, 30]

@pytest.fixture
def sample_semester():
    return Semester(
        id=1,
        title="Fall Semester",
        year=2025,
        term=Term.FALL,
        plan_id=10,
        is_full_time=True
    )


@pytest.fixture
def sample_semesters_list():
    return [
        Semester(id=1, title="Fall 2025", year=2025, term=Term.FALL, plan_id=10),
        Semester(id=2, title="Spring 2026", year=2026, term=Term.SPRING, plan_id=10),
    ]

@pytest.fixture
def sample_semester_create():
    return SemesterCreate(
        title="Fall Semester",
        year=2025,
        term=Term.FALL,
        plan_id=10,
    )


@pytest.fixture
def sample_semester_update():
    return SemesterUpdate(
        id=1,
        title="Updated Fall Semester",
        year=2025,
        term=Term.FALL,
        plan_id=10,
        is_full_time=False
    )
