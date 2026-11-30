"""
Instructor Service Module

Who has recently taught a course (from the U's class schedule, loaded by
seed_instructors.py) and each one's Rate My Professors rating. Ratings are
cached in professor_ratings and looked up again after a week; when RMP can't
be reached, the cached rating (or none) is shown instead of failing.
"""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from urllib.parse import quote

from sqlmodel import Session, select

from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import Course, CourseInstructor, ProfessorRating
from app.services.rate_my_professors import RateMyProfessorsClient, RateMyProfessorsError

CACHE_FOR = timedelta(days=7)
# At most this many RMP lookups per request, so a course with many sections stays quick
MAX_LOOKUPS = 12
TERM_NAMES = {4: "Spring", 6: "Summer", 8: "Fall"}
RMP_SCHOOL_LEGACY_ID = 1606


def term_label(term_code: int) -> str:
    """The U's term code as a name: 1268 -> "Fall 2026" (1, the year's last two digits, then 4/6/8)."""
    year = 2000 + (term_code // 10) % 100
    return f"{TERM_NAMES.get(term_code % 10, 'Term')} {year}"


def display_name(schedule_name: str) -> str:
    """ "Heisler, Eric" -> "Eric Heisler"; a quoted nickname is the name they go by."""
    last, _, first = schedule_name.partition(",")
    if not first:
        return schedule_name.strip()
    nickname = re.search(r"['\"]([^'\"]+)['\"]", first)
    return f"{nickname.group(1) if nickname else first.strip()} {last.strip()}"


class InstructorService:
    def __init__(self, session: Session, client: RateMyProfessorsClient | None = None):
        self.session = session
        self.client = client or RateMyProfessorsClient()

    def get_instructors(self, course_id: int) -> list[dict]:
        """The course's recent instructors, latest term first, with their RMP ratings."""
        if self.session.get(Course, course_id) is None:
            raise EntityNotFoundException("Course", course_id)
        instructors = self.session.exec(
            select(CourseInstructor)
            .where(CourseInstructor.course_id == course_id)
            .order_by(CourseInstructor.term_code.desc(), CourseInstructor.name)
        ).all()
        ratings = self._ratings([i.name for i in instructors])

        result = []
        for instructor in instructors:
            rating = ratings.get(instructor.name)
            name = display_name(instructor.name)
            found = rating is not None and rating.rmp_id is not None
            result.append({
                "name": name,
                "last_taught": term_label(instructor.term_code),
                # False when RMP hasn't answered for them yet (it was down)
                "rating_checked": rating is not None,
                "rmp_url": f"https://www.ratemyprofessors.com/professor/{rating.rmp_id}" if found else None,
                "search_url": f"https://www.ratemyprofessors.com/search/professors/{RMP_SCHOOL_LEGACY_ID}?q={quote(name)}",
                "department": rating.department if found else None,
                "avg_rating": rating.avg_rating if found else None,
                "avg_difficulty": rating.avg_difficulty if found else None,
                "would_take_again": rating.would_take_again if found else None,
                "num_ratings": rating.num_ratings if found else 0,
            })
        return result

    def _ratings(self, names: list[str]) -> dict[str, ProfessorRating]:
        """Cached ratings for these names, looking up any that are missing or over a week old."""
        if not names:
            return {}
        cached = {
            r.name: r
            for r in self.session.exec(select(ProfessorRating).where(ProfessorRating.name.in_(names))).all()
        }
        cutoff = datetime.now() - CACHE_FOR
        stale = [n for n in dict.fromkeys(names) if n not in cached or cached[n].fetched_at < cutoff][:MAX_LOOKUPS]
        if not stale:
            return cached

        def look_up(name):
            try:
                return name, self.client.find(name), True
            except RateMyProfessorsError:
                return name, None, False

        with ThreadPoolExecutor(max_workers=min(6, len(stale))) as pool:
            lookups = list(pool.map(look_up, stale))

        for name, professor, answered in lookups:
            if not answered:
                continue   # keep whatever was cached; try again next time
            row = cached.get(name) or ProfessorRating(name=name)
            row.rmp_id = professor.rmp_id if professor else None
            row.department = professor.department if professor else None
            row.avg_rating = professor.avg_rating if professor else None
            row.avg_difficulty = professor.avg_difficulty if professor else None
            row.would_take_again = professor.would_take_again if professor else None
            row.num_ratings = professor.num_ratings if professor else 0
            row.fetched_at = datetime.now()
            self.session.add(row)
            cached[name] = row
        self.session.commit()
        return cached
