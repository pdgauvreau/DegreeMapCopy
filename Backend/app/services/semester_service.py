from app.repositories.semester_repository import SemesterRepository
from app.repositories.course_repository import CourseRepository
from app.schemas.semester import SemesterCreate, SemesterUpdate
from app.models.schema import Semester, SemesterSlot
from app.exceptions.exceptions import UnprocessableContentException, EntityNotFoundException, InvalidOperationException
from app.models.enums import TERM_ORDER, SemesterKind
from app.services.term_offering import is_offered
from typing import List
from collections import defaultdict


def _term_label(term, year) -> str:
    """How a semester reads to a student, e.g. "Fall 2026"."""
    name = (term.value if hasattr(term, "value") else str(term)).capitalize()
    return f"{name} {year}" if year else name


def _kind(value) -> str:
    """A SemesterKind (or its value) as stored, e.g. "gap"."""
    return value.value if hasattr(value, "value") else str(value)


def _note(note: str | None) -> str | None:
    """A trimmed note, or None for a blank one."""
    return (note or "").strip() or None


def _refuse_gap(semester: Semester) -> None:
    """A gap semester has no classes: raise if one is being added to it."""
    if _kind(semester.kind) == SemesterKind.GAP.value:
        raise UnprocessableContentException(
            "gap_semester",
            f"{_term_label(semester.term, semester.year)} is a gap semester, so it has no classes. "
            "Make it a regular or study abroad semester to add courses.",
        )

