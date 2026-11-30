import pytest
from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import Course

def test_get_or_create_user_returns_existing_user(user_service, mock_user_repository, sample_user, user_id):
    mock_user_repository.getUserById.return_value = sample_user
    result = user_service.get_or_create_user(user_id, "john@example.com")
    assert result == sample_user
    mock_user_repository.createUser.assert_not_called()

def test_get_or_create_user_creates_user_on_first_login(user_service, mock_user_repository, sample_user, user_id):
    mock_user_repository.getUserById.return_value = None
    mock_user_repository.createUser.return_value = sample_user

    result = user_service.get_or_create_user(user_id, "john@example.com")

    created_user = mock_user_repository.createUser.call_args[0][0]
    assert created_user.id == user_id
    assert created_user.email == "john@example.com"
    assert result == sample_user

def test_get_user_by_id_returns_user(
    user_service, mock_user_repository, sample_user):
    mock_user_repository.getUserById.return_value = sample_user
    result = user_service.get_user_by_id(1)
    assert result == sample_user
    mock_user_repository.getUserById.assert_called_once_with(1)

def test_get_user_by_id_raises_when_not_found(
    user_service, mock_user_repository):
    mock_user_repository.getUserById.return_value = None

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.get_user_by_id(1)
    assert "User" in str(exc.value)

def test_get_user_by_email_returns_user(
    user_service, mock_user_repository, sample_user):
    email = "john@example.com"
    mock_user_repository.getUserByEmail.return_value = sample_user

    result = user_service.get_user_by_email(email)

    assert result == sample_user
    mock_user_repository.getUserByEmail.assert_called_once_with(email)


def test_get_user_by_email_raises_when_not_found(
    user_service, mock_user_repository):
    email = "missing@example.com"
    mock_user_repository.getUserByEmail.return_value = None

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.get_user_by_email(email)

    assert "User (email)" in str(exc.value)


def test_get_completed_courses_returns_courses(
    user_service, mock_user_repository, sample_user
):
    completed_courses = [
        Course(
            id=1,
            department="CS",
            course_number=1410,
            name="Intro to CS",
            credits=3.0,
            description="Fundamentals of programming",
        ),
        Course(
            id=2,
            department="MATH",
            course_number=1210,
            name="Calculus I",
            credits=4.0,
            description="Limits and derivatives",
        ),
    ]
    mock_user_repository.getUserById.return_value = sample_user
    mock_user_repository.getCompletedCourses.return_value = completed_courses

    result = user_service.get_completed_courses(sample_user.id)

    assert result == completed_courses
    mock_user_repository.getUserById.assert_called_once_with(sample_user.id)
    mock_user_repository.getCompletedCourses.assert_called_once_with(sample_user.id)


def test_get_completed_courses_returns_empty_list_for_user_with_no_courses(
    user_service, mock_user_repository, sample_user
):
    mock_user_repository.getUserById.return_value = sample_user
    mock_user_repository.getCompletedCourses.return_value = []

    result = user_service.get_completed_courses(sample_user.id)

    assert result == []
    mock_user_repository.getUserById.assert_called_once_with(sample_user.id)
    mock_user_repository.getCompletedCourses.assert_called_once_with(sample_user.id)


def test_get_completed_courses_raises_when_user_not_found(
    user_service, mock_user_repository
):
    mock_user_repository.getUserById.return_value = None

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.get_completed_courses(99)

    assert "User" in str(exc.value)
    mock_user_repository.getUserById.assert_called_once_with(99)
    mock_user_repository.getCompletedCourses.assert_not_called()


def test_add_completed_course_success(
    user_service, mock_user_repository, mock_course_repository, sample_user
):
    course = Course(
        id=10,
        department="CS",
        course_number=1410,
        name="Intro to CS",
        credits=3.0,
        description="Fundamentals of programming",
    )
    mock_user_repository.getUserById.return_value = sample_user
    mock_course_repository.getCourseById.return_value = course

    result = user_service.add_completed_course(sample_user.id, course.id)

    assert result is None
    mock_user_repository.getUserById.assert_called_once_with(sample_user.id)
    mock_course_repository.getCourseById.assert_called_once_with(course.id)
    mock_user_repository.addCompletedCourse.assert_called_once_with(
        sample_user.id, course.id
    )


