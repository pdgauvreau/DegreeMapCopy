import pytest
from app.models.enums import Term
from app.services.term_offering import is_offered


@pytest.mark.parametrize("text, term, year, expected", [
    ("Fall and Spring", Term.FALL, 2026, True),
    ("Fall and Spring", Term.SUMMER, 2026, False),
    ("Spring", Term.FALL, 2026, False),
    ("Spring and Summer", Term.SUMMER, 2027, True),
    ("All Terms", Term.SUMMER, 2026, True),
    ("Fall Even Year", Term.FALL, 2026, True),
    ("Fall Even Year", Term.FALL, 2027, False),
    ("Spring Odd Year", Term.SPRING, 2027, True),
    ("Spring Odd Year", Term.SPRING, 2028, False),
    ("Spring Odd Year", Term.FALL, 2027, False),
    ("  fall   AND spring ", Term.SPRING, 2026, True),   # spacing and case don't matter
])
def test_is_offered(text, term, year, expected):
    assert is_offered(text, term, year) is expected


@pytest.mark.parametrize("text, term", [
    (None, Term.FALL),
    ("", Term.FALL),
    ("-", Term.FALL),                    # not stated in the catalog
    ("By arrangement", Term.FALL),       # a phrase it doesn't know
    ("Spring", Term.UNSURE),             # semester with no term yet
])
def test_is_offered_unknown(text, term):
    assert is_offered(text, term, 2026) is None
