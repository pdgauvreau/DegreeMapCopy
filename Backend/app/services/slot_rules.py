"""
Slot rules module

Decides which courses can fill an open slot in a plan -- "Gen Ed (DV)",
"CS Elective", "Free Elective, if needed" -- from the slot's label, which is
printed as-is from the department's suggested plans. Kept apart from the
stored slots, so a rule can improve (say, once the SD elective list is in
the database) without touching any plan.
"""

import re
from dataclasses import dataclass
from typing import Optional

from app.services.gen_ed_service import load_gen_ed_requirements

# The gen-ed exploration areas: what a plain "Gen Ed" slot means in the
# suggested plans (fine arts, humanities, social/behavioral, physical and life science)
EXPLORATION_CODES = ("FF", "HF", "BF", "PS", "LS")

# Elective slots whose course list is a program's requirement category, by the
# labels the suggested plans print (see data/programs.json for the categories)
CATEGORY_SLOTS = {
    "cs elective": "CS Electives",
    "math/science elective": "Math/Science Elective",
    "sd elective": "SD Electives",
    "des/mgt/ent elective": "Design/Management/Entrepreneurship",
    "data domain": "Data Domain Electives",
    "data domain elective": "Data Domain Electives",
    "data analysis": "Data Analysis Breadth Electives",
    "data analysis elective": "Data Analysis Breadth Electives",
    "data analysis breadth elective": "Data Analysis Breadth Electives",
}

_GEN_ED_LABEL = re.compile(r"^gen ed(?:\s*\((?P<inner>[^)]*)\))?$")


@dataclass(frozen=True)
class SlotRule:
    """
    gen_ed_codes: courses with any of these designations qualify
    min_course_number: and only at this level or higher, e.g. 3000
    category: or, courses in the plan's program requirement category of this name
    description: what qualifies, for the student
    """
    gen_ed_codes: tuple[str, ...] = ()
    min_course_number: Optional[int] = None
    category: Optional[str] = None
    description: str = ""


def slot_rule(label: str) -> SlotRule:
    """The rule for a slot, from its label, e.g. "Gen Ed (IR, 3000+)"."""
    text = " ".join(label.split())
    low = text.lower()

    gen_ed = _GEN_ED_LABEL.match(low)
    if gen_ed:
        tokens = [t.strip().upper() for t in (gen_ed["inner"] or "").split(",") if t.strip()]
        known = {req["code"] for req in load_gen_ed_requirements()}
        codes = tuple(t for t in tokens if t in known)
        min_number = 3000 if "3000+" in tokens else None
        if codes:
            description = f"Courses with the {', '.join(codes)} designation"
        else:
            codes = EXPLORATION_CODES
            description = ("Gen-ed exploration courses: fine arts, humanities, "
                           "social/behavioral, physical or life science")
        if min_number:
            description += f", {min_number}-level or higher"
        return SlotRule(gen_ed_codes=codes, min_course_number=min_number, description=description)

    if low.startswith("american institutions"):
        return SlotRule(gen_ed_codes=("AI",), description="Courses that satisfy American Institutions (AI)")

    if low in CATEGORY_SLOTS:
        category = CATEGORY_SLOTS[low]
        return SlotRule(category=category, description=f"Courses on your program's {category} list")

    if low.startswith("free elective"):
        return SlotRule(description="Any course counts. Search the catalog for one.")

    return SlotRule(description=f"There's no approved {text} list in DegreeMap yet. Search the catalog for a course.")
