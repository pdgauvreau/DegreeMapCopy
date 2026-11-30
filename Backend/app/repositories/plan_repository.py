"""
Plan repository module.

Data access layer for Plan entities. This repository handles all database interactions 
related to the plans table, including creation, retrieval, update, and delete operations.
"""

from typing import Optional, List
from uuid import UUID
from sqlmodel import Session, select, delete
from app.models.schema import (Plan, Semester, PlanProgram, Program, User, SemesterCourse, SemesterSlot,
                               UnscheduledCourse)
from app.exceptions.exceptions import EntityNotFoundException



class PlanRepository:
    """
    Repository responsible for CRUD operations on Plan entities.
    """

    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session.

        Args:
            session: SQLModel session instance, used to execute queries.
        """
        self.session = session

    ##------------------------Create Operations-----------------------##
    def createPlan(self, plan: Plan) -> Plan:
        """
        Adds a new Plan to the database.

        Args:
            plan: Plan model instance with required fields populated.

        Returns:
            The new Plan instance.

        Raises:
            EntityNotFoundException if the user who owns the plan does not exist
        """
        owner = self.session.get(User, plan.user_id)
        if owner is None:
            raise EntityNotFoundException("User", plan.user_id)

        self.session.add(plan)
        self.session.commit()
        self.session.refresh(plan)
        return plan

    ##------------------------Read Operations-----------------------##
    def duplicatePlan(self, plan_id: int, name: str) -> Plan:
        """
        Copies a plan, in one transaction: its programs, every semester with its
        courses (and their prerequisite confirmations) and open slots, and its
        Unscheduled holding tray. The copy is independent of the original.

        Args:
            plan_id: ID of the plan to copy.
            name: The copy's name.

        Returns:
            The new Plan.

        Raises:
            EntityNotFoundException if the plan does not exist
        """
        original = self.session.get(Plan, plan_id)
        if original is None:
            raise EntityNotFoundException("Plan", plan_id)

        copy = Plan(user_id=original.user_id, name=name)
        self.session.add(copy)
        self.session.flush()

        for link in self.session.exec(select(PlanProgram).where(PlanProgram.plan_id == plan_id)).all():
            self.session.add(PlanProgram(plan_id=copy.id, program_id=link.program_id))

        for sem in self.session.exec(select(Semester).where(Semester.plan_id == plan_id)).all():
            new_sem = Semester(plan_id=copy.id, title=sem.title, term=sem.term, year=sem.year,
                               is_full_time=sem.is_full_time, kind=sem.kind, note=sem.note)
            self.session.add(new_sem)
            self.session.flush()
            for placed in self.session.exec(select(SemesterCourse).where(SemesterCourse.semester_id == sem.id)).all():
                self.session.add(SemesterCourse(semester_id=new_sem.id, course_id=placed.course_id,
                                                prereqs_confirmed=placed.prereqs_confirmed,
                                                abroad_approved=placed.abroad_approved))
            for slot in self.session.exec(select(SemesterSlot).where(SemesterSlot.semester_id == sem.id)).all():
                self.session.add(SemesterSlot(semester_id=new_sem.id, label=slot.label, credits=slot.credits,
                                              sort_order=slot.sort_order, is_optional=slot.is_optional,
                                              is_placeholder=slot.is_placeholder))

        for waiting in self.session.exec(select(UnscheduledCourse).where(UnscheduledCourse.plan_id == plan_id)).all():
            self.session.add(UnscheduledCourse(plan_id=copy.id, course_id=waiting.course_id,
                                               prereqs_confirmed=waiting.prereqs_confirmed))

        self.session.commit()
        self.session.refresh(copy)
        return copy

    def getPlanById(self, plan_id: int) -> Optional[Plan]:
        """
        Retrieves a Plan by its primary key.

        Args:
            plan_id: Unique identifier of the Plan.

        Returns:
            The matching Plan instance if found, otherwise None.
        """
        return self.session.get(Plan, plan_id)

    def getPlansByUserId(self, user_id: UUID) -> List[Plan]:
        """
        Retrieves all Plans associated with a specific User.

        Args:
            user_id: Unique identifier of the User.

        Returns:
            List of Plans belonging to the specified user.

        Raises:
            EntityNotFoundException if user does not exist
        """
        user = self.session.get(User, user_id)
        if user is None:
            raise EntityNotFoundException("User", user_id)

        stmt = select(Plan).where(Plan.user_id == user_id)
        plans = self.session.exec(stmt).all()

        return list(plans)

    ##------------------------Update Operations-----------------------##
    def updatePlanName(self, id: int, name: str) -> Plan:
        """
        Updates an existing plan's name.

        Args:
            id: the id of hte plan to update
            name: the new plan's name

        Returns:
            The updated Plan instance.

        Raises
            EntityNotFoundException if the plan does not exist
        """
        db_plan = self.session.get(Plan, id)

        if db_plan is None:
            raise EntityNotFoundException("Plan", id)

        db_plan.name = name

        self.session.add(db_plan)
        self.session.commit()
        self.session.refresh(db_plan)
        return db_plan


    ##------------------------Delete Operations-----------------------##
    def deletePlan(self, plan_id: int) -> bool:
        """
        Deletes a Plan record from the database.

        Removes everything in the plan too: its semesters with their courses
        and open slots, its Unscheduled tray, and its program links. These are
        deleted here, children first, rather than left to ON DELETE CASCADE,
        which the live database doesn't have on every table (some were rebuilt
        without their constraints).

        Args:
            plan_id: Primary key of the Plan to be deleted.

        Returns:
            True if the Plan existed and was deleted, otherwise False.
        """
        plan = self.session.get(Plan, plan_id)

        if plan is None:
            return False

        semester_ids = select(Semester.id).where(Semester.plan_id == plan_id)
        self.session.exec(delete(SemesterCourse).where(SemesterCourse.semester_id.in_(semester_ids)))
        self.session.exec(delete(SemesterSlot).where(SemesterSlot.semester_id.in_(semester_ids)))
        self.session.exec(delete(UnscheduledCourse).where(UnscheduledCourse.plan_id == plan_id))
        self.session.exec(delete(PlanProgram).where(PlanProgram.plan_id == plan_id))
        self.session.exec(delete(Semester).where(Semester.plan_id == plan_id))
        self.session.delete(plan)

        self.session.commit()
        return True

    ##------------------------Program Association Operations-----------------------##
    def addProgramToPlan(self, plan_id: int, program_id: int) -> None:
        """
        Associates a Program with a plan.

        Args:
            plan_id: ID of the Plan.
            program_id: ID of the Program to associate.

        Raises:
            EntityNotFoundException if the plan does not exist OR
                                    if the program does not exist
        """
        plan = self.session.get(Plan, plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", plan_id)

        program = self.session.get(Program, program_id)
        if program is None:
            raise EntityNotFoundException("Program", program_id)

        existing = self.session.get(PlanProgram, (plan_id, program_id))
        if existing:
            return

        plan_program = PlanProgram(plan_id=plan_id, program_id=program_id)
        self.session.add(plan_program)
        self.session.commit()


    def removeProgramFromPlan(self, plan_id: int, program_id: int) -> bool:
        """
        Removes a Program from a Plan.

        Args:
            plan_id: ID of the Plan.
            program_id: ID of the Program to remove.

        Returns:
            True if association existed and was removed, otherwise False.

        Raises:
            EntityNotFoundException if the plan does not exist OR
                                    if the program does not exist
        """
        plan = self.session.get(Plan, plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", plan_id)

        program = self.session.get(Program, program_id)
        if program is None:
            raise EntityNotFoundException("Program", program_id)

        plan_program = self.session.exec(
            select(PlanProgram)
            .where(PlanProgram.plan_id == plan_id)
            .where(PlanProgram.program_id == program_id)
        ).first()

        if plan_program is None:
            return False

        self.session.delete(plan_program)
        self.session.commit()
        return True

    def getProgramsForPlan(self, plan_id: int) -> List[int]:
        """
        Retrieves all Program IDs associated with a Plan.

        Args:
            plan_id: ID of the Plan.

        Returns:
            List of Program IDs linked to the Plan.

        Raises:
            EntityNotFoundException if the plan does not exist
        """
        plan = self.session.get(Plan, plan_id)
        if plan is None:
            raise EntityNotFoundException("Plan", plan_id)

        stmt = select(PlanProgram).where(PlanProgram.plan_id == plan_id)

        plan_programs = self.session.exec(stmt).all()

        return [plan_program.program_id for plan_program in plan_programs]
