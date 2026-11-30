from uuid import UUID
from app.repositories.plan_repository import PlanRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.repositories.user_repository import UserRepository
from app.repositories.semester_repository import SemesterRepository
from app.repositories.course_repository import CourseRepository
from app.repositories.plan_template_repository import PlanTemplateRepository
from app.schemas.plan import PlanCreate
from app.models.schema import Plan, PlanTemplateItem, Semester, SemesterSlot
from app.models.enums import Term
from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
from datetime import date
from typing import List


def semester_sequence(start_term: Term, start_year: int, count: int) -> list[tuple[Term, int]]:
    """
    `count` consecutive fall/spring semesters starting at start_term/start_year.
    Spring follows fall into the next calendar year: Fall 2026, Spring 2027, Fall 2027...
    """
    if start_term not in (Term.FALL, Term.SPRING):
        raise ValueError("start_term must be fall or spring")
    term, year = start_term, start_year
    sequence = []
    for _ in range(count):
        sequence.append((term, year))
        if term == Term.FALL:
            term, year = Term.SPRING, year + 1
        else:
            term = Term.FALL
    return sequence


def _places_course(item: PlanTemplateItem) -> bool:
    # A choice carries its default option in the course fields; a placeholder
    # (an elective or gen-ed slot) has none and is left for the student.
    return item.kind in ("course", "choice") and item.course_number is not None


def _template_slots(items: list[PlanTemplateItem], semester_count: int) -> list[list[SemesterSlot]]:
    """The template's open slots (its placeholders) for each of the plan's first `semester_count` semesters."""
    slots: list[list[SemesterSlot]] = [[] for _ in range(semester_count)]
    for item in items:
        if not _places_course(item) and item.semester_index <= semester_count:
            slots[item.semester_index - 1].append(SemesterSlot(
                label=item.display_label, credits=item.credits,
                sort_order=item.sort_order, is_optional=item.is_optional,
            ))
    return slots


