from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app.main import app
from app.models.schema import PlanAnnotation
from app.routers.annotation_router import get_annotation_service
from app.routers.plan_router import get_plan_service
from app.services.annotation_service import make_advisor_token
from tests.router.conftest import USER_ID


@pytest.fixture
def service():
    mock = MagicMock()
    app.dependency_overrides[get_annotation_service] = lambda: mock
    return mock


@pytest.fixture
def plans():
    mock = MagicMock()
    app.dependency_overrides[get_plan_service] = lambda: mock
    return mock


def _note(**kw):
    return PlanAnnotation(id=1, plan_id=7, author_name="Dr. Lee", body="Hi", created_at=datetime(2026, 10, 1), **kw)


def test_unseen_counts_are_not_read_as_a_plan_id(client, service):
    service.unseen_counts.return_value = [{"plan_id": 7, "count": 2}]
    res = client.get("/plans/annotations/unseen")
    assert res.status_code == 200 and res.json() == [{"plan_id": 7, "count": 2}]
    service.unseen_counts.assert_called_once_with(USER_ID)


def test_advisor_link_checks_ownership(client, plans):
    res = client.post("/plans/7/advisor-link")
    assert res.status_code == 200 and res.json()["token"]
    plans.get_plan_by_id.assert_called_once_with(7, USER_ID)


def test_advisor_reads_the_plan_without_signing_in(anonymous_client, service, plans):
    plans.get_shared_plan.return_value = {"plan": {"id": 7}, "semesters": []}
    service.list_for_plan.return_value = [_note()]
    token, _ = make_advisor_token(7)
    res = anonymous_client.get(f"/plans/advise/{token}")
    assert res.status_code == 200
    assert res.json()["annotations"][0]["body"] == "Hi"
    plans.get_shared_plan.assert_called_once_with(7)


def test_a_share_link_is_not_an_advisor_link(anonymous_client, service, plans):
    import jwt
    from app.core.config import settings
    share = jwt.encode({"sub": "7", "scope": "plan_share"}, settings.share_token_secret, algorithm="HS256")
    res = anonymous_client.post(f"/plans/advise/{share}/annotations", json={"author_name": "X", "body": "Y"})
    assert res.status_code == 404
    service.add.assert_not_called()


def test_advisor_adds_a_note(anonymous_client, service):
    service.add.return_value = _note(semester_id=3, course_id=4)
    token, _ = make_advisor_token(7)
    res = anonymous_client.post(f"/plans/advise/{token}/annotations",
                                json={"semester_id": 3, "course_id": 4, "author_name": "Dr. Lee", "body": "Hi"})
    assert res.status_code == 201
    service.add.assert_called_once_with(7, 3, 4, "Dr. Lee", "Hi")
