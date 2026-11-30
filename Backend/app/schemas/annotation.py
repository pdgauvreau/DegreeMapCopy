from datetime import datetime
from pydantic import BaseModel, Field


class AnnotationResponse(BaseModel):
    id: int
    plan_id: int
    semester_id: int | None
    course_id: int | None
    author_name: str
    body: str
    created_at: datetime
    seen_by_student: bool
    resolved: bool

    model_config = {"from_attributes": True}


class AnnotationCreate(BaseModel):
    # Neither: the whole plan. A semester: that semester. Both: a course in it.
    semester_id: int | None = None
    course_id: int | None = None
    author_name: str = Field(min_length=1, max_length=80)
    body: str = Field(min_length=1, max_length=1000)


class AnnotationResolve(BaseModel):
    resolved: bool


class UnseenAnnotationCount(BaseModel):
    plan_id: int
    count: int