class SemesterService:
    def __init__(self, repository: SemesterRepository, course_repository: CourseRepository):
        self.repository = repository
        self.course_repository = course_repository

    def create_semester(self, semester_data: SemesterCreate) -> Semester:
        existing_semesters = self.repository.getSemestersByPlanId(semester_data.plan_id)

        # check for duplicate (term, year)
        for sem in existing_semesters:
            if sem.term == semester_data.term and sem.year == semester_data.year:
                raise UnprocessableContentException(
                    "duplicate_semester",
                    f"{_term_label(semester_data.term, semester_data.year)} already exists for this plan",
                )

        new_semester = Semester(
            title=semester_data.title,
            year=semester_data.year,
            term=semester_data.term,
            plan_id=semester_data.plan_id,
            is_full_time=semester_data.is_full_time,
            kind=_kind(semester_data.kind),
            note=_note(semester_data.note),
        )
        return self.repository.createSemester(new_semester)

    def update_semester(self, semester: SemesterUpdate) -> Semester:
        existing = self.repository.getSemesterById(semester.id)
        if existing is None:
            raise EntityNotFoundException("Semester", semester.id)

        updated_semester = Semester(
            id=semester.id,
            plan_id=semester.plan_id,
            title=semester.title,
            term=semester.term,
            year=semester.year,
            is_full_time=semester.is_full_time,
        )

        existing_semesters = self.repository.getSemestersByPlanId(semester.plan_id)

        for sem in existing_semesters:
            if sem.id != semester.id and sem.term == semester.term and sem.year == semester.year:
                raise UnprocessableContentException(
                    "duplicate_semester",
                    f"{_term_label(semester.term, semester.year)} already exists for this plan",
                )

        return self.repository.updateSemester(updated_semester)

    def set_full_time(self, semester_id: int, is_full_time: bool) -> Semester:
        existing = self.repository.getSemesterById(semester_id)
        if existing is None:
            raise EntityNotFoundException("Semester", semester_id)

        updated_semester = Semester(
            id=existing.id,
            plan_id=existing.plan_id,
            title=existing.title,
            term=existing.term,
            year=existing.year,
            is_full_time=is_full_time,
        )
        return self.repository.updateSemester(updated_semester)

    def set_kind(self, semester_id: int, kind: SemesterKind, note: str | None) -> Semester:
        """
        Makes a semester regular, study abroad or a gap. Only an empty semester
        (no courses or open slots) can become a gap, since a gap has no classes.

        Raises:
            EntityNotFoundException if the semester does not exist.
            UnprocessableContentException if a semester with courses would become a gap.
        """
        semester = self.repository.getSemesterById(semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)
        if _kind(kind) == SemesterKind.GAP.value:
            has_slots = any(s.semester_id == semester_id for s in self.repository.getSlotsByPlanId(semester.plan_id))
            if self.repository.getCoursesForSemester(semester_id) or has_slots:
                raise UnprocessableContentException(
                    "semester_not_empty",
                    f"Move or remove {_term_label(semester.term, semester.year)}'s courses first: "
                    "a gap semester has no classes.",
                )
        return self.repository.setSemesterKind(semester_id, _kind(kind), _note(note))

    def add_placeholder(self, semester_id: int, label: str, credits: float) -> SemesterSlot:
        """
        Adds placeholder credits to a study abroad semester: courses the student
        expects to take there that aren't matched to a U course yet. They count
        toward credits, and can be filled with a course later like an open slot.

        Raises:
            EntityNotFoundException if the semester does not exist.
            UnprocessableContentException if the semester isn't study abroad.
        """
        semester = self.repository.getSemesterById(semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)
        if _kind(semester.kind) != SemesterKind.ABROAD.value:
            raise UnprocessableContentException(
                "not_abroad", "Placeholder credits are for study abroad semesters.")
        return self.repository.createSlot(SemesterSlot(
            semester_id=semester_id, label=label.strip(), credits=credits, is_placeholder=True))

    def set_abroad_approved(self, semester_id: int, course_id: int, approved: bool) -> None:
        """
        Marks a course in a study abroad semester as approved (the study abroad
        office has signed off on it as this U course), or not yet.

        Raises:
            EntityNotFoundException if the semester doesn't exist, or the course isn't in it.
            UnprocessableContentException if the semester isn't study abroad.
        """
        semester = self.repository.getSemesterById(semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)
        if _kind(semester.kind) != SemesterKind.ABROAD.value:
            raise UnprocessableContentException(
                "not_abroad", "Only courses in a study abroad semester need approval.")
        if not self.repository.setAbroadApproved(semester_id, course_id, approved):
            raise EntityNotFoundException("SemesterCourse", course_id)

    def delete_semester(self, semester_id: int) -> bool:
        return self.repository.deleteSemester(semester_id)

    def add_course_to_semester(self, semester_id: int, course_id: int, ignore_prereqs: bool = False) -> None:
        semester = self.repository.getSemesterById(semester_id)
        if semester is None:
            raise EntityNotFoundException("Semester", semester_id)
        _refuse_gap(semester)

        # ignore_prereqs is the student's "I meet this course's prerequisites".
        # It's saved with the course, which then isn't flagged, and its own
        # prerequisites count as met for courses from that semester on.
        if not ignore_prereqs:
            self._check_prereqs(semester, course_id)

        self.repository.addCourseToSemester(semester_id, course_id, prereqs_confirmed=ignore_prereqs)

    def move_course_to_semester(self, from_semester_id: int, to_semester_id: int, course_id: int,
                                ignore_prereqs: bool = False) -> None:
        """
        Moves a planned course to another semester of the same plan. The
        course's prerequisites are checked against its new semester, just as
        when it's first added. Courses that depend on it aren't blocked if the
        move breaks their prerequisites -- get_prereq_issues flags them.
        """
        source = self.repository.getSemesterById(from_semester_id)
        if source is None:
            raise EntityNotFoundException("Semester", from_semester_id)
        target = self.repository.getSemesterById(to_semester_id)
        if target is None:
            raise EntityNotFoundException("Semester", to_semester_id)
        if source.plan_id != target.plan_id:
            raise InvalidOperationException("Courses can only be moved between semesters of the same plan")
        if from_semester_id == to_semester_id:
            return
        _refuse_gap(target)

        # A course the student confirmed meeting the prerequisites of keeps that
        # confirmation when moved, and isn't checked again
        confirmed = ignore_prereqs or (from_semester_id, course_id) in set(
            self.repository.getPrereqConfirmedCourses(source.plan_id))
        if not confirmed:
            self._check_prereqs(target, course_id)

        self.repository.moveCourseToSemester(from_semester_id, to_semester_id, course_id,
                                             prereqs_confirmed=confirmed)

    def _check_prereqs(self, semester: Semester, course_id: int) -> None:
        """Raises InvalidOperationException if course_id's prerequisites aren't
        planned before `semester`."""
        prereqs = self.course_repository.getPrerequisiteLinks(course_id)
        if not prereqs:
            return
        all_semesters = self.repository.getSemestersByPlanId(semester.plan_id)
        courses_by_semester = self._courses_by_semester(semester.plan_id, all_semesters)
        credit = self._confirmed_prereq_credit(semester.plan_id, all_semesters)
        missing_groups = _missing_prereq_groups(prereqs, semester, all_semesters, courses_by_semester,
                                                credit(semester))
        if missing_groups:
            raise InvalidOperationException(
                f"Prerequisites not satisfied: {', '.join(missing_groups)}"
            )

    def remove_course_from_semester(self, semester_id: int, course_id: int) -> bool:
        removed = self.repository.removeCourseFromSemester(semester_id, course_id)
        if not removed:
            raise EntityNotFoundException("SemesterCourse", None)
        return True

    def get_courses_for_semester(self, semester_id: int) -> List[int]:
        return self.repository.getCoursesForSemester(semester_id)

    def get_prereq_issues(self, plan_id: int) -> list[dict]:
        """
        Finds every planned course whose prerequisites aren't met by the
        plan as it stands now — e.g. after a prerequisite was removed or its
        semester was deleted or moved later. Uses the same rules as
        add_course_to_semester.

        Returns:
            [{"semester_id", "course_id", "missing": ["CS 2420 or CS 2020", ...]}]
        """
        all_semesters = self.repository.getSemestersByPlanId(plan_id)
        courses_by_semester = self._courses_by_semester(plan_id, all_semesters)
        planned_ids = set().union(*courses_by_semester.values()) if courses_by_semester else set()

        links_by_course: dict[int, list] = defaultdict(list)
        for prereq, junction in self.course_repository.getPrerequisiteLinksForCourses(list(planned_ids)):
            links_by_course[junction.course_id].append((prereq, junction))

        confirmed = set(self.repository.getPrereqConfirmedCourses(plan_id))
        credit = self._confirmed_prereq_credit(plan_id, all_semesters, confirmed, links_by_course)

        issues = []
        for sem in all_semesters:
            for course_id in sorted(courses_by_semester[sem.id]):
                links = links_by_course.get(course_id)
                if not links or (sem.id, course_id) in confirmed:
                    continue
                missing = _missing_prereq_groups(links, sem, all_semesters, courses_by_semester, credit(sem))
                if missing:
                    issues.append({"semester_id": sem.id, "course_id": course_id, "missing": missing})
        return issues

    def get_term_warnings(self, plan_id: int) -> list[dict]:
        """
        Finds every planned course placed in a term the catalog says it usually
        isn't offered, e.g. a spring-only course in a fall semester. A soft
        warning: placing the course is still allowed. Courses whose offering
        isn't stated, semesters whose term is unsure, and study abroad semesters
        (the host school has its own calendar) are never flagged.

        Returns:
            [{"semester_id", "course_id", "terms_offered": "Spring"}]
        """
        all_semesters = self.repository.getSemestersByPlanId(plan_id)
        courses_by_semester = self._courses_by_semester(plan_id, all_semesters)
        planned_ids = set().union(*courses_by_semester.values()) if courses_by_semester else set()
        courses = {c.id: c for c in self.course_repository.getCoursesByIds(list(planned_ids))}

        warnings = []
        for sem in all_semesters:
            if _kind(sem.kind) == SemesterKind.ABROAD.value:
                continue
            for course_id in sorted(courses_by_semester[sem.id]):
                course = courses.get(course_id)
                if course and is_offered(course.terms_offered, sem.term, sem.year) is False:
                    warnings.append({"semester_id": sem.id, "course_id": course_id,
                                     "terms_offered": course.terms_offered})
        return warnings

    def _courses_by_semester(self, plan_id: int, all_semesters) -> dict[int, set[int]]:
        """Each semester's course ids, loaded in one query (a round trip per semester made checks slow)."""
        found = self.repository.getCourseIdsBySemesterForPlan(plan_id)
        return {sem.id: set(found.get(sem.id, ())) for sem in all_semesters}

    def _confirmed_prereq_credit(self, plan_id, all_semesters, confirmed=None, links_by_course=None):
        """
        Courses to treat as already taken, beyond those planned earlier:
        - transfer credit (also AP, IB, concurrent enrollment): before every semester
        - prerequisites a student vouched for. A course placed with "I meet this
          course's prerequisites" means its prerequisites were met before its
          semester, so they count as met for any course in that semester or later.
          E.g. confirming CS 2420 (needs CS 1410 or CS 1420) lets CS 3500, which
          also needs CS 1410, follow it without CS 1410 in the plan.

        Returns:
            A function: semester -> set of course ids to treat as already taken.
        """
        transfer = self.repository.getTransferCourseIdsForPlan(plan_id)
        if confirmed is None:
            confirmed = set(self.repository.getPrereqConfirmedCourses(plan_id))
        if not confirmed:
            return lambda semester: set(transfer)
        if links_by_course is None:
            links_by_course = defaultdict(list)
            for prereq, junction in self.course_repository.getPrerequisiteLinksForCourses(
                    [course_id for _, course_id in confirmed]):
                links_by_course[junction.course_id].append((prereq, junction))

        order = {sem.id: (sem.year, TERM_ORDER[sem.term]) for sem in all_semesters}
        credits = [
            (order[semester_id], {prereq.id for prereq, _ in links_by_course.get(course_id, ())})
            for semester_id, course_id in confirmed if semester_id in order
        ]

        def credit(semester) -> set[int]:
            target = (semester.year, TERM_ORDER[semester.term])
            return set(transfer).union(*(ids for at, ids in credits if at <= target))
        return credit

    def get_semesters_with_courses(self, plan_id: int) -> list[dict]:
        semesters = self.repository.getSemestersByPlanId(plan_id)
        slots_by_semester = defaultdict(list)
        for slot in self.repository.getSlotsByPlanId(plan_id):
            slots_by_semester[slot.semester_id].append(slot)
        course_ids = self.repository.getCourseIdsBySemesterForPlan(plan_id) if semesters else {}
        approved = defaultdict(list)
        if any(_kind(sem.kind) == SemesterKind.ABROAD.value for sem in semesters):
            for semester_id, course_id in self.repository.getAbroadApprovedCourses(plan_id):
                approved[semester_id].append(course_id)
        result = []
        for sem in semesters:
            result.append({**sem.model_dump(), "courses": list(course_ids.get(sem.id, [])),
                           "approved_courses": approved[sem.id],
                           "slots": [slot.model_dump() for slot in slots_by_semester[sem.id]]})
        return result


