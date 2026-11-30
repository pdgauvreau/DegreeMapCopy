import os

# Tests never reach Supabase. These keep app settings importable without a .env
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")

from sqlmodel import SQLModel, Session, StaticPool, create_engine
from app.repositories.user_repository import UserRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.semester_repository import SemesterRepository
from app.repositories.course_repository import CourseRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
import pytest
from app.models.schema import User, Plan, Semester, Course, Program, RequirementCategory, CoursePrerequisite
from app.models.enums import Term, ProgramType

@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

@pytest.fixture
def course_repo(session):
    return CourseRepository(session)


@pytest.fixture
def program_repo(session):
    return ProgramRepository(session)

@pytest.fixture
def req_category_repo(session):
    return RequirementCategoryRepository(session)

@pytest.fixture
def user_repo(session):
    return UserRepository(session)

@pytest.fixture
def plan_repo(session):
    return PlanRepository(session)

@pytest.fixture
def semester_repo(session):
    return SemesterRepository(session)


@pytest.fixture
def setup_courses(session):
    c1 = Course(
        department="CS",
        course_number=1410,
        name="Intro to CS",
        credits=3.0,
        description="Fundamentals of programming"
    )
    c2 = Course(
        department="CS",
        course_number=2420,
        name="Data Structures",
        credits=3.0,
        description="Arrays, trees, graphs"
    )
    c3 = Course(
        department="MATH",
        course_number=1210,
        name="Calculus I",
        credits=4.0,
        description="Limits, derivatives"
    )
    c4 = Course(
        department="CS",
        course_number=3500,
        name="Software Engineering",
        credits=3.0,
        description="Design patterns and testing"
    )
    session.add_all([c1, c2, c3, c4])
    session.commit()
    session.refresh(c1)
    session.refresh(c2)
    session.refresh(c3)
    session.refresh(c4)
    return [c1, c2, c3, c4]


@pytest.fixture
def setup_prereqs(session, setup_courses):
    """CS 2420 requires CS 1410, CS 3500 requires CS 2420"""
    prereq1 = CoursePrerequisite(
        course_id=setup_courses[1].id,
        prerequisite_id=setup_courses[0].id
    )
    prereq2 = CoursePrerequisite(
        course_id=setup_courses[3].id,
        prerequisite_id=setup_courses[1].id
    )
    session.add_all([prereq1, prereq2])
    session.commit()
    return setup_courses


@pytest.fixture
def setup_programs(session):
    p1 = Program(
        name="Computer Science",
        type=ProgramType.MAJOR,
    )
    p2 = Program(
        name="Mathematics",
        type=ProgramType.MINOR,
    )
    p3 = Program(
        name="Data Science",
        type=ProgramType.EMPHASIS,
    )
    session.add_all([p1, p2, p3])
    session.commit()
    session.refresh(p1)
    session.refresh(p2)
    session.refresh(p3)
    return [p1, p2, p3]


@pytest.fixture
def setup_categories(session, setup_programs):
    """Creates requirement categories for Computer Science and Mathematics"""
    cat1 = RequirementCategory(
        program_id=setup_programs[0].id,
        name="Core CS Courses",
        required_credits=30.0,
    )
    cat2 = RequirementCategory(
        program_id=setup_programs[0].id,
        name="CS Electives",
        required_credits=9.0,
    )
    cat3 = RequirementCategory(
        program_id=setup_programs[1].id,
        name="Math Requirements",
        required_credits=14.0,
    )
    session.add_all([cat1, cat2, cat3])
    session.commit()
    session.refresh(cat1)
    session.refresh(cat2)
    session.refresh(cat3)
    return [cat1, cat2, cat3]

@pytest.fixture
def setup_users(session: Session) -> list[User]:
    u1 = User(
        email="alice@example.com",
        first_name="Alice",
        last_name="Anchor"
    )
    u2 = User(
        email="bob@example.com",
        first_name="Bob",
        last_name="Bobby"
    )

    session.add_all([u1, u2])
    session.commit()
    return [u1, u2]

@pytest.fixture
def setup_plans(session: Session, setup_users: list[User]) -> list[Plan]:
    user1 = setup_users[0]
    user2 = setup_users[1]

    p1 = Plan(
        user_id=user1.id,
        name="User1 Plan A"
    )
    p2 = Plan(
        user_id=user1.id,
        name="User1 Plan B"
    )
    p3 = Plan(
        user_id=user2.id,
        name="User2 Plan A"
    )

    session.add_all([p1, p2, p3])
    session.commit()

    session.refresh(p1)
    session.refresh(p2)
    session.refresh(p3)

    return [p1, p2, p3]

@pytest.fixture
def setup_courses_for_semester(session: Session) -> list[Course]:
    c1 = Course(
        id=0,
        department="CS",
        course_number=101,
        name="Intro to CS",
        credits=3,
        description="Basics"
    )
    c2 = Course(
        id=1,
        department="MATH",
        course_number=201,
        name="Calculus I",
        credits=4,
        description="Limits"
    )

    session.add_all([c1, c2])
    session.commit()
    return [c1, c2]

@pytest.fixture
def setup_semesters(session, setup_plans) -> list[Semester]:
    plan1 = setup_plans[0]
    plan2 = setup_plans[1]

    s1 = Semester(
        id=0,
        plan_id=plan1.id,
        term=Term.FALL,
        year=2026,
        title="Fall 2026"
    )

    s2 = Semester(
        id=1,
        plan_id=plan1.id,
        term=Term.SPRING,
        year=2027,
        title="Spring 2027"
    )

    s3 = Semester(
        id=2,
        plan_id=plan2.id,
        term=Term.FALL,
        year=2026,
        title="Fall 2026 Plan 2"
    )

    session.add_all([s1, s2, s3])
    session.commit()

    return [s1, s2, s3]

