from app.models.schema import Course
from app.services.special_requirement_service import SpecialRequirementService, load_special_requirements


def _add(session, dept, num, name):
    course = Course(department=dept, course_number=num, name=name, credits=3, description="")
    session.add(course)
    session.commit()
    return course


def _codes(result, code):
    req = next(r for r in result if r["code"] == code)
    return sorted(f"{c.department} {c.course_number}" for c in req["courses"])


def test_rules_find_courses_by_department_name_and_code(session):
    _add(session, "HONOR", 1010, "HONOR 1010")
    _add(session, "ENGL", 2211, "Writing In Honors")
    _add(session, "EDU", 4999, "Honors Thesis/Project")
    _add(session, "CS", 4000, "CS 4000")
    _add(session, "ECE", 4710, "Comptr Eng Sr Project")
    _add(session, "SPAN", 3940, "Community Engaged Learn")
    _add(session, "CS", 1410, "Object-Oriented Programming")
    result = SpecialRequirementService(session).get_requirements()
    # A thesis is its own requirement, not honors coursework
    assert _codes(result, "HON") == ["ENGL 2211", "HONOR 1010"]
    assert _codes(result, "HONT") == ["EDU 4999"]
    assert _codes(result, "CAP") == ["CS 4000", "ECE 4710"]
    assert _codes(result, "CEL") == ["SPAN 3940"]


def test_study_abroad_credits_list_no_courses(session):
    _add(session, "HONOR", 1010, "HONOR 1010")
    abroad = next(r for r in SpecialRequirementService(session).get_requirements() if r["rule"] == "abroad_credits")
    assert abroad["courses"] == []


def test_a_requirement_with_no_rules_lists_nothing(session):
    _add(session, "CS", 1410, "Intro")
    service = SpecialRequirementService(session, requirements=({"code": "X", "name": "X", "group": "honors", "required_credits": 3},))
    assert service.get_requirements()[0]["courses"] == []


def test_special_requirements_file_is_valid():
    reqs = load_special_requirements()
    assert reqs
    for req in reqs:
        assert req["group"] in ("honors", "experiential")
        assert req["required_credits"] > 0
        assert req.get("rule", "courses") in ("courses", "abroad_credits")
