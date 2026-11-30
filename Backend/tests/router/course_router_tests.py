import pytest
from unittest.mock import MagicMock, patch
from app.main import app
from app.dependencies import get_course_service
from app.services.course_service import CourseService
from app.models.schema import Course


@pytest.fixture
def mock_service():
    service = MagicMock(spec=CourseService)
    app.dependency_overrides[get_course_service] = lambda: service
    yield service
    app.dependency_overrides.pop(get_course_service, None)


NEW_COURSE = {"department": "CS", "course_number": "9999", "name": "My Class", "credits": 3, "description": "Custom"}


def test_create_course_signed_in(client, mock_service):
    mock_service.createCourse.return_value = Course(id=1, **NEW_COURSE)

    response = client.post("/courses/", json=NEW_COURSE)

    assert response.status_code == 201
    mock_service.createCourse.assert_called_once()


@pytest.mark.parametrize("method,path", [
    ("post", "/courses/"),
    ("put", "/courses/1"),
    ("delete", "/courses/1"),
    ("post", "/courses/1/prerequisites/2"),
])
def test_course_changes_require_sign_in(anonymous_client, mock_service, method, path):
    response = anonymous_client.request(method.upper(), path, json=NEW_COURSE if method != "delete" else None)

    assert response.status_code in (401, 403)
    assert not mock_service.method_calls


@pytest.mark.parametrize("method,path", [
    ("put", "/courses/1"),
    ("delete", "/courses/1"),
    ("post", "/courses/1/prerequisites/2"),
])
def test_only_admins_change_the_catalog(client, mock_service, method, path):
    with patch("app.core.auth.settings.admin_emails", ""):
        response = client.request(method.upper(), path, json={"name": "Renamed"} if method == "put" else None)

    assert response.status_code == 403
    assert not mock_service.method_calls


def test_admin_can_delete_a_course(client, mock_service):
    with patch("app.core.auth.settings.admin_emails", "someone@example.com, Student@Example.com"):
        response = client.delete("/courses/1")

    assert response.status_code == 204
    mock_service.deleteCourse.assert_called_once_with(1)


def test_reading_courses_needs_no_sign_in(anonymous_client, mock_service):
    mock_service.searchCourses.return_value = []

    assert anonymous_client.get("/courses/search?query=cs").status_code == 200
