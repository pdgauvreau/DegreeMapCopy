from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID
from app.models.enums import Term

class PlanCreate(BaseModel):
    name: str
    # Optional degree timeline: create this many fall/spring semesters up front.
    semester_count: int | None = Field(default=None, ge=1, le=16)
    start_term: Term = Term.FALL
    start_year: int | None = Field(default=None, ge=2000, le=2100)
    # Optional suggested plan (plan_templates table) to fill the semesters from.
    template_id: int | None = None


class PlanResponse(BaseModel):
    id: int
    name: str
    user_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}

class RequirementCategoryProgressResponse(BaseModel):
    requirement_category_id: int
    required_credits: float
    completed_credits: float
    planned_credits: float
    unplanned_credits: float

class PlanTemplateResponse(BaseModel):
    id: int
    name: str                # e.g. "4.5-year plan, Track A"
    description: str         # who the track is for
    program: str             # the catalog Program.name it applies to
    program_code: str
    duration: str            # "4" or "4.5" (years)
    track: str
    total_credits: int
    semester_count: int
    course_count: int        # entries that place a course (set courses and choices)
    open_slot_count: int     # electives / gen-ed slots the student fills
    source: str              # department document and its date
