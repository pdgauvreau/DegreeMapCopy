import pytest
from tests.router.conftest import USER_ID
from unittest.mock import MagicMock
from app.main import app
from app.services.semester_service import SemesterService
from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
from app.routers.semester_router import get_semester_service
from app.models.enums import Term


# -------------------- create_semester --------------------

def test_create_semester_success(client, mock_semester_service, mock_semester):
    mock_semester_service.create_semester.return_value = mock_semester

    response = client.post("/semesters/", json={
        "plan_id": 10,
        "title": "Fall Semester",
        "term": "fall",
        "year": 2025
    })

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["plan_id"] == 10
    assert data["title"] == "Fall Semester"

def test_create_semester_plan_not_found(client, mock_semester_service):
    mock_semester_service.create_semester.side_effect = EntityNotFoundException("Plan", 99)

    response = client.post("/semesters/", json={
        "plan_id": 99,
        "title": "Fall Semester",
        "term": "fall",
        "year": 2025
    })

    assert response.status_code == 404

def test_create_semester_duplicate(client, mock_semester_service):
    mock_semester_service.create_semester.side_effect = UnprocessableContentException(
        "duplicate_semester", "Semester already exists"
    )

    response = client.post("/semesters/", json={
        "plan_id": 10,
        "title": "Fall Semester",
        "term": "fall",
        "year": 2025
    })

    assert response.status_code == 422

def test_create_semester_missing_fields(client, mock_semester_service):
    response = client.post("/semesters/", json={"plan_id": 10})

    assert response.status_code == 422


# -------------------- get_semesters_by_plan_id --------------------

def test_get_semesters_by_plan_id_success(client, mock_semester_service, mock_semesters_with_courses):
    mock_semester_service.get_semesters_with_courses.return_value = mock_semesters_with_courses

    response = client.get("/semesters/", params={"plan_id": 10})

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["id"] == 1
    assert data[0]["courses"] == [1, 2, 3]
    assert data[1]["id"] == 2
    assert data[1]["courses"] == [4, 5]

def test_get_semesters_by_plan_id_empty(client, mock_semester_service):
    mock_semester_service.get_semesters_with_courses.return_value = []

    response = client.get("/semesters/", params={"plan_id": 10})

    assert response.status_code == 200
    assert response.json() == []

def test_get_semesters_by_plan_id_plan_not_found(client, mock_semester_service):
    mock_semester_service.get_semesters_with_courses.side_effect = EntityNotFoundException("Plan", 99)

    response = client.get("/semesters/", params={"plan_id": 99})

    assert response.status_code == 404

def test_get_semesters_by_plan_id_missing_plan_id(client, mock_semester_service):
    response = client.get("/semesters/")

    assert response.status_code == 422


# -------------------- update_semester --------------------

def test_update_semester_success(client, mock_semester_service, mock_semester):
    mock_semester_service.update_semester.return_value = mock_semester

    response = client.put("/semesters/1", json={
        "plan_id": 10,
        "title": "Updated Semester",
        "term": "fall",
        "year": 2025
    })

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1

def test_update_semester_not_found(client, mock_semester_service):
    mock_semester_service.update_semester.side_effect = EntityNotFoundException("Semester", 99)

    response = client.put("/semesters/99", json={
        "plan_id": 10,
        "title": "Updated Semester",
        "term": "fall",
        "year": 2025
    })

    assert response.status_code == 404

def test_update_semester_duplicate(client, mock_semester_service):
    mock_semester_service.update_semester.side_effect = UnprocessableContentException(
        "duplicate_semester", "Semester already exists"
    )

    response = client.put("/semesters/1", json={
        "plan_id": 10,
        "title": "Updated Semester",
        "term": "fall",
        "year": 2025
    })

    assert response.status_code == 422

def test_update_semester_missing_fields(client, mock_semester_service):
    response = client.put("/semesters/1", json={"plan_id": 10})

    assert response.status_code == 422


# -------------------- delete_semester --------------------

def test_delete_semester_success(client, mock_semester_service):
    mock_semester_service.delete_semester.return_value = True

    response = client.delete("/semesters/1")

    assert response.status_code == 204

def test_delete_semester_not_found(client, mock_semester_service):
    mock_semester_service.delete_semester.return_value = False

    response = client.delete("/semesters/99")

    assert response.status_code == 404

def test_delete_semester_invalid_id(client, mock_semester_service):
    response = client.delete("/semesters/abc")

    assert response.status_code == 422


# -------------------- add_course_to_semester --------------------

