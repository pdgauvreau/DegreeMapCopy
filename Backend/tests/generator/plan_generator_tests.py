from app.models.enums import Term
from app.services.plan_generator import CourseInfo, GenerationInput, PlanGenerator, Requirement
from app.services.plan_service import semester_sequence


def _course(cid, code, credits=3, terms=None):
    return CourseInfo(cid, code, int(code.split()[-1]), credits, terms)


def _input(courses, prereqs=None, requirements=(), taken=(), count=4, max_credits=16, total=0):
    return GenerationInput(
        courses={c.id: c for c in courses},
        prereq_groups=prereqs or {},
        requirements=list(requirements),
        taken=set(taken),
        semesters=semester_sequence(Term.FALL, 2026, count),
        max_credits=max_credits,
        total_credits=total,
    )


def _semester_of(variant, cid):
    return next(i for i, sem in enumerate(variant.semesters) if cid in sem)


def test_prerequisites_come_before_the_courses_that_need_them():
    courses = [_course(1, "CS 1410"), _course(2, "CS 2420"), _course(3, "CS 3500")]
    prereqs = {2: [[(1, False)]], 3: [[(2, False)]]}
    req = Requirement("Core", 9, {1, 2, 3})
    variant = PlanGenerator(_input(courses, prereqs, [req])).build("direct")
    assert _semester_of(variant, 1) < _semester_of(variant, 2) < _semester_of(variant, 3)
    assert variant.unmet == [] and variant.unscheduled == []


def test_a_missing_prerequisite_is_added_even_outside_the_requirement():
    courses = [_course(1, "MATH 1210"), _course(2, "CS 2100")]
    req = Requirement("Core", 3, {2})
    variant = PlanGenerator(_input(courses, {2: [[(1, False)]]}, [req])).build("direct")
    assert variant.chosen == {1, 2}
    assert _semester_of(variant, 1) < _semester_of(variant, 2)


def test_taken_courses_count_and_are_not_scheduled_again():
    courses = [_course(1, "CS 1410"), _course(2, "CS 2420")]
    req = Requirement("Core", 6, {1, 2})
    variant = PlanGenerator(_input(courses, {2: [[(1, False)]]}, [req], taken={1})).build("direct")
    assert variant.chosen == {2}
    assert _semester_of(variant, 2) == 0


def test_corequisites_may_share_a_semester():
    courses = [_course(1, "PHYS 2210", 4), _course(2, "PHYS 2215", 1)]
    req = Requirement("Physics", 5, {1, 2})
    variant = PlanGenerator(_input(courses, {2: [[(1, True)]]}, [req])).build("direct")
    assert _semester_of(variant, 1) == _semester_of(variant, 2) == 0


def test_courses_go_in_terms_they_are_offered():
    courses = [_course(1, "CS 4150", terms="Spring")]
    variant = PlanGenerator(_input(courses, requirements=[Requirement("Core", 3, {1})])).build("direct")
    term, _ = semester_sequence(Term.FALL, 2026, 4)[_semester_of(variant, 1)]
    assert term == Term.SPRING


def test_a_requirement_the_catalog_cannot_fill_is_reported():
    courses = [_course(1, "CS 1410")]
    variant = PlanGenerator(_input(courses, requirements=[Requirement("Core", 9, {1})])).build("direct")
    assert variant.unmet == ["Core"]


def test_courses_that_do_not_fit_the_timeline_are_reported():
    courses = [_course(i, f"CS {1000 + i}", 4) for i in range(1, 7)]
    req = Requirement("Core", 24, {c.id for c in courses})
    variant = PlanGenerator(_input(courses, requirements=[req], count=1, max_credits=12)).build("direct")
    assert sum(len(s) for s in variant.semesters) == 3
    assert len(variant.unscheduled) == 3


def test_free_electives_fill_up_to_the_degree_total():
    courses = [_course(1, "CS 1410")]
    variant = PlanGenerator(_input(courses, requirements=[Requirement("Core", 3, {1})], count=2, total=12)).build("direct")
    assert sum(variant.elective_slots) == 3   # 9 more credits, in 3-credit slots


def test_overlap_variant_prefers_double_counting_courses():
    # 3 = only in A; 4 = in both A and B; 5 = only in B
    courses = [_course(3, "ART 1010"), _course(4, "HIST 2010"), _course(5, "PSY 1010")]
    reqs = [Requirement("A", 3, {3, 4}, is_gen_ed=True), Requirement("B", 3, {4, 5}, is_gen_ed=True)]
    gen = PlanGenerator(_input(courses, requirements=reqs))
    assert gen.build("direct").chosen == {3, 5}   # lowest-numbered course for each
    assert gen.build("overlap").chosen == {4}


def test_alternate_variant_takes_a_different_elective_path():
    courses = [_course(1, "CS 4100"), _course(2, "CS 4200"), _course(3, "CS 4300")]
    reqs = [Requirement("CS Electives", 3, {1, 2, 3})]
    variants = PlanGenerator(_input(courses, requirements=reqs)).variants()
    picks = [v.chosen for v in variants]
    assert picks[0] == {1}
    assert any(p != {1} for p in picks[1:])


def test_identical_variants_are_left_out():
    courses = [_course(1, "CS 1410")]
    variants = PlanGenerator(_input(courses, requirements=[Requirement("Core", 3, {1})])).variants()
    assert len(variants) == 1


def test_a_prerequisite_cycle_does_not_hang():
    courses = [_course(1, "X 1000"), _course(2, "X 2000")]
    prereqs = {1: [[(2, False)]], 2: [[(1, False)]]}
    variant = PlanGenerator(_input(courses, prereqs, [Requirement("Core", 3, {1, 2})])).build("direct")
    assert variant.unmet == ["Core"]
