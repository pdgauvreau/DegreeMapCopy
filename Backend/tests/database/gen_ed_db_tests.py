"""
Gen-ed requirements end to end against the SQLite test database:
CourseRepository.getCoursesWithAttributes and GenEdService.
"""

from app.models.schema import Course
from app.services.gen_ed_service import GenEdService, load_gen_ed_requirements

REQUIREMENTS = (
    {"code": "HF", "name": "Humanities Exploration", "group": "general_education", "required_credits": 6},
    {"code": "DV", "name": "Diversity", "group": "bachelors", "required_credits": 3},
)


def _add(session, dept, num, attributes):
    course = Course(department=dept, course_number=num, name=f"{dept} {num}", credits=3,
                    description="", attributes=attributes)
    session.add(course)
    session.commit()
    return course


def test_get_courses_with_attributes_skips_plain_courses(session, course_repo):
    _add(session, "CS", 1400, [])
    hist = _add(session, "HIST", 1700, ["AI"])
    art = _add(session, "ART", 1010, ["FF"])

    assert [c.id for c in course_repo.getCoursesWithAttributes()] == [art.id, hist.id]


def test_service_groups_courses_under_each_designation(session, course_repo):
    dvhf = _add(session, "ANTH", 1050, ["DV", "HF"])
    hf = _add(session, "PHIL", 1000, ["HF"])
    _add(session, "ART", 1010, ["FF"])  # not a listed requirement

    result = GenEdService(course_repo, REQUIREMENTS).get_requirements()

    assert [(r["code"], [c.id for c in r["courses"]]) for r in result] == [
        ("HF", [dvhf.id, hf.id]),
        ("DV", [dvhf.id]),
    ]


def test_requirement_with_no_courses_is_still_listed(course_repo):
    result = GenEdService(course_repo, REQUIREMENTS).get_requirements()
    assert [(r["code"], r["courses"]) for r in result] == [("HF", []), ("DV", [])]


def test_gen_ed_file_is_valid():
    reqs = load_gen_ed_requirements()
    assert reqs, "data/gen_ed.json lists no requirements"
    assert len({r["code"] for r in reqs}) == len(reqs)
    assert all(r["group"] in ("general_education", "bachelors") and r["required_credits"] > 0 for r in reqs)