def test_add_course_to_semester_success(client, mock_semester_service):
    mock_semester_service.add_course_to_semester.return_value = None

    response = client.put("/semesters/1/courses/100")

    assert response.status_code == 204

def test_add_course_to_semester_defaults_to_enforcing_prereqs(client, mock_semester_service):
    client.put("/semesters/1/courses/100")

    mock_semester_service.add_course_to_semester.assert_called_once_with(1, 100, ignore_prereqs=False)

def test_add_course_to_semester_with_prereq_override(client, mock_semester_service):
    response = client.put("/semesters/1/courses/100?ignore_prereqs=true")

    assert response.status_code == 204
    mock_semester_service.add_course_to_semester.assert_called_once_with(1, 100, ignore_prereqs=True)

def test_add_course_to_semester_semester_not_found(client, mock_semester_service):
    mock_semester_service.add_course_to_semester.side_effect = EntityNotFoundException("Semester", 99)

    response = client.put("/semesters/99/courses/100")

    assert response.status_code == 404

def test_add_course_to_semester_course_not_found(client, mock_semester_service):
    mock_semester_service.add_course_to_semester.side_effect = EntityNotFoundException("Course", 99)

    response = client.put("/semesters/1/courses/99")

    assert response.status_code == 404

def test_add_course_to_semester_duplicate(client, mock_semester_service):
    mock_semester_service.add_course_to_semester.side_effect = UnprocessableContentException(
        "Duplicate association", "course already exists in another semester within the same plan"
    )

    response = client.put("/semesters/1/courses/100")

    assert response.status_code == 422


# -------------------- move_course_to_semester --------------------

def test_move_course_to_semester_success(client, mock_semester_service):
    response = client.put("/semesters/2/courses/100/move?from_semester_id=1")

    assert response.status_code == 204
    mock_semester_service.move_course_to_semester.assert_called_once_with(1, 2, 100, ignore_prereqs=False)

def test_move_course_to_semester_with_prereq_override(client, mock_semester_service):
    client.put("/semesters/2/courses/100/move?from_semester_id=1&ignore_prereqs=true")

    mock_semester_service.move_course_to_semester.assert_called_once_with(1, 2, 100, ignore_prereqs=True)

def test_move_course_to_semester_requires_source(client, mock_semester_service):
    response = client.put("/semesters/2/courses/100/move")

    assert response.status_code == 422

def test_move_course_to_semester_not_found(client, mock_semester_service):
    mock_semester_service.move_course_to_semester.side_effect = EntityNotFoundException("SemesterCourse", None)

    response = client.put("/semesters/2/courses/100/move?from_semester_id=1")

    assert response.status_code == 404


# -------------------- remove_course_from_semester --------------------

def test_remove_course_from_semester_success(client, mock_semester_service):
    mock_semester_service.remove_course_from_semester.return_value = True

    response = client.delete("/semesters/1/courses/100")

    assert response.status_code == 204

def test_remove_course_from_semester_not_found(client, mock_semester_service):
    mock_semester_service.remove_course_from_semester.side_effect = EntityNotFoundException("SemesterCourse", None)

    response = client.delete("/semesters/1/courses/99")

    assert response.status_code == 404


# -------------------- get_courses_for_semester --------------------

def test_get_courses_for_semester_success(client, mock_semester_service):
    mock_semester_service.get_courses_for_semester.return_value = [1, 2, 3]

    response = client.get("/semesters/1/courses")

    assert response.status_code == 200
    assert response.json() == [1, 2, 3]

def test_get_courses_for_semester_empty(client, mock_semester_service):
    mock_semester_service.get_courses_for_semester.return_value = []

    response = client.get("/semesters/1/courses")

    assert response.status_code == 200
    assert response.json() == []

def test_get_courses_for_semester_not_found(client, mock_semester_service):
    mock_semester_service.get_courses_for_semester.side_effect = EntityNotFoundException("Semester", 99)

    response = client.get("/semesters/99/courses")

    assert response.status_code == 404


def test_get_term_warnings(client, mock_semester_service):
    mock_semester_service.get_term_warnings.return_value = [
        {"semester_id": 1, "course_id": 7, "terms_offered": "Spring"},
    ]

    response = client.get("/semesters/term-warnings", params={"plan_id": 10})

    assert response.status_code == 200
    assert response.json() == [{"semester_id": 1, "course_id": 7, "terms_offered": "Spring"}]
    mock_semester_service.get_term_warnings.assert_called_once_with(10)


