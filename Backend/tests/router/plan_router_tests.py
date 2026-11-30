import pytest
from unittest.mock import MagicMock
from app.main import app
from app.services.plan_service import PlanService
from app.exceptions.exceptions import EntityNotFoundException
from datetime import datetime
from app.routers.plan_router import get_plan_service
from tests.router.conftest import USER_ID

@pytest.fixture
def mock_service():
    mock = MagicMock(spec=PlanService)
    app.dependency_overrides[get_plan_service] = lambda: mock
    return mock

def test_create_plan_success(client, mock_service, mock_plan):
    mock_service.create_plan.return_value = mock_plan[0]

    response = client.post("/plans/", json={"name": "My Plan"})

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["name"] == "My Plan"
    assert data["user_id"] == str(USER_ID)
    assert mock_service.create_plan.call_args[0][1] == USER_ID   # owner is the signed-in user

def test_create_plan_user_not_found(client, mock_service):
    mock_service.create_plan.side_effect = EntityNotFoundException("User", 99)

    response = client.post("/plans/", json={"name": "My Plan"})

    assert response.status_code == 404

def test_create_plan_missing_name(client, mock_service):
    response = client.post("/plans/", json={})

    assert response.status_code == 422

def test_create_plan_ignores_user_id_in_body(client, mock_service, mock_plan):
    mock_service.create_plan.return_value = mock_plan[0]

    client.post("/plans/", json={"name": "My Plan", "user_id": "00000000-0000-0000-0000-000000000999"})

    assert mock_service.create_plan.call_args[0][1] == USER_ID

def test_create_plan_requires_sign_in(anonymous_client, mock_service):
    response = anonymous_client.post("/plans/", json={"name": "My Plan"})

    assert response.status_code in (401, 403)
    mock_service.create_plan.assert_not_called()

def test_get_plans_by_user_success(client, mock_service, mock_plan):
    mock_service.get_plans_by_user_id.return_value = mock_plan

    response = client.get("/plans/")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["id"] == 1
    assert data[0]["name"] == "My Plan"
    assert data[1]["id"] == 2
    assert data[1]["name"] == "My Second Plan"
    mock_service.get_plans_by_user_id.assert_called_once_with(USER_ID)

def test_get_plans_by_user_empty(client, mock_service):
    mock_service.get_plans_by_user_id.return_value = []

    response = client.get("/plans/")

    assert response.status_code == 200
    assert response.json() == []

def test_get_plans_by_user_not_found(client, mock_service):
    mock_service.get_plans_by_user_id.side_effect = EntityNotFoundException("User", 99)

    response = client.get("/plans/")

    assert response.status_code == 404

def test_get_plans_requires_sign_in(anonymous_client, mock_service):
    response = anonymous_client.get("/plans/")

    assert response.status_code in (401, 403)

# -------------------- get_plan_by_id --------------------

def test_get_plan_by_id_success(client, mock_service, mock_plan):
    mock_service.get_plan_by_id.return_value = mock_plan[0]

    response = client.get("/plans/1")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert data["name"] == "My Plan"

def test_get_plan_by_id_not_found(client, mock_service):
    mock_service.get_plan_by_id.side_effect = EntityNotFoundException("Plan", 99)

    response = client.get("/plans/99")

    assert response.status_code == 404

def test_get_plan_by_id_invalid_id(client, mock_service):
    response = client.get("/plans/abc")

    assert response.status_code == 422


# -------------------- update_plan_name --------------------

def test_update_plan_name_success(client, mock_service, mock_plan):
    mock_service.update_plan_name.return_value = mock_plan[0]

    response = client.put("/plans/1", params={"new_name": "Updated Plan"})

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1

def test_update_plan_name_not_found(client, mock_service):
    mock_service.update_plan_name.side_effect = EntityNotFoundException("Plan", 99)

    response = client.put("/plans/99", params={"new_name": "Updated Plan"})

    assert response.status_code == 404

def test_update_plan_name_missing_name(client, mock_service):
    response = client.put("/plans/1")

    assert response.status_code == 422


# -------------------- delete_plan --------------------

def test_delete_plan_success(client, mock_service):
    mock_service.delete_plan.return_value = True

    response = client.delete("/plans/1")

    assert response.status_code == 204

def test_delete_plan_not_found(client, mock_service):
    mock_service.delete_plan.return_value = False

    response = client.delete("/plans/99")

    assert response.status_code == 404

def test_delete_plan_invalid_id(client, mock_service):
    response = client.delete("/plans/abc")

    assert response.status_code == 422


# -------------------- add_program_to_plan --------------------

def test_add_program_to_plan_success(client, mock_service):
    mock_service.add_program_to_plan.return_value = None

    response = client.put("/plans/1/programs/10")

    assert response.status_code == 204

