"""
Plan generator module

Builds degree completion plans from scratch: which courses to take, and in
which semester. Pure logic over plain data, so it can be tested without a
database; services/plan_generation_service.py loads the data and saves a plan.

Two phases:

1. Selection. For each requirement group (a program's categories, then the gen
   eds), add courses until the group's credits are met, counting completed and
   transfer courses first. Every chosen course brings the prerequisites it
   still needs (one course from each AND group, cheapest first). A course
   counts toward every group that lists it, as in the plan editor's sidebar.

2. Scheduling. Walk the semesters in order. A course is ready once each of
   its prerequisite groups is met by a taken course or one placed earlier (a
   corequisite may share the semester), and it's usually offered that term.
   Picks alternate between courses others wait on (longest chain first) and
   standalone ones (lowest level first), up to the semester's credit target, which spreads the remaining credits
   evenly over the semesters left. Courses are also paced by level: a
   3000-level course waits until about a third of the way into the plan even
   if the catalog lists no prerequisites for it.

Variants come from how courses are picked where a group offers a choice:
fewest prerequisites, most double counting, or a different elective path.
"""

from __future__ import annotations

import math
from itertools import zip_longest
from dataclasses import dataclass, field

from app.models.enums import Term
from app.services.term_offering import is_offered

FULL_TIME_MIN = 12          # credits, as in the plan editor
ELECTIVE_SLOT_CREDITS = 3   # free elective slots come in this size
INFINITE = math.inf


@dataclass(frozen=True)
class CourseInfo:
    id: int
    code: str                       # "CS 2420"
    number: int
    credits: float
    terms_offered: str | None = None


@dataclass
class Requirement:
    name: str
    required_credits: float
    course_ids: set[int]
    is_gen_ed: bool = False


@dataclass
class GenerationInput:
    courses: dict[int, CourseInfo]
    # course id -> AND list of OR groups, each [(prerequisite id, is_corequisite)]
    prereq_groups: dict[int, list[list[tuple[int, bool]]]]
    requirements: list[Requirement]
    taken: set[int]                 # completed and transfer courses
    semesters: list[tuple[Term, int]]
    max_credits: float = 16
    total_credits: float = 122


@dataclass
class Variant:
    strategy: str
    label: str
    description: str
    semesters: list[list[int]]              # course ids per semester, parallel to the input semesters
    elective_slots: list[int]               # free elective slots (ELECTIVE_SLOT_CREDITS each) per semester
    unscheduled: list[int] = field(default_factory=list)   # chosen, but didn't fit the timeline
    unmet: list[str] = field(default_factory=list)          # requirement groups the catalog can't fill
    chosen: set[int] = field(default_factory=set)


STRATEGIES = {
    "direct": (
        "Fewest prerequisites",
        "Picks the courses with the shortest prerequisite chains, so there's the least to take first.",
    ),
    "overlap": (
        "Most double counting",
        "Prefers courses that count toward several requirements at once, leaving more room for free electives.",
    ),
    "alternate": (
        "Different elective path",
        "Where a requirement offers a choice, takes different courses from the fewest-prerequisites plan.",
    ),
}


