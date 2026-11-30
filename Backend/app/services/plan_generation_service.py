"""
Plan Generation Service Module

Loads what the plan generator needs (services/plan_generator.py) for one of a
student's plans -- its programs' requirements, the gen eds, the student's
completed and transfer courses, and the catalog's prerequisites -- and saves
the variant the student picks as a new plan. The plan it started from is left
as it is.

Semesters of the plan before the generated timeline are the student's past:
they're kept, and their courses count as taken. Completed courses in no such
semester go into one "Earlier coursework" semester just before the timeline,
so they still count toward progress.
"""

from collections import defaultdict
from uuid import UUID

from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
from app.models.enums import TERM_ORDER, Term
from app.models.schema import Course, Plan, Semester, SemesterSlot
from app.repositories.course_repository import CourseRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.repositories.semester_repository import SemesterRepository
from app.repositories.user_repository import UserRepository
from app.schemas.plan_generation import ApplyGeneratedPlanRequest, GeneratePlanRequest
from app.services.gen_ed_service import GenEdService
from app.services.plan_generator import (
    ELECTIVE_SLOT_CREDITS, CourseInfo, GenerationInput, PlanGenerator, Requirement,
)
from app.services.plan_service import semester_sequence

MAX_PREREQ_DEPTH = 8   # prerequisite chains are loaded this many levels deep
ELECTIVE_LABEL = "Free Elective"


def _code(course: Course) -> str:
    return f"{course.department} {course.course_number}"


def _sort_key(term: Term, year: int) -> tuple[int, int]:
    return (year, TERM_ORDER[term])


def _semester_count(start_term: Term, start_year: int, end_term: Term, end_year: int) -> int:
    """Fall/spring semesters from the start through the end, inclusive."""
    for term in (start_term, end_term):
        if term not in (Term.FALL, Term.SPRING):
            raise UnprocessableContentException("invalid_timeline", "The timeline starts and ends in fall or spring")
    index = lambda term, year: year * 2 + (1 if term == Term.FALL else 0)   # noqa: E731
    count = index(end_term, end_year) - index(start_term, start_year) + 1
    if count < 1:
        raise UnprocessableContentException("invalid_timeline", "Graduation comes before the start")
    if count > 16:
        raise UnprocessableContentException("invalid_timeline", "The timeline is longer than 16 semesters")
    return count


def _term_before(term: Term, year: int) -> tuple[Term, int]:
    return (Term.SPRING, year) if term == Term.FALL else (Term.FALL, year - 1)


