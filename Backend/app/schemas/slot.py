"""
Slot Schema module

Response models for open slots in a plan and the courses that can fill them.
"""

from typing import List
from pydantic import BaseModel

from app.schemas.course import CourseResponse
from app.schemas.semester import SlotResponse


class SlotOptionsResponse(BaseModel):
    """What can fill a slot: the courses that qualify, and a sentence saying why (output)"""

    slot: SlotResponse
    description: str
    courses: List[CourseResponse] = []
