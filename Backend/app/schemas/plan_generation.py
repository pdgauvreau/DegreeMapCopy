from pydantic import BaseModel, Field
from app.models.enums import Term


class GeneratePlanRequest(BaseModel):
    # The timeline: fall/spring semesters from the start through graduation
    start_term: Term = Term.FALL
    start_year: int = Field(ge=2000, le=2100)
    end_term: Term = Term.SPRING
    end_year: int = Field(ge=2000, le=2100)
    max_credits: float = Field(default=16, ge=6, le=21)


class GeneratedCourse(BaseModel):
    id: int
    code: str
    name: str
    credits: float


class GeneratedSemester(BaseModel):
    term: Term
    year: int
    title: str | None = None
    courses: list[GeneratedCourse]
    elective_slots: int = 0       # 3-credit "Free Elective" open slots
    credits: float


class PlanVariantResponse(BaseModel):
    strategy: str                 # "direct" | "overlap" | "alternate"
    label: str
    description: str
    semesters: list[GeneratedSemester]
    unscheduled: list[GeneratedCourse]    # chosen, but didn't fit the timeline
    unmet: list[str]                      # requirement groups the catalog can't fill
    total_credits: float
    heaviest_semester: float


class GeneratePlanResponse(BaseModel):
    # Semesters before the timeline (kept from the plan) and completed courses
    # in no semester before it, carried into every variant unchanged
    prior: list[GeneratedSemester]
    variants: list[PlanVariantResponse]


class ApplySemester(BaseModel):
    term: Term
    year: int
    title: str | None = None
    course_ids: list[int]
    elective_slots: int = Field(default=0, ge=0, le=8)


class ApplyGeneratedPlanRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    semesters: list[ApplySemester] = Field(min_length=1, max_length=24)