def test_get_term_warnings_requires_plan_id(client, mock_semester_service):
    response = client.get("/semesters/term-warnings")

    assert response.status_code == 422


# -------------------- sign-in and plan ownership --------------------

def test_semester_routes_require_sign_in(anonymous_client, mock_semester_service):
    for method, path in [("get", "/semesters/?plan_id=10"), ("get", "/semesters/prereq-issues?plan_id=10"),
                         ("get", "/semesters/term-warnings?plan_id=10"), ("delete", "/semesters/1"),
                         ("put", "/semesters/1/courses/100"), ("delete", "/semesters/1/courses/100")]:
        response = getattr(anonymous_client, method)(path)
        assert response.status_code in (401, 403), path
    mock_semester_service.assert_not_called()
    assert not mock_semester_service.method_calls


def test_another_users_plan_is_not_found(client, mock_semester_service, access):
    from app.exceptions.exceptions import EntityNotFoundException
    access.plan.side_effect = EntityNotFoundException("Plan", 10)

    response = client.get("/semesters/", params={"plan_id": 10})

    assert response.status_code == 404
    access.plan.assert_called_once_with(10, USER_ID)
    mock_semester_service.get_semesters_with_courses.assert_not_called()


def test_another_users_semester_is_not_found(client, mock_semester_service, access):
    from app.exceptions.exceptions import EntityNotFoundException
    access.semester.side_effect = EntityNotFoundException("Semester", 1)

    response = client.put("/semesters/1/courses/100")

    assert response.status_code == 404
    mock_semester_service.add_course_to_semester.assert_not_called()


def test_move_checks_both_semesters(client, mock_semester_service, access):
    client.put("/semesters/2/courses/100/move", params={"from_semester_id": 1})

    checked = {c.args for c in access.semester.call_args_list}
    assert checked == {(2, USER_ID), (1, USER_ID)}


def test_create_semester_checks_the_plan(client, mock_semester_service, mock_semester, access):
    mock_semester_service.create_semester.return_value = mock_semester

    client.post("/semesters/", json={"plan_id": 10, "title": "Fall 2026", "term": "fall", "year": 2026})

    access.plan.assert_called_once_with(10, USER_ID)


def test_set_semester_kind(client, mock_semester_service, mock_semester, access):
    mock_semester.kind, mock_semester.note = "abroad", "Korea"
    mock_semester_service.set_kind.return_value = mock_semester

    response = client.patch("/semesters/1/kind", json={"kind": "abroad", "note": "Korea"})

    assert response.status_code == 200
    assert response.json()["kind"] == "abroad"
    access.semester.assert_called_once_with(1, USER_ID)


def test_set_semester_kind_rejects_unknown_kinds(client, mock_semester_service):
    assert client.patch("/semesters/1/kind", json={"kind": "vacation"}).status_code == 422
    mock_semester_service.set_kind.assert_not_called()


def test_add_placeholder(client, mock_semester_service, access):
    from app.models.schema import SemesterSlot
    mock_semester_service.add_placeholder.return_value = SemesterSlot(
        id=5, semester_id=1, label="Abroad elective", credits=3, sort_order=0, is_placeholder=True)

    response = client.post("/semesters/1/placeholders", json={"label": "Abroad elective", "credits": 3})

    assert response.status_code == 201
    assert response.json()["is_placeholder"] is True
    mock_semester_service.add_placeholder.assert_called_once_with(1, "Abroad elective", 3)
    access.semester.assert_called_once_with(1, USER_ID)


def test_placeholder_needs_credits(client, mock_semester_service):
    assert client.post("/semesters/1/placeholders", json={"label": "x", "credits": 0}).status_code == 422


def test_kind_and_placeholder_routes_require_sign_in(anonymous_client):
    assert anonymous_client.patch("/semesters/1/kind", json={"kind": "gap"}).status_code in (401, 403)
    assert anonymous_client.post("/semesters/1/placeholders",
                                 json={"label": "x", "credits": 3}).status_code in (401, 403)


def test_set_abroad_approval(client, mock_semester_service, access):
    response = client.patch("/semesters/1/courses/7/approval", json={"approved": True})

    assert response.status_code == 204
    mock_semester_service.set_abroad_approved.assert_called_once_with(1, 7, True)
    access.semester.assert_called_once_with(1, USER_ID)


def test_abroad_approval_requires_sign_in(anonymous_client):
    assert anonymous_client.patch("/semesters/1/courses/7/approval",
                                  json={"approved": True}).status_code in (401, 403)