def test_add_completed_course_raises_when_user_not_found(
    user_service, mock_user_repository, mock_course_repository
):
    mock_user_repository.getUserById.return_value = None

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.add_completed_course(99, 10)

    assert "User" in str(exc.value)
    mock_user_repository.getUserById.assert_called_once_with(99)
    mock_course_repository.getCourseById.assert_not_called()
    mock_user_repository.addCompletedCourse.assert_not_called()


def test_add_completed_course_raises_when_course_not_found(
    user_service, mock_user_repository, mock_course_repository, sample_user
):
    mock_user_repository.getUserById.return_value = sample_user
    mock_course_repository.getCourseById.return_value = None

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.add_completed_course(sample_user.id, 99)

    assert "Course" in str(exc.value)
    mock_user_repository.getUserById.assert_called_once_with(sample_user.id)
    mock_course_repository.getCourseById.assert_called_once_with(99)
    mock_user_repository.addCompletedCourse.assert_not_called()


def test_remove_completed_course_success(user_service, mock_user_repository):
    mock_user_repository.removeCompletedCourse.return_value = True

    result = user_service.remove_completed_course(1, 10)

    assert result is None
    mock_user_repository.removeCompletedCourse.assert_called_once_with(1, 10)


def test_remove_completed_course_raises_when_not_found(
    user_service, mock_user_repository
):
    mock_user_repository.removeCompletedCourse.return_value = False

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.remove_completed_course(1, 10)

    assert "CompletedCourse" in str(exc.value)
    mock_user_repository.removeCompletedCourse.assert_called_once_with(1, 10)


def test_update_user_raises_if_not_found(user_service, mock_user_repository, user_id):
    mock_user_repository.getUserById.return_value = None

    with pytest.raises(EntityNotFoundException) as exc:
        user_service.update_user(user_id, "Jane", "Doe", "jane@example.com")

    assert "User" in str(exc.value)


def test_update_user_passes_correct_data(user_service, mock_user_repository, sample_user, user_id):
    mock_user_repository.getUserById.return_value = sample_user
    mock_user_repository.update.return_value = sample_user

    user_service.update_user(user_id, "Jane", "Doe", "jane@example.com")
    mock_user_repository.update.assert_called_once()
    updated_user = mock_user_repository.update.call_args[0][0]

    assert updated_user.id == user_id
    assert updated_user.first_name == "Jane"
    assert updated_user.last_name == "Doe"
    assert updated_user.email == "jane@example.com"

def test_update_user_returns_updated_user(user_service, mock_user_repository, sample_user, user_id):
    mock_user_repository.getUserById.return_value = sample_user
    mock_user_repository.update.return_value = sample_user

    result = user_service.update_user(user_id, "Jane", "Doe", "jane@example.com")
    assert result == sample_user

def test_delete_user_success(
    user_service, mock_user_repository
):
    mock_user_repository.deleteUser.return_value = True
    user_service.delete_user(1)
    mock_user_repository.deleteUser.assert_called_once_with(1)


def test_delete_user_raises_when_not_found(
    user_service, mock_user_repository
):
    mock_user_repository.deleteUser.return_value = False
    with pytest.raises(EntityNotFoundException) as exc:
        user_service.delete_user(1)
    assert "User" in str(exc.value)


# -------------------- transfer credit --------------------

def test_get_transfer_courses(user_service, mock_user_repository, user_id):
    mock_user_repository.getTransferCourses.return_value = ["course"]
    assert user_service.get_transfer_courses(user_id) == ["course"]
    mock_user_repository.getTransferCourses.assert_called_once_with(user_id)


def test_add_transfer_credit(user_service, mock_user_repository, mock_course_repository, user_id):
    mock_course_repository.getCourseById.return_value = object()
    user_service.add_transfer_credit(user_id, 7)
    mock_user_repository.addTransferCredit.assert_called_once_with(user_id, 7)


def test_add_transfer_credit_rejects_unknown_course(user_service, mock_user_repository, mock_course_repository, user_id):
    mock_course_repository.getCourseById.return_value = None
    with pytest.raises(EntityNotFoundException):
        user_service.add_transfer_credit(user_id, 99)
    mock_user_repository.addTransferCredit.assert_not_called()


def test_remove_transfer_credit(user_service, mock_user_repository, user_id):
    user_service.remove_transfer_credit(user_id, 7)
    mock_user_repository.removeTransferCredit.assert_called_once_with(user_id, 7)
