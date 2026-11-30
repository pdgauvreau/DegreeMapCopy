"""
Access Service Module

Checks that the signed-in student owns the plan behind a request, for routes
addressed by a plan, semester or open slot. Anything that isn't theirs reads as
not found (404), the same as a plan that doesn't exist, so the API doesn't
reveal other students' plans.
"""

from uuid import UUID

from sqlmodel import Session

from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import Plan, Semester, SemesterSlot


class AccessService:
    def __init__(self, session: Session):
        self.session = session

    def plan(self, plan_id: int, user_id: UUID) -> Plan:
        """The plan, if the user owns it. Raises EntityNotFoundException otherwise."""
        plan = self.session.get(Plan, plan_id)
        if plan is None or plan.user_id != user_id:
            raise EntityNotFoundException("Plan", plan_id)
        return plan

    def semester(self, semester_id: int, user_id: UUID) -> Semester:
        """The semester, if it's in one of the user's plans. Raises EntityNotFoundException otherwise."""
        semester = self.session.get(Semester, semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)
        plan = self.session.get(Plan, semester.plan_id)
        if plan is None or plan.user_id != user_id:
            raise EntityNotFoundException("Semester", semester_id)
        return semester

    def slot(self, slot_id: int, user_id: UUID) -> SemesterSlot:
        """The open slot, if it's in one of the user's plans. Raises EntityNotFoundException otherwise."""
        slot = self.session.get(SemesterSlot, slot_id)
        if slot is None:
            raise EntityNotFoundException("Slot", slot_id)
        self.semester(slot.semester_id, user_id)
        return slot