def _missing_prereq_groups(prereqs, semester, all_semesters, courses_by_semester, credited_ids=frozenset()) -> list[str]:
    """
    Returns the unmet prerequisite groups for a course placed in `semester`,
    each formatted like "CS 2420 or CS 2020". Empty list means all met.

    Args:
        prereqs: (Course, CoursePrerequisite) tuples for the course
        semester: the semester the course is (or would be) in
        all_semesters: every semester in the plan
        courses_by_semester: semester id -> set of course ids in it
        credited_ids: course ids to treat as taken before `semester` (prerequisites
                      the student confirmed meeting, see _confirmed_prereq_credit)
    """
    target_order = (semester.year, TERM_ORDER[semester.term])

    # collect course IDs from earlier semesters (and same semester for co-reqs)
    earlier_course_ids = set(credited_ids)
    same_semester_course_ids = set()
    for sem in all_semesters:
        sem_order = (sem.year, TERM_ORDER[sem.term])
        if sem_order < target_order:
            earlier_course_ids.update(courses_by_semester.get(sem.id, ()))
        elif sem_order == target_order and sem.id != semester.id:
            same_semester_course_ids.update(courses_by_semester.get(sem.id, ()))

    # group prereqs by group_id — same group = OR (any one satisfies)
    groups: dict[int, list] = defaultdict(list)
    for course, junction in prereqs:
        groups[junction.group_id].append((course, junction.is_corequisite))

    missing_groups = []
    for members in groups.values():
        satisfied = False
        for course, is_corequisite in members:
            allowed_ids = earlier_course_ids | (same_semester_course_ids if is_corequisite else set())
            if course.id in allowed_ids:
                satisfied = True
                break
        if not satisfied:
            names = " or ".join(f"{c.department} {c.course_number}" for c, _ in members)
            missing_groups.append(names)
    return missing_groups
