from app.models.schema import Plan, Semester, Program, PlanProgram
from app.models.enums import Term, ProgramType
from app.exceptions.exceptions import EntityNotFoundException
import pytest
from sqlmodel import select


def test_create_plan_success(plan_repo, setup_users):
    user = setup_users[0]

    plan = Plan(
        user_id=user.id,
        name="New Plan"
    )

    result = plan_repo.createPlan(plan)

    assert result.id is not None
    assert result.user_id == user.id
    assert result.name == "New Plan"

def test_get_plan_by_id_found(plan_repo, setup_plans):
    plan = setup_plans[0]

    result = plan_repo.getPlanById(plan.id)

    assert result is not None
    assert result.id == plan.id
    assert result.name == plan.name

def test_get_plan_by_id_not_found(plan_repo, setup_plans):
    result = plan_repo.getPlanById(999)
    assert result is None

def test_update_plan_name_success(plan_repo, setup_plans, session):
    plan = setup_plans[0]
    plan2 = setup_plans[1]

    result = plan_repo.updatePlanName(plan.id, "Updated Name")

    assert result.name == "Updated Name"
    assert result.id == plan.id

    db_plan = session.get(Plan, plan.id)
    db_plan2 = session.get(Plan, plan2.id)

    assert db_plan.name == "Updated Name"
    assert db_plan2.name == plan2.name

def test_update_plan_name_not_found(plan_repo):
    with pytest.raises(EntityNotFoundException):
        plan_repo.updatePlanName(999, "Does Not Exist")

