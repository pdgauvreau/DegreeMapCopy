from pydantic import BaseModel


class InstructorResponse(BaseModel):
    name: str                          # "Eric Heisler"
    last_taught: str                   # "Fall 2026"
    rating_checked: bool               # False if RMP couldn't be reached for them yet
    rmp_url: str | None                # their RMP page; None if RMP has none
    search_url: str                    # RMP search for their name at the U
    department: str | None
    avg_rating: float | None           # 1-5 overall quality
    avg_difficulty: float | None       # 1-5
    would_take_again: float | None     # percent
    num_ratings: int
