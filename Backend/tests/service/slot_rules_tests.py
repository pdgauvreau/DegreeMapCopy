import pytest
from app.services.slot_rules import EXPLORATION_CODES, slot_rule


@pytest.mark.parametrize("label, codes, min_number", [
    ("Gen Ed", EXPLORATION_CODES, None),
    ("Gen Ed (DV)", ("DV",), None),
    ("Gen Ed (IR)", ("IR",), None),
    ("Gen Ed (IR, 3000+)", ("IR",), 3000),
    ("Gen Ed (3000+)", EXPLORATION_CODES, 3000),
    ("American Institutions", ("AI",), None),
    ("American Institutions (AI)", ("AI",), None),
])
def test_gen_ed_slots(label, codes, min_number):
    rule = slot_rule(label)
    assert rule.gen_ed_codes == codes
    assert rule.min_course_number == min_number
    assert rule.category is None


@pytest.mark.parametrize("label, category", [
    ("CS Elective", "CS Electives"),
    ("Math/Science Elective", "Math/Science Elective"),
    ("SD Elective", "SD Electives"),
    ("Des/Mgt/Ent Elective", "Design/Management/Entrepreneurship"),
    ("Data Domain", "Data Domain Electives"),
    ("Data Domain Elective", "Data Domain Electives"),
    ("Data Analysis", "Data Analysis Breadth Electives"),
    ("Data Analysis Elective", "Data Analysis Breadth Electives"),
    ("Data Analysis Breadth Elective", "Data Analysis Breadth Electives"),
])
def test_category_slots(label, category):
    rule = slot_rule(label)
    assert rule.category == category
    assert rule.gen_ed_codes == ()


@pytest.mark.parametrize("label", ["Free Elective, if needed", "Free elective, if needed", "Some New Elective"])
def test_search_only_slots(label):
    rule = slot_rule(label)
    assert rule.gen_ed_codes == () and rule.category is None
    assert "Search the catalog" in rule.description