def test_delete_plan_success(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    result = plan_repo.deletePlan(plan.id)

    assert result is True
    assert session.get(Plan, plan.id) is None

def test_delete_plan_not_found(plan_repo):
    result = plan_repo.deletePlan(999)

    assert result is False

def test_delete_plan_removes_semesters(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    s1 = Semester(plan_id=plan.id, term=Term.FALL, year=2025)
    s2 = Semester(plan_id=plan.id, term=Term.SPRING, year=2026)

    session.add_all([s1, s2])
    session.commit()

    plan_repo.deletePlan(plan.id)

    semesters = session.exec(
        select(Semester).where(Semester.plan_id == plan.id)
    ).all()

    assert semesters == []

def test_delete_plan_does_not_affect_other_semesters(plan_repo, setup_plans, session):
    plan1 = setup_plans[0]
    plan2 = setup_plans[1]

    s1 = Semester(plan_id=plan1.id, term=Term.FALL, year=2025)
    s2 = Semester(plan_id=plan2.id, term=Term.SPRING, year=2026)

    session.add_all([s1, s2])
    session.commit()

    plan_repo.deletePlan(plan1.id)

    remaining = session.exec(
        select(Semester).where(Semester.plan_id == plan2.id)
    ).all()

    assert len(remaining) == 1

def test_add_program_to_plan_success(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    program = Program(name="CS", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.refresh(program)

    plan_repo.addProgramToPlan(plan.id, program.id)

    result = session.get(PlanProgram, (plan.id, program.id))

    assert result is not None
    assert result.plan_id == plan.id
    assert result.program_id == program.id


def test_add_program_to_plan_plan_not_found(plan_repo, session):
    program = Program(name="CS", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.refresh(program)

    with pytest.raises(EntityNotFoundException):
        plan_repo.addProgramToPlan(999, program.id)


def test_add_program_to_plan_program_not_found(plan_repo, setup_plans):
    plan = setup_plans[0]

    with pytest.raises(EntityNotFoundException):
        plan_repo.addProgramToPlan(plan.id, 999)

def test_remove_program_from_plan_success(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    program = Program(name="CS", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.refresh(program)

    # add first
    plan_program = PlanProgram(plan_id=plan.id, program_id=program.id)
    session.add(plan_program)
    session.commit()

    result = plan_repo.removeProgramFromPlan(plan.id, program.id)

    assert result is True
    assert session.get(PlanProgram, (plan.id, program.id)) is None

def test_remove_program_from_plan_not_associated(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    program = Program(name="CS", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.refresh(program)

    result = plan_repo.removeProgramFromPlan(plan.id, program.id)
    assert result is False


def test_remove_program_from_plan_plan_not_found(plan_repo, setup_plans, session):
    program = Program(name="CS", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.refresh(program)

    with pytest.raises(EntityNotFoundException):
        plan_repo.removeProgramFromPlan(999, program.id)


def test_remove_program_from_plan_program_not_found(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    with pytest.raises(EntityNotFoundException):
        plan_repo.removeProgramFromPlan(plan.id, 999)

def test_remove_program_from_plan_isolated(plan_repo, setup_plans, session):
    plan1 = setup_plans[0]
    plan2 = setup_plans[1]

    program = Program(name="CS", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.refresh(program)

    # associate with both plans
    pp1 = PlanProgram(plan_id=plan1.id, program_id=program.id)
    pp2 = PlanProgram(plan_id=plan2.id, program_id=program.id)
    session.add_all([pp1, pp2])
    session.commit()

    plan_repo.removeProgramFromPlan(plan1.id, program.id)

    assert session.get(PlanProgram, (plan1.id, program.id)) is None
    assert session.get(PlanProgram, (plan2.id, program.id)) is not None

def test_get_programs_for_plan_success(plan_repo, setup_plans, session):
    plan = setup_plans[0]

    p1 = Program(name="CS", type=ProgramType.MAJOR)
    p2 = Program(name="Math", type=ProgramType.MINOR)
    session.add_all([p1, p2])
    session.commit()
    session.refresh(p1)
    session.refresh(p2)

    # associate programs
    pp1 = PlanProgram(plan_id=plan.id, program_id=p1.id)
    pp2 = PlanProgram(plan_id=plan.id, program_id=p2.id)
    session.add_all([pp1, pp2])
    session.commit()

    result = plan_repo.getProgramsForPlan(plan.id)
    assert set(result) == {p1.id, p2.id}

def test_get_programs_for_plan_empty(plan_repo, setup_plans):
    plan = setup_plans[0]

    result = plan_repo.getProgramsForPlan(plan.id)
    assert result == []


def test_get_programs_for_plan_not_found(plan_repo):
    with pytest.raises(EntityNotFoundException):
        plan_repo.getProgramsForPlan(999)

def test_get_programs_for_plan_isolated(plan_repo, setup_plans, session):
    plan1 = setup_plans[0]
    plan2 = setup_plans[1]

    p1 = Program(name="CS", type=ProgramType.MAJOR)
    p2 = Program(name="Math", type=ProgramType.MINOR)
    session.add_all([p1, p2])
    session.commit()
    session.refresh(p1)
    session.refresh(p2)

    pp1 = PlanProgram(plan_id=plan1.id, program_id=p1.id)
    pp2 = PlanProgram(plan_id=plan2.id, program_id=p2.id)
    session.add_all([pp1, pp2])
    session.commit()

    result = plan_repo.getProgramsForPlan(plan1.id)
    assert result == [p1.id]


# -------------------- duplicatePlan --------------------

def test_duplicate_plan_copies_everything(plan_repo, setup_semesters, setup_courses_for_semester, session):
    from sqlmodel import select
    from app.models.schema import PlanProgram, Program, SemesterCourse, SemesterSlot, UnscheduledCourse, Semester
    from app.models.enums import ProgramType
    from app.repositories.semester_repository import SemesterRepository
    sem_repo = SemesterRepository(session)
    fall, spring = setup_semesters[0], setup_semesters[1]
    intro, calc = setup_courses_for_semester
    program = Program(name="Computer Science", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.add(PlanProgram(plan_id=fall.plan_id, program_id=program.id))
    session.add(SemesterSlot(semester_id=spring.id, label="Gen Ed (DV)", credits=3.0))
    session.commit()
    sem_repo.addCourseToSemester(fall.id, intro.id, prereqs_confirmed=True)
    session.add(UnscheduledCourse(plan_id=fall.plan_id, course_id=calc.id))
    session.commit()

    copy = plan_repo.duplicatePlan(fall.plan_id, "Plan A (copy)")

    assert copy.id != fall.plan_id and copy.name == "Plan A (copy)" and copy.user_id == fall.plan.user_id
    sems = {s.title: s for s in session.exec(select(Semester).where(Semester.plan_id == copy.id)).all()}
    assert set(sems) == {"Fall 2026", "Spring 2027"}
    placed = session.exec(select(SemesterCourse).where(SemesterCourse.semester_id == sems["Fall 2026"].id)).all()
    assert [(p.course_id, p.prereqs_confirmed) for p in placed] == [(intro.id, True)]
    slots = session.exec(select(SemesterSlot).where(SemesterSlot.semester_id == sems["Spring 2027"].id)).all()
    assert [s.label for s in slots] == ["Gen Ed (DV)"]
    assert plan_repo.getProgramsForPlan(copy.id) == [program.id]
    assert sem_repo.getUnscheduledCourseIds(copy.id) == [calc.id]


def test_duplicate_is_independent(plan_repo, setup_semesters, setup_courses_for_semester, session):
    from app.repositories.semester_repository import SemesterRepository
    sem_repo = SemesterRepository(session)
    fall = setup_semesters[0]
    sem_repo.addCourseToSemester(fall.id, setup_courses_for_semester[0].id)

    plan_repo.duplicatePlan(fall.plan_id, "copy")
    sem_repo.removeCourseFromSemester(fall.id, setup_courses_for_semester[0].id)

    copies = [p for p in plan_repo.getPlansByUserId(fall.plan.user_id) if p.name == "copy"]
    copy_sems = sem_repo.getSemestersByPlanId(copies[0].id)
    assert any(sem_repo.getCoursesForSemester(s.id) for s in copy_sems)


def test_delete_plan_removes_everything_in_it(plan_repo, setup_semesters, setup_courses_for_semester, session):
    """Doesn't rely on ON DELETE CASCADE, which the live database lacks on some tables."""
    from sqlmodel import select
    from app.models.schema import PlanProgram, Program, SemesterCourse, SemesterSlot, UnscheduledCourse, Semester
    from app.models.enums import ProgramType
    from app.repositories.semester_repository import SemesterRepository
    fall = setup_semesters[0]
    plan_id = fall.plan_id
    intro, calc = setup_courses_for_semester
    program = Program(name="Computer Science", type=ProgramType.MAJOR)
    session.add(program)
    session.commit()
    session.add(PlanProgram(plan_id=plan_id, program_id=program.id))
    session.add(SemesterSlot(semester_id=fall.id, label="Gen Ed (DV)", credits=3.0))
    session.add(UnscheduledCourse(plan_id=plan_id, course_id=calc.id))
    session.commit()
    SemesterRepository(session).addCourseToSemester(fall.id, intro.id)
    semester_ids = [s.id for s in setup_semesters if s.plan_id == plan_id]

    assert plan_repo.deletePlan(plan_id) is True

    assert session.exec(select(Semester).where(Semester.plan_id == plan_id)).all() == []
    assert session.exec(select(SemesterCourse).where(SemesterCourse.semester_id.in_(semester_ids))).all() == []
    assert session.exec(select(SemesterSlot).where(SemesterSlot.semester_id.in_(semester_ids))).all() == []
    assert session.exec(select(UnscheduledCourse).where(UnscheduledCourse.plan_id == plan_id)).all() == []
    assert session.exec(select(PlanProgram).where(PlanProgram.plan_id == plan_id)).all() == []
