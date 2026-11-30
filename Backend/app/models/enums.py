from enum import Enum

class ProgramType(str, Enum):
    """Enum for program types."""
    MAJOR = "major"
    MINOR = "minor"
    EMPHASIS = "emphasis"

class Term(str, Enum):
    FALL = "fall"
    SPRING = "spring"
    SUMMER = "summer"
    UNSURE = "unsure"

class SemesterKind(str, Enum):
    """What a semester is: classes at the U, study abroad, or a gap (no classes:
    an internship, co-op, leave). Stored as its value, e.g. "gap"."""
    REGULAR = "regular"
    ABROAD = "abroad"
    GAP = "gap"

TERM_ORDER = {
    Term.SPRING: 0,
    Term.SUMMER: 1,
    Term.FALL: 2,
    Term.UNSURE: 3,
}