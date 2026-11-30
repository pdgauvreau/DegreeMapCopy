"""AccessService: a plan, semester or slot is only found for the student who owns it."""
from uuid import uuid4

import pytest

from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import SemesterSlot
from app.services.access_service import AccessService


@pytest.fixture
def access(session):
    return AccessService(session)


def test_owner_gets_their_plan_semester_and_slot(access, setup_semesters, setup_users, session):
    fall = setup_semesters[0]
    owner = setup_users[0].id               # plans 1 and 2 belong to the first user
    slot = SemesterSlot(semester_id=fall.id, label="Gen Ed", credits=3.0)
    session.add(slot)
    session.commit()

    assert access.plan(fall.plan_id, owner).id == fall.plan_id
    assert access.semester(fall.id, owner).id == fall.id
    assert access.slot(slot.id, owner).id == slot.id


def test_someone_else_gets_not_found(access, setup_semesters, setup_users, session):
    fall = setup_semesters[0]
    other = setup_users[1].id
    slot = SemesterSlot(semester_id=fall.id, label="Gen Ed", credits=3.0)
    session.add(slot)
    session.commit()

    for check, key in [(access.plan, fall.plan_id), (access.semester, fall.id), (access.slot, slot.id)]:
        with pytest.raises(EntityNotFoundException):
            check(key, other)


def test_missing_things_are_not_found(access, setup_users):
    for check in (access.plan, access.semester, access.slot):
        with pytest.raises(EntityNotFoundException):
            check(99999, uuid4())
