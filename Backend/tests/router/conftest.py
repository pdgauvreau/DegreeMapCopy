import pytest
from fastapi.testclient import TestClient
from uuid import UUID
from app.main import app
from app.core.auth import get_current_user
from app.dependencies import get_access_service
from app.services.access_service import AccessService
from app.models.schema import User
from datetime import datetime
from unittest.mock import MagicMock
from app.models.schema import Semester
from app.schemas.semester import SemesterCreate, SemesterUpdateBody
from app.services.semester_service import SemesterService
from app.routers.semester_router import get_semester_service
from app.models.enums import Term

# Requests in these tests come from this signed-in user
USER_ID = UUID("00000000-0000-0000-0000-000000000123")


@pytest.fixture
def access():
    """Ownership checks for the signed-in user: allow everything unless a test says otherwise."""
    return MagicMock(spec=AccessService)


@pytest.fixture
def client(access):
    app.dependency_overrides[get_current_user] = lambda: User(id=USER_ID, email="student@example.com", first_name="", last_name="")
    app.dependency_overrides[get_access_service] = lambda: access
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture
def anonymous_client():
    """A client with no signed-in user, so requests carry no bearer token."""
    yield TestClient(app)
    app.dependency_overrides.clear()

@pytest.fixture
def mock_program_ids():
    return [10, 20, 30]

@pytest.fixture
def mock_plan():
    mock_plan = MagicMock()
    mock_plan.id = 1
    mock_plan.name = "My Plan"
    mock_plan.user_id = USER_ID
    mock_plan.created_at = datetime(2026, 1, 1)

    mock_plan2 = MagicMock()
    mock_plan2.id = 2
    mock_plan2.name = "My Second Plan"
    mock_plan2.user_id = USER_ID
    mock_plan2.created_at = datetime(2026, 1, 1)

    return [mock_plan, mock_plan2]

@pytest.fixture
def mock_semester_service():
    mock = MagicMock(spec=SemesterService)
    app.dependency_overrides[get_semester_service] = lambda: mock
    return mock

@pytest.fixture
def mock_semester():
    s = MagicMock()
    s.id = 1
    s.plan_id = 10
    s.title = "Fall Semester"
    s.term = Term.FALL
    s.year = 2025
    s.is_full_time = True
    s.kind = "regular"
    s.note = None
    return s

@pytest.fixture
def mock_semesters_with_courses():
    return [
        {"id": 1, "plan_id": 10, "title": "Fall Semester", "term": Term.FALL, "year": 2025, "is_full_time": True, "courses": [1, 2, 3]},
        {"id": 2, "plan_id": 10, "title": "Spring Semester", "term": Term.SPRING, "year": 2026, "is_full_time": True, "courses": [4, 5]},
    ]