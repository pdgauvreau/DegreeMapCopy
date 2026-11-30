"""
Term offering module

Reads the catalog's "Semesters Typically Offered" text (stored in
courses.terms_offered) and decides whether a course is usually offered in a
given term and year. The catalog uses a small set of phrases:

    "Fall", "Spring", "Summer", "Fall and Spring", "Spring and Summer", ...
    "All Terms"
    "Fall Even Year", "Spring Odd Year", ...   (calendar year of that term)
    "-"                                        (not stated)
"""

import re
from typing import Optional

from app.models.enums import Term

_PATTERN = re.compile(
    r"^(?P<terms>(?:fall|spring|summer)(?: and (?:fall|spring|summer))*)(?: (?P<parity>odd|even) year)?$"
)


def is_offered(terms_offered: Optional[str], term: Term, year: int) -> Optional[bool]:
    """
    Whether a course is typically offered in the given semester.

    Args:
        terms_offered: The catalog text, e.g. "Fall and Spring". None or "-" if not stated.
        term: The semester's term.
        year: The semester's calendar year.

    Returns:
        True or False, or None when it can't be told (offering not stated,
        a phrase this doesn't recognize, or a semester whose term is unsure).
    """
    if term == Term.UNSURE or not terms_offered:
        return None
    text = " ".join(terms_offered.lower().split())
    if text == "all terms":
        return True

    match = _PATTERN.match(text)
    if match is None:
        return None
    if term.value not in match["terms"].split(" and "):
        return False
    parity = match["parity"]
    return parity is None or (year % 2 == 0) == (parity == "even")
