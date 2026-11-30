from pydantic import BaseModel, Field
from app.models.enums import Term, SemesterKind

class SemesterCreate(BaseModel):
    plan_id: int
    title: str
    term: Term
    year: int
    is_full_time: bool = True
    kind: SemesterKind = SemesterKind.REGULAR
    note: str | None = Field(default=None, max_length=120)

class SemesterUpdate(BaseModel):
    id: int
    plan_id: int
    title: str
    term: Term
    year: int
    is_full_time: bool = True

class SemesterResponse(BaseModel):
    id: int
    plan_id: int
    title: str | None
    term: Term
    year: int
    is_full_time: bool
    kind: SemesterKind = SemesterKind.REGULAR
    note: str | None = None

class SlotResponse(BaseModel):
    """An open spot in a semester for the student to fill, e.g. "Gen Ed (DV)"."""
    model_config = {"from_attributes": True}

    id: int
    semester_id: int
    label: str
    credits: float
    sort_order: int
    is_optional: bool
    is_placeholder: bool = False

class SemesterWithCoursesResponse(BaseModel):
    id: int
    plan_id: int
    title: str | None
    term: Term
    year: int
    is_full_time: bool
    kind: SemesterKind = SemesterKind.REGULAR
    note: str | None = None
    courses: list[int]
    # Study abroad courses whose equivalency is approved
    approved_courses: list[int] = []
    slots: list[SlotResponse] = []

class SemesterUpdateBody(BaseModel):
    plan_id: int
    title: str | None
    term: Term
    year: int
    is_full_time: bool = True

class SemesterFullTimeUpdate(BaseModel):
    is_full_time: bool


class SemesterKindUpdate(BaseModel):
    """Make a semester regular, study abroad or a gap, with an optional note
    (e.g. "Utah Asia Campus, Korea")."""
    kind: SemesterKind
    note: str | None = Field(default=None, max_length=120)


class AbroadApprovalUpdate(BaseModel):
    approved: bool


class PlaceholderCreate(BaseModel):
    """Credits a student expects to earn abroad, not matched to a U course yet."""
    label: str = Field(min_length=1, max_length=80)
    credits: float = Field(gt=0, le=30)


class PrereqIssueResponse(BaseModel):
    """A planned course whose prerequisites aren't satisfied by the plan."""
    semester_id: int
    course_id: int
    missing: list[str]


class TermWarningResponse(BaseModel):
    """A planned course placed in a term it usually isn't offered."""
    semester_id: int
    course_id: int
    terms_offered: str
