"""
Gen Ed Service Module

Business logic for general education and bachelor's degree requirements.
The requirement list itself is data (data/gen_ed.json); which courses satisfy
each one comes from courses.attributes.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import List

from app.repositories.course_repository import CourseRepository

GEN_ED_FILE = Path(__file__).resolve().parents[2] / "data" / "gen_ed.json"


@lru_cache(maxsize=1)
def load_gen_ed_requirements(path: Path = GEN_ED_FILE) -> tuple[dict, ...]:
    """The requirement definitions, in display order."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple(data["requirements"])


class GenEdService:
    def __init__(self, course_repository: CourseRepository, requirements: tuple[dict, ...] | None = None):
        self.course_repository = course_repository
        self.requirements = requirements if requirements is not None else load_gen_ed_requirements()

    def get_requirements(self) -> List[dict]:
        """
        Every gen-ed requirement with the courses that satisfy it. A course
        with several designations (e.g. DV and HF) appears under each.
        """
        courses = self.course_repository.getCoursesWithAttributes()
        return [
            {**req, "courses": [c for c in courses if req["code"] in (c.attributes or [])]}
            for req in self.requirements
        ]
