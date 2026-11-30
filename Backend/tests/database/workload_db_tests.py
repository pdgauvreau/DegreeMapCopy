import pytest

from app.exceptions.exceptions import EntityNotFoundException
from app.services.workload_service import WorkloadService, estimate_difficulty


@pytest.fixture
def service(session):
    return WorkloadService(session)


def test_unrated_courses_are_estimated_from_their_level(service, setup_courses, setup_users):
    cs1410, _, _, cs3500 = setup_courses
    found = {w["course_id"]: w for w in service.get_workload([cs1410.id, cs3500.id], setup_users[0].id)}
    assert found[cs1410.id]["estimated"] and found[cs1410.id]["difficulty"] == 2.0
    assert found[cs3500.id]["difficulty"] == 3.0
    assert found[cs3500.id]["rating_count"] == 0


def test_ratings_are_averaged_across_students(service, setup_courses, setup_users):
    course = setup_courses[1]
    alice, bob = setup_users
    service.rate(course.id, alice.id, 5, 12)
    result = service.rate(course.id, bob.id, 2, None)
    assert result["difficulty"] == 3.5
    assert result["hours_per_week"] == 12
    assert result["rating_count"] == 2 and not result["estimated"]
    assert result["my_difficulty"] == 2


def test_rating_again_replaces_the_students_rating(service, setup_courses, setup_users):
    course = setup_courses[0]
    service.rate(course.id, setup_users[0].id, 1, None)
    result = service.rate(course.id, setup_users[0].id, 4, 6)
    assert (result["difficulty"], result["rating_count"], result["my_hours_per_week"]) == (4.0, 1, 6)


def test_clearing_a_rating_falls_back_to_the_estimate(service, setup_courses, setup_users):
    course = setup_courses[0]
    service.rate(course.id, setup_users[0].id, 5, None)
    result = service.clear_rating(course.id, setup_users[0].id)
    assert result["estimated"] and result["my_difficulty"] is None


def test_rating_an_unknown_course_is_not_found(service, setup_users):
    with pytest.raises(EntityNotFoundException):
        service.rate(9999, setup_users[0].id, 3, None)


def test_estimates_rise_with_level():
    assert estimate_difficulty(1010) < estimate_difficulty(2420) < estimate_difficulty(4150) < estimate_difficulty(6000)
