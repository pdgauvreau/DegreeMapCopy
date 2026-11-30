from uuid import UUID
from app.repositories.user_repository import UserRepository
from app.repositories.course_repository import CourseRepository
from app.models.schema import User, Course
from pydantic import EmailStr
from app.exceptions.exceptions import EntityNotFoundException

class UserService:
    def __init__(self, repository: UserRepository, course_repository: CourseRepository):
        self.repository = repository
        self.course_repository = course_repository

    def get_or_create_user(self, user_id: UUID, email: str) -> User:
        user = self.repository.getUserById(user_id)
        if user is not None:
            return user

        new_user = User(
            id=user_id,
            email=email,
            first_name="",
            last_name="",
        )
        return self.repository.createUser(new_user)

    def get_user_by_id(self, user_id: UUID) -> User:
        user = self.repository.getUserById(user_id)
        if user is None:
            raise EntityNotFoundException("User", user_id)

        return user

    def get_user_by_email(self, email: EmailStr) -> User:
        user = self.repository.getUserByEmail(str(email))
        if user is None:
            raise EntityNotFoundException("User (email)", email)

        return user

    def get_completed_courses(self, user_id: UUID) -> list[Course]:
        user = self.repository.getUserById(user_id)
        if user is None:
            raise EntityNotFoundException("User", user_id)

        return self.repository.getCompletedCourses(user_id)

    def update_user(self, user_id: UUID, first_name: str, last_name: str, email: str) -> User:
        existing_user = self.repository.getUserById(user_id)

        if existing_user is None:
            raise EntityNotFoundException("User", user_id)

        updated_user = User(
            id=user_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
        )

        return self.repository.update(updated_user)

    def add_completed_course(self, user_id: UUID, course_id: int) -> None:
        existing_user = self.repository.getUserById(user_id)

        if existing_user is None:
            raise EntityNotFoundException("User", user_id)

        existing_course = self.course_repository.getCourseById(course_id)

        if existing_course is None:
            raise EntityNotFoundException("Course", course_id)

        self.repository.addCompletedCourse(user_id, course_id)

    def delete_user(self, user_id: UUID) -> None:
        deleted = self.repository.deleteUser(user_id)
        if not deleted:
            raise EntityNotFoundException("User", user_id)

    def remove_completed_course(self, user_id: UUID, course_id: int) -> None:
        deleted = self.repository.removeCompletedCourse(user_id, course_id)
        if not deleted:
            raise EntityNotFoundException("CompletedCourse", user_id)

    def get_transfer_courses(self, user_id: UUID) -> list[Course]:
        """The courses the user has transfer credit for (also AP, IB, concurrent enrollment)."""
        return self.repository.getTransferCourses(user_id)

    def add_transfer_credit(self, user_id: UUID, course_id: int) -> None:
        """
        Records transfer credit for a course.

        Raises:
            EntityNotFoundException if the course doesn't exist.
        """
        if self.course_repository.getCourseById(course_id) is None:
            raise EntityNotFoundException("Course", course_id)
        self.repository.addTransferCredit(user_id, course_id)

    def remove_transfer_credit(self, user_id: UUID, course_id: int) -> None:
        """Removes transfer credit for a course. Not recorded is fine: nothing changes."""
        self.repository.removeTransferCredit(user_id, course_id)
