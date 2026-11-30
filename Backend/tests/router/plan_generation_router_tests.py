from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app.main import app
from app.routers.plan_router import get_plan_generation_service
from tests.router.conftest import USER_ID


@pytest.fixture
def service():
    mock = MagicMock()
    app.dependency_overrides[get_plan_generation_service] = lambda: mock
    return mock


def test_generate_returns_the_variants(client, service):
    course = {"id": 1, "code": "CS 1410", "name": "OOP", "credits": 4}
    service.generate.return_value = {
        "prior": [],
        "variants": [{
            "strategy": "direct", "label": "Fewest prerequisites", "description": "...",
            "semesters": [{"term": "fall", "year": 2026, "title": None, "courses": [course], "elective_slots": 1, "credits": 7}],
            "unscheduled": [], "unmet": [], "total_credits": 7, "heaviest_semester": 7,
        }],
    }
    res = client.post("/plans/5/generate", json={"start_year": 2026, "end_year": 2030})
    assert res.status_code == 200
    assert res.json()["variants"][0]["semesters"][0]["courses"][0]["code"] == "CS 1410"
    plan_id, user_id, request = service.generate.call_args.args
    assert (plan_id, user_id, request.start_term.value, request.max_credits) == (5, USER_ID, "fall", 16)


def test_generate_rejects_an_impossible_credit_cap(client, service):
    res = client.post("/plans/5/generate", json={"start_year": 2026, "end_year": 2030, "max_credits": 40})
    assert res.status_code == 422
    service.generate.assert_not_called()


def test_apply_returns_the_new_plan(client, service):
    plan = MagicMock(id=9, user_id=USER_ID, created_at=datetime(2026, 1, 1))
    plan.name = "Generated"
    service.apply.return_value = plan
    res = client.post("/plans/5/generate/apply", json={
        "name": "Generated", "semesters": [{"term": "fall", "year": 2026, "course_ids": [1, 2], "elective_slots": 1}],
    })
    assert res.status_code == 201
    assert res.json()["id"] == 9
