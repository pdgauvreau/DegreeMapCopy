"""
Semester repository module.

Data access layer for Semester entities. This repository handles all database
interactions related to the semesters table, including creation, retrieval,
update, and delete operations.
"""

from typing import Optional, List
from sqlmodel import Session, select, delete
from app.models.schema import Semester, SemesterCourse, SemesterSlot, Course, TransferCredit, UnscheduledCourse
from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
from app.models.schema import Plan



class SemesterRepository:
    """
    Repository responsible for CRUD operations on Semester entities.
    """

    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session.

        Args:
            session: SQLModel session instance, used to execute queries.
        """
        self.session = session

    ##------------------------Create Operations-----------------------##
    def createSemester(self, semester: Semester) -> Semester:
        """
        Adds a new Semester to the database.

        Args:
            semester: Semester model instance with required fields populated.

        Returns:
            The newly created Semester instance.

        Raises
            EntityNotFoundException if the plan the semester belongs to does not exist
        """
        plan = self.session.get(Plan, semester.plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", semester.plan_id)

        self.session.add(semester)
        self.session.commit()
        self.session.refresh(semester)
        return semester

    def createSemesterWithCourses(self, semester: Semester, course_ids: List[int],
                                  slots: List[SemesterSlot] = ()) -> Semester:
        """
        Adds a new Semester, its courses and its open slots in one transaction.

        Used when a plan is built from a template, where making each placement its
        own round trip is what made creation slow. Skips the per-course checks in
        addCourseToSemester, so callers pass existing course ids with no repeats
        within the plan.

        Args:
            semester: Semester model instance with required fields populated.
            course_ids: IDs of the courses to place in the semester.
            slots: Open slots to add to the semester (their semester_id is set here).

        Returns:
            The newly created Semester instance.

        Raises
            EntityNotFoundException if the plan the semester belongs to does not exist
        """
        plan = self.session.get(Plan, semester.plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", semester.plan_id)

        self.session.add(semester)
        self.session.flush()
        for course_id in course_ids:
            self.session.add(SemesterCourse(semester_id=semester.id, course_id=course_id))
        for slot in slots:
            slot.semester_id = semester.id
            self.session.add(slot)
        self.session.commit()
        self.session.refresh(semester)
        return semester

    ##------------------------Read Operations-----------------------##
    def getSemesterById(self, semester_id: int) -> Optional[Semester]:
        """
        Retrieves a Semester by its primary key.

        Args:
            semester_id: Unique identifier of the Semester.

        Returns:
            The matching Semester instance if found, otherwise None.
        """
        return self.session.get(Semester, semester_id)

    def getSemestersByPlanId(self, plan_id: int) -> List[Semester]:
        """
        Retrieves all Semesters associated with a specific Plan.

        Args:
            plan_id: Unique identifier of the Plan.

        Returns:
            List of Semester instances belonging to the specified Plan.

        Raises:
            EntityNotFoundException if the plan does not exist
        """
        plan = self.session.get(Plan, plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", plan_id)

        stmt = select(Semester).where(Semester.plan_id == plan_id)
        return self.session.exec(stmt).all()

    ##------------------------Update Operations-----------------------##
    def updateSemester(self, semester: Semester) -> Semester:
        """
        Modifies an existing Semester record.

        Args:
            semester: An existing Semester instance with modified fields.

        Returns:
            The updated Semester instance.

        Raises:
            EntityNotFoundException is the semester does not exist
        """
        #get the semester to update
        db_semester = self.session.get(Semester, semester.id)

        #check that the semester exists
        if db_semester is None:
            raise EntityNotFoundException("Semester", semester.id)

        #update fields
        db_semester.title = semester.title
        db_semester.term = semester.term
        db_semester.year = semester.year
        db_semester.is_full_time = semester.is_full_time

        #update the semester in the database
        self.session.add(db_semester)
        self.session.commit()
        self.session.refresh(db_semester)
        return db_semester

    ##------------------------Delete Operations-----------------------##
    def deleteSemester(self, semester_id: int) -> bool:
        """
        Deletes a Semester record from the database.

        Its courses aren't deleted with it: they move to the plan's Unscheduled
        holding tray, to be placed in another semester. Its open slots go.

        Args:
            semester_id: Primary key of the Semester to be deleted.

        Returns:
            True if the Semester existed and was deleted, otherwise False.
        """
        semester = self.session.get(Semester, semester_id)

        if semester is None:
            return False

        # its courses move to the plan's holding tray, then leave the semester
        for placed in self.session.exec(select(SemesterCourse).where(SemesterCourse.semester_id == semester_id)).all():
            if self.session.get(UnscheduledCourse, (semester.plan_id, placed.course_id)) is None:
                self.session.add(UnscheduledCourse(plan_id=semester.plan_id, course_id=placed.course_id,
                                                   prereqs_confirmed=placed.prereqs_confirmed))
        stmt = delete(SemesterCourse).where(SemesterCourse.semester_id == semester_id)
        self.session.exec(stmt)

        # delete its open slots
        stmt = delete(SemesterSlot).where(SemesterSlot.semester_id == semester_id)
        self.session.exec(stmt)

        self.session.delete(semester)
        self.session.commit()
        return True

    ##------------------------Course Association Operations-----------------------##
    def addCourseToSemester(self, semester_id: int, course_id: int, prereqs_confirmed: bool = False) -> None:
        """
        Associates a Course with a Semester.

        Args:
            semester_id: ID of the Semester.
            course_id: ID of the Course to associate.
            prereqs_confirmed: whether the student confirmed they meet the course's prerequisites.

        Raises:
            EntityNotFoundException if the semester does not exist OR
                                    if the course does not exist
            UnprocessableContentException if the SemesterCourse being added is already
                                          in the database
        """
        course = self.session.get(Course, course_id)
        if course is None:
            raise EntityNotFoundException("Course", course_id)

        semester = self.session.get(Semester, semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)

        stmt = (
            select(SemesterCourse)
            .join(Semester, SemesterCourse.semester_id == Semester.id)
            .where(
                Semester.plan_id == semester.plan_id,
                SemesterCourse.course_id == course_id,
            )
        )
        existing_in_plan = self.session.exec(stmt).first()
        if existing_in_plan:
            raise UnprocessableContentException(
                "Duplicate association",
                "course already exists in another semester within the same plan"
            )

        semester_course = SemesterCourse(semester_id=semester_id, course_id=course_id,
                                         prereqs_confirmed=prereqs_confirmed)
        # Placing a course from the holding tray takes it out of the tray
        waiting = self.session.get(UnscheduledCourse, (semester.plan_id, course_id))
        if waiting is not None:
            self.session.delete(waiting)
        self.session.add(semester_course)
        self.session.commit()

    def removeCourseFromSemester(self, semester_id: int, course_id: int) -> bool:
        """
        Removes a Course from a Semester.

        Args:
            semester_id: ID of the Semester.
            course_id: ID of the Course to remove.

        Returns:
            True if the association existed and was removed, otherwise False.
        """
        semester_course = self.session.get(SemesterCourse, (semester_id, course_id))

        if semester_course is None:
            return False

        self.session.delete(semester_course)
        self.session.commit()
        return True

    def moveCourseToSemester(self, from_semester_id: int, to_semester_id: int, course_id: int,
                             prereqs_confirmed: bool = False) -> None:
        """
        Moves a Course from one Semester to another in a single commit, so the
        course is never missing from (or duplicated in) the plan.

        Args:
            from_semester_id: ID of the Semester the Course is in now.
            to_semester_id: ID of the Semester to move it to.
            course_id: ID of the Course to move.
            prereqs_confirmed: mark the student as meeting the course's prerequisites. A
                               confirmation the course already had is kept either way.

        Raises:
            EntityNotFoundException if the Course isn't in from_semester_id OR
                                    if the target semester does not exist
        """
        semester_course = self.session.get(SemesterCourse, (from_semester_id, course_id))
        if semester_course is None:
            raise EntityNotFoundException("SemesterCourse", None)

        if self.session.get(Semester, to_semester_id) is None:
            raise EntityNotFoundException("Semester", to_semester_id)

        confirmed = semester_course.prereqs_confirmed or prereqs_confirmed
        self.session.delete(semester_course)
        self.session.add(SemesterCourse(semester_id=to_semester_id, course_id=course_id,
                                        prereqs_confirmed=confirmed))
        self.session.commit()


    def setAbroadApproved(self, semester_id: int, course_id: int, approved: bool) -> bool:
        """
        Records whether a study abroad course's equivalency is approved.

        Returns:
            True if the course is in the semester (and was updated), otherwise False.
        """
        placed = self.session.get(SemesterCourse, (semester_id, course_id))
        if placed is None:
            return False
        placed.abroad_approved = approved
        self.session.add(placed)
        self.session.commit()
        return True

    def getAbroadApprovedCourses(self, plan_id: int) -> list[tuple[int, int]]:
        """
        The plan's study abroad courses whose equivalency is approved.

        Returns:
            (semester_id, course_id) pairs.
        """
        stmt = (
            select(SemesterCourse.semester_id, SemesterCourse.course_id)
            .join(Semester, SemesterCourse.semester_id == Semester.id)
            .where(Semester.plan_id == plan_id, SemesterCourse.abroad_approved)
        )
        return [tuple(row) for row in self.session.exec(stmt).all()]

    def getPrereqConfirmedCourses(self, plan_id: int) -> List[tuple[int, int]]:
        """
        Retrieves the courses in a plan whose prerequisites the student confirmed they meet.

        Args:
            plan_id: ID of the Plan.

        Returns:
            (semester_id, course_id) pairs.
        """
        stmt = (
            select(SemesterCourse.semester_id, SemesterCourse.course_id)
            .join(Semester, SemesterCourse.semester_id == Semester.id)
            .where(Semester.plan_id == plan_id, SemesterCourse.prereqs_confirmed)
        )
        return [tuple(row) for row in self.session.exec(stmt).all()]

    def getCoursesForSemester(self, semester_id: int) -> List[int]:
        """
        Retrieves all Course IDs associated with a Semester.

        Args:
            semester_id: ID of the Semester.

        Returns:
            List of Course IDs linked to the Semester.

        Raises:
            EntityNotFoundException if the semester does not exist
        """
        semester = self.session.get(Semester, semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)

        stmt = select(SemesterCourse.course_id).where(
            SemesterCourse.semester_id == semester_id
        )
        return self.session.exec(stmt).all()

    def getCourseIdsBySemesterForPlan(self, plan_id: int) -> dict[int, List[int]]:
        """
        Retrieves the course IDs in every semester of a plan in one query.

        Args:
            plan_id: ID of the plan.

        Returns:
            Semester ID -> its course IDs. Semesters with no courses are absent.
        """
        stmt = (
            select(SemesterCourse.semester_id, SemesterCourse.course_id)
            .join(Semester, SemesterCourse.semester_id == Semester.id)
            .where(Semester.plan_id == plan_id)
        )
        result: dict[int, List[int]] = {}
        for semester_id, course_id in self.session.exec(stmt).all():
            result.setdefault(semester_id, []).append(course_id)
        return result

    def getTransferCourseIdsForPlan(self, plan_id: int) -> set[int]:
        """
        Retrieves the courses the plan's owner has transfer credit for.

        Args:
            plan_id: ID of the plan.

        Returns:
            Course IDs.
        """
        stmt = (
            select(TransferCredit.course_id)
            .join(Plan, Plan.user_id == TransferCredit.user_id)
            .where(Plan.id == plan_id)
        )
        return set(self.session.exec(stmt).all())

    def getUnscheduledCourseIds(self, plan_id: int) -> List[int]:
        """
        Retrieves the courses in a plan's Unscheduled holding tray.

        Args:
            plan_id: ID of the plan.

        Returns:
            Course IDs.
        """
        stmt = select(UnscheduledCourse.course_id).where(UnscheduledCourse.plan_id == plan_id)
        return list(self.session.exec(stmt).all())

    def removeUnscheduledCourse(self, plan_id: int, course_id: int) -> bool:
        """
        Removes a course from a plan's Unscheduled holding tray, and so from the plan.

        Returns:
            True if it was in the tray and is now removed, otherwise False.
        """
        waiting = self.session.get(UnscheduledCourse, (plan_id, course_id))
        if waiting is None:
            return False
        self.session.delete(waiting)
        self.session.commit()
        return True

    def getSlotsByPlanId(self, plan_id: int) -> List[SemesterSlot]:
        """
        Retrieves the open slots in every semester of a plan.

        Args:
            plan_id: ID of the plan.

        Returns:
            Slots, ordered by semester and position in the semester.
        """
        stmt = (
            select(SemesterSlot)
            .join(Semester, SemesterSlot.semester_id == Semester.id)
            .where(Semester.plan_id == plan_id)
            .order_by(SemesterSlot.semester_id, SemesterSlot.sort_order, SemesterSlot.id)
        )
        return list(self.session.exec(stmt).all())

    def createSlot(self, slot: SemesterSlot) -> SemesterSlot:
        """
        Adds a slot to a semester, after any it already has.

        Args:
            slot: The new SemesterSlot (its sort_order is set here).

        Returns:
            The saved SemesterSlot.
        """
        last = self.session.exec(
            select(SemesterSlot.sort_order).where(SemesterSlot.semester_id == slot.semester_id)
            .order_by(SemesterSlot.sort_order.desc())
        ).first()
        slot.sort_order = (last + 1) if last is not None else 0
        self.session.add(slot)
        self.session.commit()
        self.session.refresh(slot)
        return slot

    def setSemesterKind(self, semester_id: int, kind: str, note: Optional[str]) -> Semester:
        """
        Makes a semester regular, study abroad or a gap.

        Raises:
            EntityNotFoundException if the semester does not exist
        """
        semester = self.session.get(Semester, semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)
        semester.kind = kind
        semester.note = note
        self.session.add(semester)
        self.session.commit()
        self.session.refresh(semester)
        return semester

    def getSlotById(self, slot_id: int) -> Optional[SemesterSlot]:
        """
        Retrieves an open slot by primary key.

        Args:
            slot_id: ID of the slot.

        Returns:
            The SemesterSlot if found, otherwise None.
        """
        return self.session.get(SemesterSlot, slot_id)

    def deleteSlot(self, slot_id: int) -> bool:
        """
        Removes an open slot.

        Args:
            slot_id: ID of the slot.

        Returns:
            True if the slot existed and was removed, otherwise False.
        """
        slot = self.session.get(SemesterSlot, slot_id)
        if slot is None:
            return False
        self.session.delete(slot)
        self.session.commit()
        return True

    def getPlannedCourseIdsByPlanId(self, plan_id: int) -> set[int]:
        """
        Retrieve the IDs of courses assigned to semesters in a plan.

        Args:
            plan_id: ID of the plan.

        Returns:
            Set of course IDs assigned to the plan's semesters.

        Raises:
            EntityNotFoundException: If the plan does not exist.
        """
        plan = self.session.get(Plan, plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", plan_id)

        statement = (
            select(SemesterCourse.course_id)
            .join(
                Semester,
                SemesterCourse.semester_id == Semester.id,
            )
            .where(Semester.plan_id == plan_id)
        )

        return set(self.session.exec(statement).all())