def test_add_program_to_plan_plan_not_found(client, mock_service):
    mock_service.add_program_to_plan.side_effect = EntityNotFoundException("Plan", 99)

    response = client.put("/plans/99/programs/10")

    assert response.status_code == 404

def test_add_program_to_plan_program_not_found(client, mock_service):
    mock_service.add_program_to_plan.side_effect = EntityNotFoundException("Program", 99)

    response = client.put("/plans/1/programs/99")

    assert response.status_code == 404


# -------------------- remove_program_from_plan --------------------

def test_remove_program_from_plan_success(client, mock_service):
    mock_service.remove_program_from_plan.return_value = True

    response = client.delete("/plans/1/programs/10")

    assert response.status_code == 204

def test_remove_program_from_plan_association_not_found(client, mock_service):
    mock_service.remove_program_from_plan.return_value = False

    response = client.delete("/plans/1/programs/99")

    assert response.status_code == 404

def test_remove_program_from_plan_plan_not_found(client, mock_service):
    mock_service.remove_program_from_plan.side_effect = EntityNotFoundException("Plan", 99)

    response = client.delete("/plans/99/programs/10")

    assert response.status_code == 404

def test_remove_program_from_plan_program_not_found(client, mock_service):
    mock_service.remove_program_from_plan.side_effect = EntityNotFoundException("Program", 99)

    response = client.delete("/plans/1/programs/99")

    assert response.status_code == 404


# -------------------- get_programs_for_plan --------------------

def test_get_programs_for_plan_success(client, mock_service, mock_program_ids):
    mock_service.get_programs_for_plan.return_value = mock_program_ids

    response = client.get("/plans/1/programs")

    assert response.status_code == 200
    assert response.json() == [10, 20, 30]

def test_get_programs_for_plan_empty(client, mock_service):
    mock_service.get_programs_for_plan.return_value = []

    response = client.get("/plans/1/programs")

    assert response.status_code == 200
    assert response.json() == []

def test_get_programs_for_plan_not_found(client, mock_service):
    mock_service.get_programs_for_plan.side_effect = EntityNotFoundException("Plan", 99)

    response = client.get("/plans/99/programs")

    assert response.status_code == 404


def test_get_plan_templates(client, mock_service):
    mock_service.get_plan_templates.return_value = [{
        "id": 3, "name": "4.5-year plan, Track A", "description": "Students who start with CS 1420.",
        "program": "Computer Science", "program_code": "CS", "duration": "4.5", "track": "A",
        "total_credits": 122, "semester_count": 9, "course_count": 16, "open_slot_count": 22,
        "source": "CS 4.5-year plans.pdf, January 2021",
    }]

    response = client.get("/plans/templates")

    assert response.status_code == 200
    [template] = response.json()
    assert template["id"] == 3 and template["semester_count"] == 9

def test_create_plan_with_template_passes_fields(client, mock_service, mock_plan):
    mock_service.create_plan.return_value = mock_plan[0]

    response = client.post("/plans/", json={
        "name": "My Plan",
        "semester_count": 9, "start_term": "fall", "start_year": 2026, "template_id": 3,
    })

    assert response.status_code == 201
    sent = mock_service.create_plan.call_args[0][0]
    assert sent.semester_count == 9 and sent.template_id == 3 and sent.start_year == 2026

def test_create_plan_rejects_bad_semester_count(client, mock_service):
    response = client.post("/plans/", json={"name": "My Plan", "semester_count": 0})

    assert response.status_code == 422


# -------------------- Unscheduled holding tray --------------------

def test_get_unscheduled_courses(client, mock_service):
    mock_service.get_unscheduled_courses.return_value = [7, 9]

    response = client.get("/plans/1/unscheduled")

    assert response.status_code == 200
    assert response.json() == [7, 9]
    mock_service.get_unscheduled_courses.assert_called_once_with(1, USER_ID)


def test_remove_unscheduled_course(client, mock_service):
    response = client.delete("/plans/1/unscheduled/7")

    assert response.status_code == 204
    mock_service.remove_unscheduled_course.assert_called_once_with(1, 7, USER_ID)


def test_remove_unscheduled_course_not_found(client, mock_service):
    mock_service.remove_unscheduled_course.side_effect = EntityNotFoundException("Unscheduled course", 7)

    assert client.delete("/plans/1/unscheduled/7").status_code == 404



def test_duplicate_plan(client, mock_service, mock_plan):
    mock_service.duplicate_plan.return_value = mock_plan[1]

    response = client.post("/plans/1/duplicate")

    assert response.status_code == 201
    assert response.json()["id"] == 2
    mock_service.duplicate_plan.assert_called_once_with(1, USER_ID)
