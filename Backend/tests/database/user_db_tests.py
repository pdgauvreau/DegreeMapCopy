from app.models.schema import User, Plan, CompletedCourse, Course
from app.exceptions.exceptions import UnprocessableContentException, EntityNotFoundException
import pytest
from uuid import uuid4
from sqlmodel import select

def test_create_user(user_repo):
    user = User(
        email="test@example.com",
        first_name="Test",
        last_name="User"
    )

    created_user = user_repo.createUser(user)
    assert created_user.id is not None
    assert created_user.first_name == "Test"
    assert created_user.last_name == "User"
    assert created_user.email == "test@example.com"

def test_create_user_duplicate_email(user_repo, setup_users):
    duplicate_user = User(
        email=setup_users[0].email,
        first_name="Duplicate",
        last_name="User"
    )
    with pytest.raises(UnprocessableContentException):
        user_repo.createUser(duplicate_user)

def test_get_user_by_id_found(user_repo, setup_users):
    user = user_repo.getUserById(setup_users[0].id)

    assert user is not None
    assert user.id == setup_users[0].id
    assert user.email == setup_users[0].email
    assert user.first_name == setup_users[0].first_name
    assert user.last_name == setup_users[0].last_name

def test_get_user_by_id_not_found(user_repo):
    user = user_repo.getUserById(uuid4())
    assert user is None

def test_get_user_by_email_found(user_repo, setup_users):
    user = user_repo.getUserByEmail(setup_users[0].email)

    assert user is not None
    assert user.email == setup_users[0].email
    assert user.id == setup_users[0].id
    assert user.first_name == setup_users[0].first_name
    assert user.last_name == setup_users[0].last_name

def test_get_user_by_email_not_found(user_repo):
    user = user_repo.getUserByEmail("doesnotexist@example.com")
    assert user is None

def test_update_user_success(user_repo, setup_users, session):
    original_user = setup_users[0]

    updated_data = User(
        id=original_user.id,
        email="newemail@example.com",
        first_name="UpdatedFirst",
        last_name="UpdatedLast"
    )

    updated_user = user_repo.update(updated_data)

    assert updated_user.id == original_user.id
    assert updated_user.email == "newemail@example.com"
    assert updated_user.first_name == "UpdatedFirst"
    assert updated_user.last_name == "UpdatedLast"

    db_user = session.get(User, original_user.id)

    assert db_user.email == "newemail@example.com"
    assert db_user.first_name == "UpdatedFirst"
    assert db_user.last_name == "UpdatedLast"

def test_update_user_same_email(user_repo, setup_users):
    user = setup_users[0]

    updated = User(
        id=user.id,
        email=user.email,
        first_name="Changed",
        last_name=user.last_name
    )

    result = user_repo.update(updated)

    assert result.first_name == "Changed"
    assert result.email == user.email

def test_update_user_not_found(user_repo):
    fake_user = User(
        id=uuid4(),
        email="fake@example.com",
        first_name="Fake",
        last_name="User"
    )

    with pytest.raises(EntityNotFoundException):
        user_repo.update(fake_user)

def test_delete_user_not_found(user_repo, setup_users):
    result = user_repo.deleteUser(uuid4())
    assert result is False

def test_delete_user_success(user_repo, setup_users, session):
    user = setup_users[0]
    result = user_repo.deleteUser(user.id)

    assert result is True

    deleted = session.get(User, user.id)
    assert deleted is None

def test_delete_user_removes_plans(user_repo, setup_users, session):
    user = setup_users[0]

    # create plans for this user
    p1 = Plan(user_id=user.id, name="Plan 1")
    p2 = Plan(user_id=user.id, name="Plan 2")
    session.add_all([p1, p2])
    session.commit()

    user_repo.deleteUser(user.id)

    plans = session.exec(
        select(Plan).where(Plan.user_id == user.id)
    ).all()

    assert plans == []

def test_delete_user_removes_completed_courses_but_not_course(user_repo, setup_users, session):
    user = setup_users[0]

    # create a course
    course = Course(
        department="CS",
        course_number=101,
        name="Intro",
        credits=3.0,
        description="Test course"
    )
    session.add(course)
    session.commit()
    session.refresh(course)

    # create completed course relationship
    cc = CompletedCourse(user_id=user.id, course_id=course.id)
    session.add(cc)
    session.commit()

    user_repo.deleteUser(user.id)

    # relationship should be gone
    completed = session.exec(
        select(CompletedCourse).where(CompletedCourse.user_id == user.id)
    ).all()

    assert completed == []

    #the course itself should still exist
    existing_course = session.get(Course, course.id)

    assert existing_course is not None


# -------------------- transfer credit --------------------

def test_transfer_courses_start_empty(user_repo, setup_users):
    assert user_repo.getTransferCourses(setup_users[0].id) == []


def test_add_and_get_transfer_courses(user_repo, setup_users, setup_courses):
    user = setup_users[0]
    calc, intro = setup_courses[2], setup_courses[0]      # MATH 1210, CS 1410
    user_repo.addTransferCredit(user.id, calc.id)
    user_repo.addTransferCredit(user.id, intro.id)

    assert [c.id for c in user_repo.getTransferCourses(user.id)] == [intro.id, calc.id]   # CS before MATH
    assert user_repo.getTransferCourses(setup_users[1].id) == []                         # per user


def test_add_transfer_credit_twice_is_fine(user_repo, setup_users, setup_courses):
    user, course = setup_users[0], setup_courses[0]
    user_repo.addTransferCredit(user.id, course.id)
    user_repo.addTransferCredit(user.id, course.id)

    assert [c.id for c in user_repo.getTransferCourses(user.id)] == [course.id]


def test_remove_transfer_credit(user_repo, setup_users, setup_courses):
    user, course = setup_users[0], setup_courses[0]
    user_repo.addTransferCredit(user.id, course.id)

    assert user_repo.removeTransferCredit(user.id, course.id) is True
    assert user_repo.removeTransferCredit(user.id, course.id) is False
    assert user_repo.getTransferCourses(user.id) == []


def test_delete_user_removes_transfer_credit(user_repo, setup_users, setup_courses, session):
    from app.models.schema import TransferCredit
    user = setup_users[0]
    user_repo.addTransferCredit(user.id, setup_courses[0].id)

    user_repo.deleteUser(user.id)

    assert session.exec(select(TransferCredit)).all() == []
