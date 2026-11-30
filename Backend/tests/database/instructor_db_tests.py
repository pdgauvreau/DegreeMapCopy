from datetime import datetime, timedelta

import pytest

from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import CourseInstructor, ProfessorRating
from app.services.instructor_service import InstructorService, display_name, term_label
from app.services.rate_my_professors import Professor, RateMyProfessorsError


class FakeRMP:
    """Answers from a dict of schedule name -> Professor (absent: no page), counting lookups."""
    def __init__(self, professors=None, down=False):
        self.professors = professors or {}
        self.down = down
        self.asked = []

    def find(self, name):
        self.asked.append(name)
        if self.down:
            raise RateMyProfessorsError("unreachable")
        return self.professors.get(name)


HEISLER = Professor(rmp_id=2925438, department="Computer Science", avg_rating=2.5, avg_difficulty=3.7,
                    would_take_again=45.3, num_ratings=75)


@pytest.fixture
def cs1400(session, setup_courses):
    course = setup_courses[0]
    session.add_all([
        CourseInstructor(course_id=course.id, name="Heisler, Eric", term_code=1268),
        CourseInstructor(course_id=course.id, name="Smith, Jane", term_code=1264),
    ])
    session.commit()
    return course


def test_instructors_come_latest_term_first_with_their_ratings(session, cs1400):
    rmp = FakeRMP({"Heisler, Eric": HEISLER})
    heisler, smith = InstructorService(session, rmp).get_instructors(cs1400.id)

    assert (heisler["name"], heisler["last_taught"]) == ("Eric Heisler", "Fall 2026")
    assert heisler["avg_rating"] == 2.5 and heisler["num_ratings"] == 75
    assert heisler["rmp_url"] == "https://www.ratemyprofessors.com/professor/2925438"

    # Not on RMP: no rating, but a search link
    assert smith["last_taught"] == "Spring 2026"
    assert smith["rating_checked"] and smith["rmp_url"] is None and smith["avg_rating"] is None
    assert smith["search_url"].endswith("/search/professors/1606?q=Jane%20Smith")


def test_ratings_are_cached_for_a_week(session, cs1400):
    rmp = FakeRMP({"Heisler, Eric": HEISLER})
    InstructorService(session, rmp).get_instructors(cs1400.id)
    InstructorService(session, rmp).get_instructors(cs1400.id)
    assert sorted(rmp.asked) == ["Heisler, Eric", "Smith, Jane"]

    session.get(ProfessorRating, "Heisler, Eric").fetched_at = datetime.now() - timedelta(days=8)
    session.commit()
    InstructorService(session, rmp).get_instructors(cs1400.id)
    assert rmp.asked[-1] == "Heisler, Eric" and len(rmp.asked) == 3


def test_when_rmp_is_down_the_cached_rating_is_kept(session, cs1400):
    InstructorService(session, FakeRMP({"Heisler, Eric": HEISLER})).get_instructors(cs1400.id)
    session.get(ProfessorRating, "Heisler, Eric").fetched_at = datetime.now() - timedelta(days=8)
    session.commit()

    heisler, _ = InstructorService(session, FakeRMP(down=True)).get_instructors(cs1400.id)
    assert heisler["avg_rating"] == 2.5


def test_when_rmp_is_down_and_nothing_is_cached_the_instructors_still_show(session, cs1400):
    found = InstructorService(session, FakeRMP(down=True)).get_instructors(cs1400.id)
    assert [i["name"] for i in found] == ["Eric Heisler", "Jane Smith"]
    assert not any(i["rating_checked"] for i in found)
    assert session.get(ProfessorRating, "Smith, Jane") is None   # tried again next time


def test_a_course_nobody_is_listed_for_has_no_instructors(session, setup_courses):
    rmp = FakeRMP()
    assert InstructorService(session, rmp).get_instructors(setup_courses[1].id) == []
    assert rmp.asked == []


def test_unknown_course_is_not_found(session):
    with pytest.raises(EntityNotFoundException):
        InstructorService(session, FakeRMP()).get_instructors(9999)


def test_display_names():
    assert display_name("Heisler, Eric") == "Eric Heisler"
    assert display_name("De St Germain, H. James 'Jim'") == "Jim De St Germain"
    assert display_name("Staff Member") == "Staff Member"


def test_term_labels():
    assert [term_label(c) for c in (1264, 1266, 1268, 1274)] == ["Spring 2026", "Summer 2026", "Fall 2026", "Spring 2027"]
