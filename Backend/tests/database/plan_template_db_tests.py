import pytest
from app.models.schema import DegreeProgram, PlanTemplate, PlanTemplateItem
from app.repositories.plan_template_repository import PlanTemplateRepository


@pytest.fixture
def template_repo(session):
    return PlanTemplateRepository(session)


@pytest.fixture
def setup_templates(session):
    session.add_all([
        DegreeProgram(code="CS", name="Computer Science B.S.", catalog_program_name="Computer Science"),
        DegreeProgram(code="DS", name="Data Science B.S.", catalog_program_name="Data Science"),
    ])
    templates = [
        PlanTemplate(id=1, program_code="CS", duration="4.5", track="A", track_description="a",
                     semester_count=9, stated_total_credits=122, computed_total_credits=122,
                     source_file="f", source_updated="u"),
        PlanTemplate(id=2, program_code="CS", duration="4", track="A", track_description="b",
                     semester_count=8, stated_total_credits=122, computed_total_credits=122,
                     source_file="f", source_updated="u"),
        PlanTemplate(id=3, program_code="DS", duration="4", track="B", track_description="c",
                     semester_count=8, stated_total_credits=121, computed_total_credits=121,
                     source_file="f", source_updated="u"),
    ]
    session.add_all(templates)
    session.add_all([
        PlanTemplateItem(template_id=1, semester_index=2, year_index=1, term="spring", sort_order=1,
                         kind="choice", display_label="WRTG 3014 or 3015", credits=3,
                         department="WRTG", course_number=3014, options=["WRTG 3014", "WRTG 3015"],
                         attributes=["upper_division_writing"]),
        PlanTemplateItem(template_id=1, semester_index=1, year_index=1, term="fall", sort_order=2,
                         kind="placeholder", display_label="Gen Ed", credits=3, placeholder_category="gen_ed"),
        PlanTemplateItem(template_id=1, semester_index=1, year_index=1, term="fall", sort_order=1,
                         kind="course", display_label="CS 1420", credits=4, department="CS", course_number=1420),
        PlanTemplateItem(template_id=2, semester_index=1, year_index=1, term="fall", sort_order=1,
                         kind="course", display_label="CS 1410", credits=4, department="CS", course_number=1410),
    ])
    session.commit()
    return templates


def test_get_templates_joins_program_and_orders(template_repo, setup_templates):
    rows = template_repo.getTemplates()

    assert [(t.id, p.code) for t, p in rows] == [(2, "CS"), (1, "CS"), (3, "DS")]
    assert rows[0][1].catalog_program_name == "Computer Science"


def test_get_template_by_id(template_repo, setup_templates):
    assert template_repo.getTemplateById(1).duration == "4.5"
    assert template_repo.getTemplateById(99) is None


def test_get_items_for_templates_ordered(template_repo, setup_templates):
    items = template_repo.getItemsForTemplates([1])

    assert [(i.semester_index, i.sort_order) for i in items] == [(1, 1), (1, 2), (2, 1)]
    assert items[2].options == ["WRTG 3014", "WRTG 3015"]
    assert items[1].attributes == []


def test_get_items_for_templates_empty(template_repo):
    assert template_repo.getItemsForTemplates([]) == []
