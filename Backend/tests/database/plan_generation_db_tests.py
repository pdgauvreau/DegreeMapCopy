import pytest

from app.exceptions.exceptions import EntityNotFoundException
from app.models.enums import Term
from app.models.schema import CompletedCourse, RequirementCategoryCourse, Semester, SemesterCourse
from app.schemas.plan_generation import ApplyGeneratedPlanRequest, ApplySemester, GeneratePlanRequest
from app.services.gen_ed_service import GenEdService
from app.services.plan_generation_service import PlanGenerationService


@pytest.fixture
def service(plan_repo, req_category_repo, semester_repo, user_repo, course_repo):
    return PlanGenerationService(plan_repo, req_category_repo, semester_repo, user_repo, course_repo,
                                 gen_ed_service=GenEdService(course_repo, requirements=()))


@pytest.fixture
def cs_plan(session, setup_plans, setup_prereqs, setup_categories, plan_repo):
    """Plan A for CS: core = CS 1410, 2420, 3500 (a chain), 9 credits."""
    plan = setup_plans[0]
    core = setup_categories[0]
    core.required_credits = 9
    session.add(core)
    for course in (setup_prereqs[0], setup_prereqs[1], setup_prereqs[3]):
        session.add(RequirementCategoryCourse(requirement_category_id=core.id, course_id=course.id))
    session.commit()
    plan_repo.addProgramToPlan(plan.id, core.program_id)
    return plan


def _request(**kw):
    return GeneratePlanRequest(**{"start_term": Term.FALL, "start_year": 2026, "end_term": Term.SPRING, "end_year": 2028, **kw})


def test_generates_a_plan_in_prerequisite_order(service, cs_plan):
    result = service.generate(cs_plan.id, cs_plan.user_id, _request())
    variant = result["variants"][0]
    order = [c["code"] for s in variant["semesters"] for c in s["courses"]]
    assert order == ["CS 1410", "CS 2420", "CS 3500"]
    assert len(variant["semesters"]) == 4
    assert variant["unmet"] == ["CS Electives"]   # the fixture lists no electives


def test_completed_courses_go_into_earlier_coursework(service, session, cs_plan, setup_prereqs):
    session.add(CompletedCourse(user_id=cs_plan.user_id, course_id=setup_prereqs[0].id))
    session.commit()
    result = service.generate(cs_plan.id, cs_plan.user_id, _request())
    assert [(p["term"], p["year"], p["title"]) for p in result["prior"]] == [(Term.SPRING, 2026, "Earlier coursework")]
    codes = [c["code"] for s in result["variants"][0]["semesters"] for c in s["courses"]]
    assert "CS 1410" not in codes


def test_semesters_before_the_timeline_are_kept(service, session, cs_plan, setup_prereqs):
    past = Semester(plan_id=cs_plan.id, title="Fall 2025", term=Term.FALL, year=2025)
    session.add(past)
    session.commit()
    session.add(SemesterCourse(semester_id=past.id, course_id=setup_prereqs[0].id))
    session.commit()
    result = service.generate(cs_plan.id, cs_plan.user_id, _request())
    assert result["prior"][0]["title"] == "Fall 2025"
    first = result["variants"][0]["semesters"][0]["courses"]
    assert [c["code"] for c in first] == ["CS 2420"]


def test_another_students_plan_is_not_found(service, cs_plan, setup_users):
    with pytest.raises(EntityNotFoundException):
        service.generate(cs_plan.id, setup_users[1].id, _request())


def test_apply_creates_a_new_plan_with_the_programs(service, cs_plan, plan_repo, semester_repo, setup_prereqs):
    request = ApplyGeneratedPlanRequest(name="Generated", semesters=[
        ApplySemester(term=Term.FALL, year=2026, course_ids=[setup_prereqs[0].id], elective_slots=2),
        ApplySemester(term=Term.SPRING, year=2027, course_ids=[setup_prereqs[1].id]),
    ])
    plan = service.apply(cs_plan.id, cs_plan.user_id, request)
    assert plan.id != cs_plan.id and plan.name == "Generated"
    assert plan_repo.getProgramsForPlan(plan.id) == plan_repo.getProgramsForPlan(cs_plan.id)
    assert len(semester_repo.getSemestersByPlanId(plan.id)) == 2
    assert len(semester_repo.getSlotsByPlanId(plan.id)) == 2
