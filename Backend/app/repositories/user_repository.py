"""
User repository module.

Data access layer for User entities. This repository handles all database interactions
related to the users table, including creation, retrieval, update, and delete operations.
"""

from typing import Optional
from uuid import UUID
from sqlmodel import Session, select, delete
from app.models.schema import User, Plan, CompletedCourse, Course, TransferCredit
from app.exceptions.exceptions import UnprocessableContentException, EntityNotFoundException


class UserRepository:
    """
    Repository responsible for CRUD operations on User entities.
    """

    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session

        Args:
            session: SQLModel session instance, used to execute queries.
        """
        self.session = session

    ##------------------------Create Operations-----------------------##
    def createUser(self, user: User) -> User:
        """
        Adds a new User to the database.

        Args:
            user: User model instance with required fields populated.

        Returns:
            The new User instance.

        Raises:
            UnprocessableContentException if the email is already in use
        """
        stmt = select(User).where(User.email == user.email)
        duplicate_email = self.session.exec(stmt).first()

        if duplicate_email:
            raise UnprocessableContentException(
                "value_not_allowed", f"Not allowed: account with email={user.email}"
            )

        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    ##------------------------Read Operations-----------------------##
    def getUserById(self, user_id: UUID) -> User:
        """
        Retrieves a user by primary key.

        Args:
            user_id: User's unique id.

        Returns:
            The User instance if found, otherwise None.

        """
        return self.session.get(User, user_id)

    def getUserByEmail(self, user_email: str) -> Optional[User]:
        """
        Retrieves a user by unique email address.

        Args:
            user_email: The users email address.

        Returns:
            User instance if found.
        """
        user = self.session.exec(select(User).where(User.email == user_email)).first()
        return user

    def getCompletedCourses(self, user_id: UUID) -> list[Course]:
        """
        Retrieves all courses completed by the user with the ID user_id

        Args:
            user_id: The id identifying a user

        Returns:
            A list of Course objects; the courses completed by the user
        """
        stmt = (
            select(Course)
            .join(
                CompletedCourse,
                CompletedCourse.course_id == Course.id,
                )
            .where(CompletedCourse.user_id == user_id)
        )
        courses = self.session.exec(stmt).all()
        return list(courses)

    ##------------------------Update Operations-----------------------##
    def update(self, user: User) -> User:
        """
        Modifies an existing User record.

        Args:
            user: An existing User instance with modified fields.

        Returns:
            The updated User instance.

        Raises:
            EntityNotFoundException if the user to be updated does not exist
            UnprocessableContentException is the new email is already in use
        """
        #check user exists
        db_user = self.session.get(User, user.id)
        if db_user is None:
            raise EntityNotFoundException("User", user.id)

        stmt = select(User).where(User.email == user.email).where(User.id != user.id)
        duplicate_email = self.session.exec(stmt).first()

        if duplicate_email:
            raise UnprocessableContentException(
                "value_not_allowed", f"Not allowed: account with email={user.email}"
            )

        #update fields
        db_user.first_name = user.first_name
        db_user.last_name = user.last_name
        db_user.email = user.email

        #update user in database
        self.session.add(db_user)
        self.session.commit()
        self.session.refresh(db_user)
        return db_user

    def addCompletedCourse(self, user_id: UUID, course_id: int) -> None:
        """
        Adds a relationship signifying a user has completed a course

        Args:
            user_id: the user id identifying the user that has completed the course
            course_id: the course id identifying the course that was completed

        Raises:
            UnprocessableContentException if the relationship already exists
        """
        existing = self.session.get(
            CompletedCourse,
            (user_id, course_id),
        )

        if existing is not None:
            raise UnprocessableContentException(
                "value_not_allowed",
                f"Course {course_id} is already completed by user {user_id}",
            )

        completed_course = CompletedCourse(course_id=course_id, user_id=user_id)
        self.session.add(completed_course)
        self.session.commit()


    def getTransferCourses(self, user_id: UUID) -> list[Course]:
        """
        Retrieves the courses a user has transfer credit for.

        Args:
            user_id: ID of the user.

        Returns:
            Courses, ordered by department and number.
        """
        stmt = (
            select(Course)
            .join(TransferCredit, TransferCredit.course_id == Course.id)
            .where(TransferCredit.user_id == user_id)
            .order_by(Course.department, Course.course_number)
        )
        return list(self.session.exec(stmt).all())

    def addTransferCredit(self, user_id: UUID, course_id: int) -> None:
        """
        Records that a user has transfer credit for a course. Already recorded
        is fine: nothing changes.

        Args:
            user_id: ID of the user.
            course_id: ID of the course.
        """
        if self.session.get(TransferCredit, (user_id, course_id)) is None:
            self.session.add(TransferCredit(user_id=user_id, course_id=course_id))
            self.session.commit()

    def removeTransferCredit(self, user_id: UUID, course_id: int) -> bool:
        """
        Removes a user's transfer credit for a course.

        Args:
            user_id: ID of the user.
            course_id: ID of the course.

        Returns:
            True if it was recorded and is now removed, otherwise False.
        """
        credit = self.session.get(TransferCredit, (user_id, course_id))
        if credit is None:
            return False
        self.session.delete(credit)
        self.session.commit()
        return True

    ##------------------------Delete Operations-----------------------##
    def deleteUser(self, user_id: UUID) -> bool:
        """
        Deletes a User record from the database.

        If a user is deleted, their plans, completed courses and transfer credit will be deleted as well.

        Args:
            user_id: Primary Key of the User to be deleted.

        Returns:
            True if the user existed and was deleted. False otherwise.
        """
        # check if user exists
        user = self.session.get(User, user_id)
        if user is None:
            return False

        # delete user's plans
        stmt = delete(Plan).where(Plan.user_id == user_id)
        self.session.exec(stmt)

        # delete user's completed courses
        stmt = delete(CompletedCourse).where(CompletedCourse.user_id == user_id)
        self.session.exec(stmt)

        # delete their transfer credit
        stmt = delete(TransferCredit).where(TransferCredit.user_id == user_id)
        self.session.exec(stmt)

        self.session.delete(user)

        self.session.commit()
        return True

    def removeCompletedCourse(self, user_id: UUID, course_id: int) -> bool:
        """
        Removes the relationship that signifies a user has completed a course

        Args:
            user_id: the id identifying the user that did not compelte the course
            course_id: the id identifying the course that was not completed

        Returns:
            a boolean on whether the relationship existed and therefore was removed
        """
        stmt = (select(CompletedCourse)
                .where(CompletedCourse.user_id == user_id)
                .where(CompletedCourse.course_id == course_id))
        completed_course = self.session.exec(stmt).first()
        if completed_course is None:
            return False

        self.session.delete(completed_course)
        self.session.commit()
        return True