class PlanService:
    def __init__(self, repository: PlanRepository, requirement_category_repository: RequirementCategoryRepository,
                 semester_repository: SemesterRepository, user_repository: UserRepository, course_repository: CourseRepository,
                 plan_template_repository: PlanTemplateRepository):
        self.repository = repository
        self.requirement_category_repository = requirement_category_repository
        self.user_repository = user_repository
        self.semester_repository = semester_repository
        self.course_repository = course_repository
        self.plan_template_repository = plan_template_repository

    def get_plan_templates(self) -> list[dict]:
        rows = self.plan_template_repository.getTemplates()
        items = self.plan_template_repository.getItemsForTemplates([t.id for t, _ in rows])
        courses, slots = {}, {}
        for item in items:
            counts = courses if _places_course(item) else slots
            counts[item.template_id] = counts.get(item.template_id, 0) + 1
        return [
            {
                "id": t.id,
                "name": f"{t.duration}-year plan, Track {t.track}",
                "description": t.track_description,
                "program": program.catalog_program_name or program.name,
                "program_code": t.program_code,
                "duration": t.duration,
                "track": t.track,
                "total_credits": t.stated_total_credits,
                "semester_count": t.semester_count,
                "course_count": courses.get(t.id, 0),
                "open_slot_count": slots.get(t.id, 0),
                "source": f"{t.source_file}, {t.source_updated}",
            }
            for t, program in rows
        ]

    def create_plan(self, plan_data: PlanCreate, user_id: UUID) -> Plan:
        template = None
        if plan_data.template_id is not None:
            template = self.plan_template_repository.getTemplateById(plan_data.template_id)
            if template is None:
                raise EntityNotFoundException("Plan template", plan_data.template_id)

        # Validate the timeline before anything is written.
        semester_count = plan_data.semester_count
        if template and semester_count is None:
            semester_count = template.semester_count
        sequence = []
        if semester_count:
            try:
                sequence = semester_sequence(
                    plan_data.start_term,
                    plan_data.start_year or date.today().year,
                    semester_count,
                )
            except ValueError as err:
                raise UnprocessableContentException("invalid_timeline", str(err))

        new_plan = Plan(
            name=plan_data.name,
            user_id=user_id
        )
        plan = self.repository.createPlan(new_plan)

        # One course id list per semester. A template legitimately holds courses
        # whose prerequisites sit in an earlier semester of the same plan, so this
        # skips SemesterService's prerequisite check -- the order is the department's.
        # The template's open slots (Gen Ed, electives) come along for the student to fill.
        items = self.plan_template_repository.getItemsForTemplates([template.id]) if template else []
        placements = self._template_course_ids(items, len(sequence)) if template else []
        open_slots = _template_slots(items, len(sequence))
        for index, (term, year) in enumerate(sequence):
            semester = Semester(
                plan_id=plan.id,
                title=f"{term.value.capitalize()} {year}",
                term=term,
                year=year,
            )
            course_ids = placements[index] if index < len(placements) else []
            if course_ids or open_slots[index]:
                self.semester_repository.createSemesterWithCourses(semester, course_ids, open_slots[index])
            else:
                self.semester_repository.createSemester(semester)

        return plan

    def _template_course_ids(self, items: list[PlanTemplateItem], semester_count: int) -> list[list[int]]:
        """Course ids to place in each of the plan's first `semester_count` semesters."""
        items = [item for item in items if _places_course(item) and item.semester_index <= semester_count]
        catalog = self.course_repository.getCoursesByCodes(
            [(item.department, item.course_number) for item in items]
        )
        result: list[list[int]] = [[] for _ in range(semester_count)]
        placed: set[int] = set()
        for item in items:
            course = catalog.get((item.department, item.course_number))
            if course is None or course.id in placed:
                continue  # dropped from the catalog, or already placed earlier in the plan
            placed.add(course.id)
            result[item.semester_index - 1].append(course.id)
        return result

    def get_plan_by_id(self, plan_id: int, user_id: UUID) -> Plan:
        return self._get_owned_plan(plan_id, user_id)

    def get_shared_plan(self, plan_id: int) -> dict:
        """Returns the safe data needed by a public shared-plan view."""

        plan = self.repository.getPlanById(plan_id)

        if plan is None:
            raise EntityNotFoundException("Plan", plan_id)

        raw_semesters = self.semester_repository.getSemestersByPlanId(plan_id)

        semesters = []

        for semester in raw_semesters:
            course_ids = self.semester_repository.getCoursesForSemester(semester.id)

            semesters.append(
                {
                    **semester.model_dump(),
                    "courses": list(course_ids),
                }
            )
        planned_course_ids = sorted(
            {course_id for semester in semesters for course_id in semester["courses"]}
        )

        planned_courses = self.course_repository.getCoursesByIds(
            planned_course_ids
        )

        program_ids = self.repository.getProgramsForPlan(plan_id)
        completed_courses = self.user_repository.getCompletedCourses(plan.user_id)

        requirement_categories = []

        for program_id in program_ids:
            categories = self.requirement_category_repository.getCategoriesByProgramId(
                program_id
            )

            for category in categories:
                course_ids = self.requirement_category_repository.getCoursesForCategory(
                    category.id
                )

                courses = self.course_repository.getCoursesByIds(course_ids)

                requirement_categories.append(
                    {
                        "id": category.id,
                        "program_id": category.program_id,
                        "name": category.name,
                        "required_credits": category.required_credits,
                        "courses": courses,
                    }
                )

        return {
            "plan": {
                "id": plan.id,
                "name": plan.name,
                "created_at": plan.created_at,
            },
            "planned_courses": planned_courses,
            "semesters": semesters,
            "program_ids": program_ids,
            "requirement_categories": requirement_categories,
            "completed_course_ids": [course.id for course in completed_courses],
        }

    def _get_owned_plan(self, plan_id: int, user_id: UUID) -> Plan:
        """Fetches a plan, raising 404 if it doesn't exist or isn't owned by user_id."""
        plan = self.repository.getPlanById(plan_id)

        if plan is None or plan.user_id != user_id:
            raise EntityNotFoundException("Plan", plan_id)

        return plan

    def duplicate_plan(self, plan_id: int, user_id: UUID) -> Plan:
        """Copies one of the user's plans, named "<name> (copy)", for trying a what-if."""
        plan = self._get_owned_plan(plan_id, user_id)
        return self.repository.duplicatePlan(plan_id, f"{plan.name} (copy)")

    def get_unscheduled_courses(self, plan_id: int, user_id: UUID) -> List[int]:
        """The courses in the plan's Unscheduled holding tray (from removed semesters)."""
        self._get_owned_plan(plan_id, user_id)
        return self.semester_repository.getUnscheduledCourseIds(plan_id)

    def remove_unscheduled_course(self, plan_id: int, course_id: int, user_id: UUID) -> None:
        """Removes a course from the holding tray, and so from the plan. 404 if it isn't there."""
        self._get_owned_plan(plan_id, user_id)
        if not self.semester_repository.removeUnscheduledCourse(plan_id, course_id):
            raise EntityNotFoundException("Unscheduled course", course_id)

    def get_plans_by_user_id(self, user_id: UUID) -> List[Plan]:
        return self.repository.getPlansByUserId(user_id)

    def update_plan_name(self, plan_id: int, new_name: str, user_id: UUID) -> Plan:
        if not new_name.strip():
            raise ValueError("Plan name cannot be empty")

        self._get_owned_plan(plan_id, user_id)
        return self.repository.updatePlanName(plan_id, new_name)

    def delete_plan(self, plan_id: int, user_id: UUID) -> bool:
        self._get_owned_plan(plan_id, user_id)
        return self.repository.deletePlan(plan_id)

    def add_program_to_plan(self, plan_id: int, program_id: int, user_id: UUID) -> None:
        self._get_owned_plan(plan_id, user_id)
        return self.repository.addProgramToPlan(plan_id, program_id)

    def remove_program_from_plan(self, plan_id, program_id, user_id: UUID) -> bool:
        self._get_owned_plan(plan_id, user_id)
        return self.repository.removeProgramFromPlan(plan_id, program_id)

    def get_programs_for_plan(self, plan_id: int, user_id: UUID) -> List[int]:
        self._get_owned_plan(plan_id, user_id)
        return self.repository.getProgramsForPlan(plan_id)

    def calculate_requirement_categories_progress(self, plan_id: int, user_id: UUID) -> list[dict]:
        plan = self._get_owned_plan(plan_id, user_id)
        requirement_categories_progress_info = []
        program_ids = self.repository.getProgramsForPlan(plan_id)
        completed_course_ids = {
            course.id
            for course in self.user_repository.getCompletedCourses(plan.user_id)
        }
        requirement_categories = [
            category
            for program_id in program_ids
            for category in (
                self.requirement_category_repository.getCategoriesByProgramId(
                    program_id
                )
            )
        ]
        planned_course_ids = self.semester_repository.getPlannedCourseIdsByPlanId(
            plan_id
        )
        planned_course_ids = planned_course_ids - completed_course_ids

        for requirement_category in requirement_categories:
            progress_info = self._calculate_requirement_category_progress(
                requirement_category,
                completed_course_ids,
                planned_course_ids,
            )
            requirement_categories_progress_info.append(progress_info)

        return requirement_categories_progress_info


    def _calculate_matching_credits(
        self,
        category_course_ids: set[int],
        course_ids: set[int],
    ) -> float:
        matching_course_ids = category_course_ids & course_ids

        matching_courses = self.course_repository.getCoursesByIds(
            list(matching_course_ids)
        )

        return sum(course.credits for course in matching_courses)

    def _calculate_requirement_category_progress(self, requirement_category, completed_course_ids: set[int], planned_course_ids: set[int],) -> dict:
        category_course_ids = set(
            self.requirement_category_repository.getCoursesForCategory(
                requirement_category.id
            )
        )

        raw_completed_credits = self._calculate_matching_credits(
            category_course_ids,
            completed_course_ids,
        )

        raw_planned_credits = self._calculate_matching_credits(
            category_course_ids,
            planned_course_ids,
        )

        required_credits = requirement_category.required_credits

        completed_credits = min(
            raw_completed_credits,
            required_credits,
        )

        remaining_after_completed = max(
            required_credits - completed_credits,
            0,
        )

        planned_credits = min(
            raw_planned_credits,
            remaining_after_completed,
        )

        unplanned_credits = max(
            required_credits - completed_credits - planned_credits,
            0,
        )

        return {
            "requirement_category_id": requirement_category.id,
            "required_credits": required_credits,
            "completed_credits": completed_credits,
            "planned_credits": planned_credits,
            "unplanned_credits": unplanned_credits,
        }