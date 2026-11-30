from pydantic import BaseModel, Field


class CourseWorkloadResponse(BaseModel):
    course_id: int
    difficulty: float                  # 1-5: students' average, or an estimate from the course level
    hours_per_week: float | None       # students' average, if any gave one
    rating_count: int
    estimated: bool                    # True when no student has rated it yet
    my_difficulty: int | None          # the signed-in student's own rating
    my_hours_per_week: int | None


class CourseRatingRequest(BaseModel):
    difficulty: int = Field(ge=1, le=5)
    hours_per_week: int | None = Field(default=None, ge=0, le=60)
