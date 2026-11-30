import pytest
from uuid import UUID
from app.exceptions.exceptions import EntityNotFoundException

def test_create_plan_passes_correct_data(plan_service, mock_plan_repository, sample_plan, sample_plan_create, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    plan_service.create_plan(sample_plan_create, user_id)
    created_plan = mock_plan_repository.createPlan.call_args[0][0]

    mock_plan_repository.createPlan.assert_called_once()
    assert created_plan.name == sample_plan_create.name
    assert created_plan.user_id == user_id

def test_create_plan_returns_plan(plan_service, mock_plan_repository, sample_plan, sample_plan_create, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    result = plan_service.create_plan(sample_plan_create, user_id)
    assert result == sample_plan

def test_get_plan_by_id_returns_plan(plan_service, mock_plan_repository, sample_plan, user_id):
    mock_plan_repository.getPlanById.return_value = sample_plan
    result = plan_service.get_plan_by_id(1, user_id)
    assert result == sample_plan
    mock_plan_repository.getPlanById.assert_called_once_with(1)


def test_get_plan_by_id_raises_when_not_found(plan_service, mock_plan_repository, user_id):
    mock_plan_repository.getPlanById.return_value = None
    with pytest.raises(EntityNotFoundException) as exc:
        plan_service.get_plan_by_id(1, user_id)
    assert "Plan" in str(exc.value)


def test_get_plan_by_id_hides_another_users_plan(plan_service, mock_plan_repository, sample_plan):
    mock_plan_repository.getPlanById.return_value = sample_plan
    with pytest.raises(EntityNotFoundException):
        plan_service.get_plan_by_id(1, UUID("00000000-0000-0000-0000-000000000999"))


def test_get_plans_by_user_id_returns_plans(plan_service, mock_plan_repository, sample_plan_list, user_id):
    mock_plan_repository.getPlansByUserId.return_value = sample_plan_list
    result = plan_service.get_plans_by_user_id(user_id)
    assert result == sample_plan_list
    mock_plan_repository.getPlansByUserId.assert_called_once_with(user_id)

# ── Timeline + suggested-plan templates ─────────────────────────────
from unittest.mock import MagicMock
from app.models.enums import Term
from app.models.schema import DegreeProgram, PlanTemplate, PlanTemplateItem, Semester
from app.schemas.plan import PlanCreate
from app.exceptions.exceptions import UnprocessableContentException


def _template(id=3, semester_count=3):
    return PlanTemplate(
        id=id, program_code="CS", duration="1.5", track="A",
        track_description="Students who start with CS 1420.", semester_count=semester_count,
        stated_total_credits=45, computed_total_credits=45.0,
        source_file="CS plans.pdf", source_updated="January 2021",
    )


def _item(semester, kind, dept=None, num=None, order=1, template_id=3, label="x"):
    return PlanTemplateItem(
        template_id=template_id, semester_index=semester, year_index=1, term="fall",
        sort_order=order, kind=kind, display_label=label, credits=3.0,
        department=dept, course_number=num,
    )


TEMPLATE_ITEMS = [
    _item(1, "course", "CS", 1420, 1),
    _item(1, "placeholder", order=2, label="Gen Ed"),  # gen ed slot
    _item(2, "course", "CS", 2420, 1),
    _item(2, "choice", "WRTG", 3014, 2),               # default of WRTG 3014 / 3015
    _item(3, "course", "CS", 2420, 1),                 # repeat -- placed once
    _item(3, "course", "CS", 9999, 2),                 # not in the catalog
]


def _echo_semesters(mock_semester_repository, slots=None):
    """Records every semester created, with or without courses, as (semester, course_ids).
    Pass a dict as `slots` to also collect each semester's open slots by semester number."""
    created = []
    def create(semester: Semester, course_ids=(), open_slots=()):
        semester.id = len(created) + 1
        created.append((semester, list(course_ids)))
        if slots is not None:
            slots[len(created)] = [s.label for s in open_slots]
        return semester
    mock_semester_repository.createSemester.side_effect = create
    mock_semester_repository.createSemesterWithCourses.side_effect = create
    return created


def _catalog(mock_course_repository, missing=(("CS", 9999),)):
    ids = {}
    def lookup(codes):
        result = {}
        for code in codes:
            if code in missing:
                continue
            course = MagicMock()
            course.id = ids.setdefault(code, len(ids) + 1)
            result[code] = course
        return result
    mock_course_repository.getCoursesByCodes.side_effect = lookup
    return ids


@pytest.fixture
def template_repo(mock_plan_template_repository):
    mock_plan_template_repository.getTemplateById.return_value = _template()
    mock_plan_template_repository.getItemsForTemplates.return_value = TEMPLATE_ITEMS
    return mock_plan_template_repository


def test_get_plan_templates_summarizes_each(plan_service, template_repo):
    program = DegreeProgram(code="CS", name="Computer Science B.S.", catalog_program_name="Computer Science")
    template_repo.getTemplates.return_value = [(_template(), program)]

    [summary] = plan_service.get_plan_templates()

    assert summary["id"] == 3
    assert summary["name"] == "1.5-year plan, Track A"
    assert summary["program"] == "Computer Science"
    assert summary["semester_count"] == 3
    assert summary["course_count"] == 5          # courses and choices, placeholder excluded
    assert summary["open_slot_count"] == 1
    assert summary["source"] == "CS plans.pdf, January 2021"
    template_repo.getItemsForTemplates.assert_called_once_with([3])


def test_create_plan_without_timeline_creates_no_semesters(plan_service, mock_plan_repository, mock_semester_repository, sample_plan, sample_plan_create, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    plan_service.create_plan(sample_plan_create, user_id)
    mock_semester_repository.createSemester.assert_not_called()
    mock_semester_repository.createSemesterWithCourses.assert_not_called()


def test_create_plan_with_timeline_creates_alternating_semesters(plan_service, mock_plan_repository, mock_semester_repository, sample_plan, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    created = _echo_semesters(mock_semester_repository)

    plan_service.create_plan(PlanCreate(name="P", semester_count=9, start_term=Term.FALL, start_year=2026), user_id)

    semesters = [s for s, _ in created]
    assert [(s.term, s.year) for s in semesters[:3]] == [(Term.FALL, 2026), (Term.SPRING, 2027), (Term.FALL, 2027)]
    assert len(semesters) == 9
    assert semesters[-1].title == "Fall 2030"
    assert all(s.plan_id == sample_plan.id for s in semesters)
    mock_semester_repository.createSemesterWithCourses.assert_not_called()


def test_create_plan_spring_start(plan_service, mock_plan_repository, mock_semester_repository, sample_plan, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    created = _echo_semesters(mock_semester_repository)

    plan_service.create_plan(PlanCreate(name="P", semester_count=3, start_term=Term.SPRING, start_year=2027), user_id)

    assert [s.title for s, _ in created] == ["Spring 2027", "Fall 2027", "Spring 2028"]


def test_create_plan_with_template_places_courses(plan_service, template_repo, mock_plan_repository, mock_semester_repository, mock_course_repository, sample_plan, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    created = _echo_semesters(mock_semester_repository)
    ids = _catalog(mock_course_repository)

    plan_service.create_plan(PlanCreate(name="P", start_year=2026, template_id=3), user_id)

    assert len(created) == 3                                          # template's own length
    assert created[0][1] == [ids[("CS", 1420)]]                       # placeholder left open
    assert created[1][1] == [ids[("CS", 2420)], ids[("WRTG", 3014)]]  # choice places its default
    assert created[2][1] == []                                        # repeat and missing course skipped
    template_repo.getTemplateById.assert_called_once_with(3)
    mock_course_repository.getCoursesByCodes.assert_called_once()     # one catalog lookup, not one per course


def test_create_plan_with_template_copies_open_slots(plan_service, template_repo, mock_plan_repository, mock_semester_repository, mock_course_repository, sample_plan, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    slots = {}
    _echo_semesters(mock_semester_repository, slots)
    _catalog(mock_course_repository)

    plan_service.create_plan(PlanCreate(name="P", start_year=2026, template_id=3), user_id)

    # The gen-ed placeholder in semester 1 becomes an open slot; courses and choices don't
    assert slots == {1: ["Gen Ed"], 2: [], 3: []}


def test_create_plan_with_template_and_longer_timeline_adds_empty_semesters(plan_service, template_repo, mock_plan_repository, mock_semester_repository, mock_course_repository, sample_plan, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    created = _echo_semesters(mock_semester_repository)
    _catalog(mock_course_repository)

    plan_service.create_plan(PlanCreate(name="P", semester_count=5, start_year=2026, template_id=3), user_id)

    assert len(created) == 5
    assert created[3][1] == [] and created[4][1] == []


def test_create_plan_with_template_and_shorter_timeline_drops_later_semesters(plan_service, template_repo, mock_plan_repository, mock_semester_repository, mock_course_repository, sample_plan, user_id):
    mock_plan_repository.createPlan.return_value = sample_plan
    created = _echo_semesters(mock_semester_repository)
    _catalog(mock_course_repository)

    plan_service.create_plan(PlanCreate(name="P", semester_count=1, start_year=2026, template_id=3), user_id)

    assert len(created) == 1
    assert len(created[0][1]) == 1


def test_create_plan_unknown_template_writes_nothing(plan_service, mock_plan_template_repository, mock_plan_repository, user_id):
    mock_plan_template_repository.getTemplateById.return_value = None
    with pytest.raises(EntityNotFoundException):
        plan_service.create_plan(PlanCreate(name="P", template_id=999), user_id)
    mock_plan_repository.createPlan.assert_not_called()


def test_create_plan_rejects_summer_start(plan_service, mock_plan_repository, user_id):
    with pytest.raises(UnprocessableContentException):
        plan_service.create_plan(PlanCreate(name="P", semester_count=8, start_term=Term.SUMMER), user_id)
    mock_plan_repository.createPlan.assert_not_called()



def test_duplicate_plan_names_the_copy(plan_service, mock_plan_repository, sample_plan, user_id):
    mock_plan_repository.getPlanById.return_value = sample_plan
    plan_service.duplicate_plan(1, user_id)
    mock_plan_repository.duplicatePlan.assert_called_once_with(1, "Test Plan (copy)")


def test_duplicate_plan_hides_another_users_plan(plan_service, mock_plan_repository, sample_plan):
    mock_plan_repository.getPlanById.return_value = sample_plan
    with pytest.raises(EntityNotFoundException):
        plan_service.duplicate_plan(1, UUID("00000000-0000-0000-0000-000000000999"))
    mock_plan_repository.duplicatePlan.assert_not_called()
