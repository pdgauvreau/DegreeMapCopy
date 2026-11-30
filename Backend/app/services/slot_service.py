"""
Slot Service Module

Open slots in a plan ("Gen Ed (DV)", "CS Elective"): which courses can fill
one, filling it, and dismissing it.
"""

from typing import List

from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import Course, SemesterSlot
from app.repositories.course_repository import CourseRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.repositories.semester_repository import SemesterRepository
from app.services.semester_service import SemesterService
from app.services.slot_rules import slot_rule


class SlotService:
    def __init__(self, repository: SemesterRepository, course_repository: CourseRepository,
                 plan_repository: PlanRepository, requirement_category_repository: RequirementCategoryRepository,
                 semester_service: SemesterService):
        self.repository = repository
        self.course_repository = course_repository
        self.plan_repository = plan_repository
        self.requirement_category_repository = requirement_category_repository
        self.semester_service = semester_service

    def get_options(self, slot_id: int) -> dict:
        """
        The courses that can fill a slot, leaving out any already in the plan or
        that the student has transfer credit for.

        Returns:
            {"slot", "description", "courses"}. An empty course list means there's
            no list to draw from (e.g. a free elective): the student searches the catalog.

        Raises:
            EntityNotFoundException if the slot doesn't exist.
        """
        slot = self._get_slot(slot_id)
        plan_id = self.repository.getSemesterById(slot.semester_id).plan_id
        rule = slot_rule(slot.label)
        description = rule.description
        if slot.is_placeholder:
            # Study abroad credits: the student swaps in the U course they count as
            return {"slot": slot, "courses": [],
                    "description": "Search for the U course this counts as. It replaces the placeholder credits."}

        courses: List[Course] = []
        if rule.gen_ed_codes:
            codes = set(rule.gen_ed_codes)
            courses += [
                c for c in self.course_repository.getCoursesWithAttributes()
                if codes & set(c.attributes or [])
                and (rule.min_course_number is None or c.course_number >= rule.min_course_number)
            ]
        if rule.category:
            category_course_ids: set[int] = set()
            for program_id in self.plan_repository.getProgramsForPlan(plan_id):
                for category in self.requirement_category_repository.getCategoriesByProgramId(program_id):
                    if category.name == rule.category:
                        category_course_ids.update(self.requirement_category_repository.getCoursesForCategory(category.id))
            if category_course_ids:
                courses += self.course_repository.getCoursesByIds(list(category_course_ids))
            else:
                description = (f"There's no {rule.category} list for this plan's programs yet. "
                               "Search the catalog for a course.")

        # Already planned, or already have transfer credit for: nothing to fill
        taken = self.repository.getPlannedCourseIdsByPlanId(plan_id) | self.repository.getTransferCourseIdsForPlan(plan_id)
        unique = {c.id: c for c in courses if c.id not in taken}
        ordered = sorted(unique.values(), key=lambda c: (c.department, c.course_number))
        return {"slot": slot, "description": description, "courses": ordered}

    def fill(self, slot_id: int, course_id: int, ignore_prereqs: bool = False) -> None:
        """
        Puts a course in the slot's semester in place of the slot. Placing the course
        follows the usual rules: its prerequisites are checked (ignore_prereqs is the
        student's "I meet this course's prerequisites"), and it can't already be in
        the plan. The slot is only removed once the course is placed.

        Raises:
            EntityNotFoundException if the slot or course doesn't exist.
            InvalidOperationException if the course's prerequisites aren't met.
            UnprocessableContentException if the course is already in the plan.
        """
        slot = self._get_slot(slot_id)
        self.semester_service.add_course_to_semester(slot.semester_id, course_id, ignore_prereqs=ignore_prereqs)
        self.repository.deleteSlot(slot_id)

    def delete(self, slot_id: int) -> None:
        """Dismisses a slot the student won't fill, e.g. "Free Elective, if needed"."""
        if not self.repository.deleteSlot(slot_id):
            raise EntityNotFoundException("Slot", slot_id)

    def _get_slot(self, slot_id: int) -> SemesterSlot:
        slot = self.repository.getSlotById(slot_id)
        if slot is None:
            raise EntityNotFoundException("Slot", slot_id)
        return slot
