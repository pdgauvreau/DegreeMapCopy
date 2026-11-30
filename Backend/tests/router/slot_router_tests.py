import pytest
from unittest.mock import MagicMock
from app.main import app
from app.exceptions.exceptions import EntityNotFoundException, InvalidOperationException
from app.routers.slot_router import get_slot_service
from app.services.slot_service import SlotService

SLOT = {"id": 5, "semester_id": 1, "label": "Gen Ed (DV)", "credits": 3.0, "sort_order": 2, "is_optional": False}
COURSE = {"id": 7, "department": "HIST", "course_number": 1700, "name": "American Civilization",
          "credits": 3.0, "description": "", "terms_offered": None}


@pytest.fixture
def mock_slot_service():
    mock = MagicMock(spec=SlotService)
    app.dependency_overrides[get_slot_service] = lambda: mock
    return mock


def test_get_slot_options(client, mock_slot_service):
    mock_slot_service.get_options.return_value = {
        "slot": SLOT, "description": "Courses with the DV designation", "courses": [COURSE]}

    response = client.get("/slots/5/options")

    assert response.status_code == 200
    body = response.json()
    assert body["slot"]["label"] == "Gen Ed (DV)"
    assert [c["id"] for c in body["courses"]] == [7]
    mock_slot_service.get_options.assert_called_once_with(5)


def test_get_slot_options_not_found(client, mock_slot_service):
    mock_slot_service.get_options.side_effect = EntityNotFoundException("Slot", 99)

    assert client.get("/slots/99/options").status_code == 404


def test_fill_slot(client, mock_slot_service):
    response = client.put("/slots/5/course/7")

    assert response.status_code == 204
    mock_slot_service.fill.assert_called_once_with(5, 7, ignore_prereqs=False)


def test_fill_slot_with_prereq_confirmation(client, mock_slot_service):
    client.put("/slots/5/course/7?ignore_prereqs=true")

    mock_slot_service.fill.assert_called_once_with(5, 7, ignore_prereqs=True)


def test_fill_slot_unmet_prereqs(client, mock_slot_service):
    mock_slot_service.fill.side_effect = InvalidOperationException("Prerequisites not satisfied: CS 1410")

    response = client.put("/slots/5/course/7")

    assert response.status_code >= 400
    assert "CS 1410" in response.text


def test_delete_slot(client, mock_slot_service):
    response = client.delete("/slots/5")

    assert response.status_code == 204
    mock_slot_service.delete.assert_called_once_with(5)



def test_slot_routes_require_sign_in(anonymous_client, mock_slot_service):
    assert anonymous_client.get("/slots/5/options").status_code in (401, 403)
    assert anonymous_client.delete("/slots/5").status_code in (401, 403)
    assert not mock_slot_service.method_calls


def test_another_users_slot_is_not_found(client, mock_slot_service, access):
    from app.exceptions.exceptions import EntityNotFoundException
    access.slot.side_effect = EntityNotFoundException("Slot", 5)

    assert client.put("/slots/5/course/7").status_code == 404
    mock_slot_service.fill.assert_not_called()
