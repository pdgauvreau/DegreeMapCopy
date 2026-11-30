"""
Special Requirement Service Module

Honors Program and experiential learning requirements (capstone, community-
engaged learning, internships, study abroad credits). Like the gen eds, the
requirement list is data (data/special_requirements.json); the courses that
satisfy each one are found in the catalog by the group's rules, since the
catalog carries no designation for them.
"""

import json
from functools import lru_cache
from pathlib import Path

from sqlalchemy import and_, func, not_, or_, tuple_
from sqlmodel import Session, select

from app.models.schema import Course

SPECIAL_FILE = Path(__file__).resolve().parents[2] / "data" / "special_requirements.json"
ABROAD_CREDITS = "abroad_credits"


@lru_cache(maxsize=1)
def load_special_requirements(path: Path = SPECIAL_FILE) -> tuple[dict, ...]:
    """The requirement definitions, in display order."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple(data["requirements"])


def _parse_code(code: str) -> tuple[str, int]:
    """ "ME EN 4000" -> ("ME EN", 4000)"""
    department, number = code.rsplit(" ", 1)
    return department, int(number)


class SpecialRequirementService:
    def __init__(self, session: Session, requirements: tuple[dict, ...] | None = None):
        self.session = session
        self.requirements = requirements if requirements is not None else load_special_requirements()

    def _courses_for(self, req: dict) -> list[Course]:
        matches = []
        if req.get("departments"):
            matches.append(Course.department.in_(req["departments"]))
        for pattern in req.get("name_patterns", []):
            matches.append(func.lower(Course.name).contains(pattern.lower()))
        if req.get("codes"):
            matches.append(tuple_(Course.department, Course.course_number).in_([_parse_code(c) for c in req["codes"]]))
        if not matches:
            return []
        condition = or_(*matches)
        excluded = [func.lower(Course.name).contains(p.lower()) for p in req.get("exclude_name_patterns", [])]
        if excluded:
            condition = and_(condition, not_(or_(*excluded)))
        return list(self.session.exec(
            select(Course).where(condition).order_by(Course.department, Course.course_number)
        ).all())

    def get_requirements(self) -> list[dict]:
        """Every requirement with the courses that satisfy it (none for a credits-abroad rule)."""
        result = []
        for req in self.requirements:
            rule = req.get("rule", "courses")
            result.append({
                "code": req["code"], "name": req["name"], "group": req["group"],
                "required_credits": req["required_credits"], "description": req.get("description", ""),
                "rule": rule,
                "courses": [] if rule == ABROAD_CREDITS else self._courses_for(req),
            })
        return result