class PlanGenerator:
    def __init__(self, data: GenerationInput):
        self.data = data
        self._cost_memo: dict[int, float] = {}

    # ── Prerequisite cost ────────────────────────────────────────────────
    def _group_met(self, group, have: set[int]) -> bool:
        return any(p in have for p, _ in group)

    def prereq_cost(self, course_id: int, _stack: frozenset = frozenset()) -> float:
        """Credits of prerequisites still to take before course_id (cheapest path); INFINITE if impossible."""
        if course_id in self._cost_memo:
            return self._cost_memo[course_id]
        total = 0.0
        for group in self.data.prereq_groups.get(course_id, []):
            if self._group_met(group, self.data.taken):
                continue
            options = [
                self.data.courses[p].credits + self.prereq_cost(p, _stack | {course_id})
                for p, _ in group
                if p in self.data.courses and p not in _stack and p != course_id
            ]
            total += min(options, default=INFINITE)
        # (A catalog cycle makes this depend on the path taken; close enough to rank by)
        self._cost_memo[course_id] = total
        return total

    # ── Selection ────────────────────────────────────────────────────────
    def _add_with_prereqs(self, course_id: int, chosen: set[int], in_requirements: set[int]) -> None:
        if course_id in chosen or course_id in self.data.taken:
            return
        chosen.add(course_id)
        for group in self.data.prereq_groups.get(course_id, []):
            if self._group_met(group, self.data.taken | chosen):
                continue
            options = [p for p, _ in group if p in self.data.courses and self.prereq_cost(p) < INFINITE]
            if not options:
                continue
            # Cheapest first; among equals, one that also fills a requirement
            best = min(options, key=lambda p: (
                self.data.courses[p].credits + self.prereq_cost(p),
                p not in in_requirements,
                self.data.courses[p].number,
            ))
            self._add_with_prereqs(best, chosen, in_requirements)

    def _credit_toward(self, req: Requirement, have: set[int]) -> float:
        return sum(self.data.courses[c].credits for c in req.course_ids & have if c in self.data.courses)

    def select(self, strategy: str, avoid: set[int] = frozenset()) -> tuple[set[int], list[str]]:
        """The courses to take (beyond those already taken), and the groups that can't be met."""
        chosen: set[int] = set()
        unmet: list[str] = []
        in_requirements = set().union(*(r.course_ids for r in self.data.requirements)) if self.data.requirements else set()
        # Program requirements before gen eds, so a major course that also
        # carries a gen-ed designation fills both
        ordered = sorted(self.data.requirements, key=lambda r: r.is_gen_ed)

        def still_short(have: set[int]) -> list[Requirement]:
            return [r for r in self.data.requirements if self._credit_toward(r, have) < r.required_credits]

        for req in ordered:
            while self._credit_toward(req, self.data.taken | chosen) < req.required_credits:
                candidates = [
                    c for c in req.course_ids
                    if c in self.data.courses and c not in chosen and c not in self.data.taken
                    and self.prereq_cost(c) < INFINITE
                ]
                if not candidates:
                    unmet.append(req.name)
                    break
                short = still_short(self.data.taken | chosen)

                def score(c: int):
                    info = self.data.courses[c]
                    cost = self.prereq_cost(c)
                    fills = sum(1 for r in short if c in r.course_ids)
                    if strategy == "overlap":
                        return (-fills, cost, info.number, info.code)
                    if strategy == "alternate":
                        return (c in avoid, cost, info.number, info.code)
                    return (cost, info.number, info.code)

                self._add_with_prereqs(min(candidates, key=score), chosen, in_requirements)
        return chosen, unmet

    # ── Scheduling ───────────────────────────────────────────────────────
    def _depths(self, chosen: set[int]) -> dict[int, int]:
        """For each chosen course, the length of the longest chain of chosen courses that need it."""
        needed_by: dict[int, list[int]] = {c: [] for c in chosen}
        for c in chosen:
            for group in self.data.prereq_groups.get(c, []):
                for p, _ in group:
                    if p in needed_by:
                        needed_by[p].append(c)
        memo: dict[int, int] = {}

        def depth(c: int, stack: frozenset = frozenset()) -> int:
            if c in memo:
                return memo[c]
            d = 1 + max((depth(n, stack | {c}) for n in needed_by[c] if n not in stack), default=0)
            memo[c] = d
            return d
        return {c: depth(c) for c in chosen}

    def _ready(self, course_id: int, index: int, placed_at: dict[int, int], pending: set[int]) -> bool:
        for group in self.data.prereq_groups.get(course_id, []):
            met = False
            viable = False
            for p, is_coreq in group:
                if p in self.data.taken:
                    met = True
                    break
                if p in placed_at:
                    viable = True
                    if placed_at[p] < index or (is_coreq and placed_at[p] == index):
                        met = True
                        break
            # A group none of whose courses is in the plan was judged
            # impossible during selection; it doesn't hold the course back
            if not met and (viable or any(p in pending for p, _ in group)):
                return False
        return True

    def _earliest(self, course_id: int) -> int:
        """The first semester index a course's level allows: 1000-level from the
        start, then a fifth of the timeline further for each level up."""
        level = max(1, min(6, self.data.courses[course_id].number // 1000))
        return min((level - 1) * len(self.data.semesters) // 5, len(self.data.semesters) - 1)

    def schedule(self, chosen: set[int]) -> tuple[list[list[int]], list[int]]:
        semesters = self.data.semesters
        placed: list[list[int]] = [[] for _ in semesters]
        placed_at: dict[int, int] = {}
        remaining = set(chosen)
        depths = self._depths(chosen)

        for index, (term, year) in enumerate(semesters):
            left = len(semesters) - index
            remaining_credits = sum(self.data.courses[c].credits for c in remaining)
            target = min(self.data.max_credits, max(FULL_TIME_MIN, math.ceil(remaining_credits / left)))
            load = 0.0
            progress = True
            while progress:
                progress = False
                ready = [
                    c for c in remaining
                    if index >= self._earliest(c) and self._ready(c, index, placed_at, remaining) and is_offered(self.data.courses[c].terms_offered, term, year) is not False
                ]
                # Take turns: a course others wait on (longest chain first), then
                # a standalone one (lowest level first), so each semester moves
                # the major along and works through gen eds alongside it
                chain = sorted((c for c in ready if depths[c] > 1),
                               key=lambda c: (-depths[c], self.data.courses[c].number, self.data.courses[c].code))
                alone = sorted((c for c in ready if depths[c] == 1),
                               key=lambda c: (self.data.courses[c].number, self.data.courses[c].code))
                ready = [c for pair in zip_longest(chain, alone) for c in pair if c is not None]
                for c in ready:
                    credits = self.data.courses[c].credits
                    if load + credits > target and load > 0:
                        continue
                    placed[index].append(c)
                    placed_at[c] = index
                    remaining.discard(c)
                    load += credits
                    progress = True   # a corequisite of it may now be ready too
        return placed, sorted(remaining, key=lambda c: self.data.courses[c].code)

    def _elective_slots(self, placed: list[list[int]], chosen: set[int]) -> list[int]:
        """Free elective slots per semester, to bring the plan to the degree's total credits."""
        counted = sum(self.data.courses[c].credits for c in (chosen | self.data.taken) if c in self.data.courses)
        needed = max(0, math.ceil((self.data.total_credits - counted) / ELECTIVE_SLOT_CREDITS))
        loads = [sum(self.data.courses[c].credits for c in sem) for sem in placed]
        slots = [0] * len(placed)
        while needed > 0 and placed:
            index = min(range(len(loads)), key=lambda i: (loads[i], i))
            if loads[index] + ELECTIVE_SLOT_CREDITS > self.data.max_credits:
                break   # every semester is full; the timeline is too short for the electives
            slots[index] += 1
            loads[index] += ELECTIVE_SLOT_CREDITS
            needed -= 1
        return slots

    # ── Variants ─────────────────────────────────────────────────────────
    def build(self, strategy: str, avoid: set[int] = frozenset()) -> Variant:
        chosen, unmet = self.select(strategy, avoid)
        placed, unscheduled = self.schedule(chosen)
        label, description = STRATEGIES[strategy]
        return Variant(
            strategy=strategy, label=label, description=description,
            semesters=placed, elective_slots=self._elective_slots(placed, chosen),
            unscheduled=unscheduled, unmet=unmet, chosen=chosen,
        )

    def variants(self) -> list[Variant]:
        """Up to three plans, leaving out any that pick the same courses as one before it."""
        direct = self.build("direct")
        result = [direct]
        # Courses the direct plan picked where a requirement had a choice
        choice_picks = {
            c for r in self.data.requirements
            if self._pool_credits(r) > r.required_credits
            for c in direct.chosen & r.course_ids
        }
        for strategy, avoid in (("overlap", frozenset()), ("alternate", choice_picks)):
            variant = self.build(strategy, avoid)
            if all(variant.chosen != v.chosen for v in result):
                result.append(variant)
        return result

    def _pool_credits(self, req: Requirement) -> float:
        return sum(self.data.courses[c].credits for c in req.course_ids if c in self.data.courses)
