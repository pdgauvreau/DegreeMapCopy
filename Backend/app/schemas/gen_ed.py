"""
Gen Ed Schema module

Response models for general education and bachelor's degree requirements.
"""

from typing import List, Literal
from pydantic import BaseModel

from app.schemas.course import CourseResponse


class GenEdRequirementResponse(BaseModel):
    """One gen-ed or bachelor's requirement and the courses that satisfy it (output)"""

    code: str
    name: str
    group: Literal["general_education", "bachelors"]
    required_credits: float
    courses: List[CourseResponse] = []


class SpecialRequirementResponse(BaseModel):
    """One Honors or experiential learning requirement (output). A "courses" rule
    lists the courses that satisfy it; "abroad_credits" counts the credits planned
    in study abroad semesters instead."""

    code: str
    name: str
    group: Literal["honors", "experiential"]
    required_credits: float
    description: str = ""
    rule: Literal["courses", "abroad_credits"] = "courses"
    courses: List[CourseResponse] = []
