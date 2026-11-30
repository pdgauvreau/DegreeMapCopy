import pytest
from unittest.mock import MagicMock
from app.main import app
from app.dependencies import get_user_service
from app.exceptions.exceptions import EntityNotFoundException
from app.services.user_service import UserService
from tests.router.conftest import USER_ID


@pytest.fixture
def mock_user_service():
    mock = MagicMock(spec=UserService)
    app.dependency_overrides[get_user_service] = lambda: mock
    return mock


# -------------------- transfer credit --------------------

COURSE = {"id": 7, "department": "MATH", "course_number": 1210, "name": "Calculus I",
          "credits": 4.0, "description": "", "terms_offered": "All Terms"}


def test_get_transfer_credits(client, mock_user_service):
    mock_user_service.get_transfer_courses.return_value = [COURSE]

    response = client.get("/users/me/transfer-credits")

    assert response.status_code == 200
    assert [c["id"] for c in response.json()] == [7]
    mock_user_service.get_transfer_courses.assert_called_once_with(USER_ID)


def test_add_transfer_credit(client, mock_user_service):
    response = client.put("/users/me/transfer-credits/7")

    assert response.status_code == 204
    mock_user_service.add_transfer_credit.assert_called_once_with(USER_ID, 7)


def test_add_transfer_credit_unknown_course(client, mock_user_service):
    mock_user_service.add_transfer_credit.side_effect = EntityNotFoundException("Course", 99)

    assert client.put("/users/me/transfer-credits/99").status_code == 404


def test_remove_transfer_credit(client, mock_user_service):
    response = client.delete("/users/me/transfer-credits/7")

    assert response.status_code == 204
    mock_user_service.remove_transfer_credit.assert_called_once_with(USER_ID, 7)


def test_transfer_credits_require_sign_in(anonymous_client, mock_user_service):
    response = anonymous_client.get("/users/me/transfer-credits")

    assert response.status_code in (401, 403)
    mock_user_service.get_transfer_courses.assert_not_called()
