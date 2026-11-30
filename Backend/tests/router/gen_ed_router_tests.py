from unittest.mock import MagicMock

import pytest

from app.dependencies import get_gen_ed_service
from app.main import app
from app.services.gen_ed_service import GenEdService


@pytest.fixture
def mock_gen_ed_service():
    mock = MagicMock(spec=GenEdService)
    app.dependency_overrides[get_gen_ed_service] = lambda: mock
    return mock


def test_get_gen_ed_requirements(client, mock_gen_ed_service):
    course = {"id": 7, "department": "HIST", "course_number": 1700, "name": "HIST 1700",
              "credits": 3.0, "description": "", "terms_offered": "Fall and Spring"}
    mock_gen_ed_service.get_requirements.return_value = [
        {"code": "AI", "name": "American Institutions", "group": "general_education",
         "required_credits": 3, "courses": [course]},
    ]

    response = client.get("/gen-ed/requirements")

    assert response.status_code == 200
    assert response.json() == [
        {"code": "AI", "name": "American Institutions", "group": "general_education",
         "required_credits": 3.0, "courses": [course]},
    ]