class PlanGenerationService:
    def __init__(self, plan_repository: PlanRepository, requirement_category_repository: RequirementCategoryRepository,
                 semester_repository: SemesterRepository, user_repository: UserRepository,
                 course_repository: CourseRepository, gen_ed_service: GenEdService | None = None):
        self.plan_repository = plan_repository
        self.requirement_category_repository = requirement_category_repository
        self.semester_repository = semester_repository
        self.user_repository = user_repository
        self.course_repository = course_repository
        self.gen_ed_service = gen_ed_service or GenEdService(course_repository)

    def _owned_plan(self, plan_id: int, user_id: UUID) -> Plan:
        plan = self.plan_repository.getPlanById(plan_id)
        if plan is None or plan.user_id != user_id:
            raise EntityNotFoundException("Plan", plan_id)
        return plan

    # ── Generate ─────────────────────────────────────────────────────────
    def generate(self, plan_id: int, user_id: UUID, request: GeneratePlanRequest) -> dict:
        self._owned_plan(plan_id, user_id)
        count = _semester_count(request.start_term, request.start_year, request.end_term, request.end_year)
        timeline = semester_sequence(request.start_term, request.start_year, count)
        start = _sort_key(request.start_term, request.start_year)

        catalog: dict[int, Course] = {}

        # The plan's past: semesters before the timeline, kept with their courses
        prior = []
        placed_before: set[int] = set()
        course_ids_by_semester = self.semester_repository.getCourseIdsBySemesterForPlan(plan_id)
        for sem in sorted(self.semester_repository.getSemestersByPlanId(plan_id), key=lambda s: _sort_key(s.term, s.year)):
            if sem.term == Term.UNSURE or _sort_key(sem.term, sem.year) >= start:
                continue
            ids = list(course_ids_by_semester.get(sem.id, []))
            if ids:
                prior.append((sem.term, sem.year, sem.title, ids))
                placed_before.update(ids)

        completed = self.user_repository.getCompletedCourses(user_id)
        transfer = self.user_repository.getTransferCourses(user_id)
        for course in [*completed, *transfer]:
            catalog[course.id] = course
        transfer_ids = {c.id for c in transfer}
        loose_completed = [c.id for c in completed if c.id not in placed_before and c.id not in transfer_ids]
        if loose_completed:
            term, year = _term_before(request.start_term, request.start_year)
            prior.append((term, year, "Earlier coursework", loose_completed))
        taken = placed_before | {c.id for c in completed} | transfer_ids

        requirements = self._requirements(plan_id, catalog)
        self._load_prereqs(catalog, set(catalog))
        prereq_groups = self._prereq_groups(set(catalog), catalog)

        data = GenerationInput(
            courses={cid: CourseInfo(cid, _code(c), c.course_number, c.credits, c.terms_offered) for cid, c in catalog.items()},
            prereq_groups=prereq_groups,
            requirements=requirements,
            taken=taken,
            semesters=timeline,
            max_credits=request.max_credits,
        )
        variants = PlanGenerator(data).variants()

        def course_out(cid: int) -> dict:
            c = catalog[cid]
            return {"id": cid, "code": _code(c), "name": c.name, "credits": c.credits}

        def semester_out(term, year, title, ids, slots=0) -> dict:
            return {
                "term": term, "year": year, "title": title, "courses": [course_out(i) for i in ids if i in catalog],
                "elective_slots": slots,
                "credits": sum(catalog[i].credits for i in ids if i in catalog) + slots * ELECTIVE_SLOT_CREDITS,
            }

        prior_out = [semester_out(term, year, title, ids) for term, year, title, ids in sorted(prior, key=lambda p: _sort_key(p[0], p[1]))]
        prior_credits = sum(s["credits"] for s in prior_out) + sum(catalog[i].credits for i in transfer_ids)
        result = []
        for v in variants:
            semesters = [semester_out(term, year, None, ids, slots)
                         for (term, year), ids, slots in zip(timeline, v.semesters, v.elective_slots)]
            result.append({
                "strategy": v.strategy, "label": v.label, "description": v.description,
                "semesters": semesters,
                "unscheduled": [course_out(i) for i in v.unscheduled],
                "unmet": v.unmet,
                "total_credits": prior_credits + sum(s["credits"] for s in semesters),
                "heaviest_semester": max((s["credits"] for s in semesters), default=0),
            })
        return {"prior": prior_out, "variants": result}

    def _requirements(self, plan_id: int, catalog: dict[int, Course]) -> list[Requirement]:
        """The plan's program categories and the gen eds, adding their courses to `catalog`."""
        requirements = []
        category_course_ids = {}
        for program_id in self.plan_repository.getProgramsForPlan(plan_id):
            for category in self.requirement_category_repository.getCategoriesByProgramId(program_id):
                ids = set(self.requirement_category_repository.getCoursesForCategory(category.id))
                category_course_ids[category.id] = ids
                requirements.append(Requirement(category.name, category.required_credits, ids))
        missing = {i for ids in category_course_ids.values() for i in ids} - set(catalog)
        for course in self.course_repository.getCoursesByIds(list(missing)):
            catalog[course.id] = course
        for gen_ed in self.gen_ed_service.get_requirements():
            for course in gen_ed["courses"]:
                catalog.setdefault(course.id, course)
            requirements.append(Requirement(
                gen_ed["name"], gen_ed["required_credits"], {c.id for c in gen_ed["courses"]}, is_gen_ed=True,
            ))
        return requirements

    def _load_prereqs(self, catalog: dict[int, Course], frontier: set[int]) -> None:
        """Adds every prerequisite of the catalog's courses (and theirs, ...) to it."""
        seen = set(frontier)
        self._links = defaultdict(list)
        for _ in range(MAX_PREREQ_DEPTH):
            if not frontier:
                break
            found = set()
            for prereq, junction in self.course_repository.getPrerequisiteLinksForCourses(list(frontier)):
                self._links[junction.course_id].append((prereq.id, junction.group_id, junction.is_corequisite))
                catalog.setdefault(prereq.id, prereq)
                found.add(prereq.id)
            frontier = found - seen
            seen |= found

    def _prereq_groups(self, course_ids: set[int], catalog) -> dict[int, list[list[tuple[int, bool]]]]:
        result = {}
        for cid in course_ids:
            groups = defaultdict(list)
            for prereq_id, group_id, is_coreq in self._links.get(cid, ()):
                groups[group_id].append((prereq_id, is_coreq))
            if groups:
                result[cid] = list(groups.values())
        return result

    # ── Apply ────────────────────────────────────────────────────────────
    def apply(self, plan_id: int, user_id: UUID, request: ApplyGeneratedPlanRequest) -> Plan:
        """Saves a generated plan as a new plan with the same programs."""
        self._owned_plan(plan_id, user_id)
        seen: set[int] = set()
        for sem in request.semesters:
            for cid in sem.course_ids:
                if cid in seen:
                    raise UnprocessableContentException("duplicate_course", f"Course {cid} is placed twice")
                seen.add(cid)
        found = {c.id for c in self.course_repository.getCoursesByIds(list(seen))}
        if found != seen:
            raise EntityNotFoundException("Course", min(seen - found))

        plan = self.plan_repository.createPlan(Plan(name=request.name, user_id=user_id))
        for program_id in self.plan_repository.getProgramsForPlan(plan_id):
            self.plan_repository.addProgramToPlan(plan.id, program_id)
        for sem in sorted(request.semesters, key=lambda s: _sort_key(s.term, s.year)):
            semester = Semester(
                plan_id=plan.id,
                title=sem.title or f"{sem.term.value.capitalize()} {sem.year}",
                term=sem.term, year=sem.year,
            )
            slots = [
                SemesterSlot(label=ELECTIVE_LABEL, credits=ELECTIVE_SLOT_CREDITS, sort_order=100 + i)
                for i in range(sem.elective_slots)
            ]
            self.semester_repository.createSemesterWithCourses(semester, sem.course_ids, slots)
        return plan
