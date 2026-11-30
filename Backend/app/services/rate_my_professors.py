"""
Rate My Professors client

RMP has no public API; this asks the GraphQL endpoint its own site uses. It
can change without notice, so every failure comes back as RateMyProfessorsError
for callers to treat as "ratings unavailable" rather than a broken page.
"""

import re
import unicodedata
from dataclasses import dataclass

import httpx

GRAPHQL_URL = "https://www.ratemyprofessors.com/graphql"
# The site's own requests send these credentials; they aren't a secret
AUTH_HEADER = "Basic dGVzdDp0ZXN0"
# The University of Utah (legacy id 1606)
UTAH_SCHOOL_ID = "U2Nob29sLTE2MDY="
# RMP answers 403 to httpx's default User-Agent; say who's asking instead
USER_AGENT = "DegreeMap/0.1 (University of Utah capstone project)"

SEARCH_QUERY = """
query($text: String!, $schoolID: ID!) {
  newSearch {
    teachers(query: {text: $text, schoolID: $schoolID}, first: 10) {
      edges { node {
        legacyId firstName lastName department
        avgRating avgDifficulty wouldTakeAgainPercent numRatings
      } }
    }
  }
}
"""


class RateMyProfessorsError(Exception):
    """RMP couldn't be reached or answered with something unexpected."""


@dataclass
class Professor:
    rmp_id: int
    department: str | None
    avg_rating: float | None
    avg_difficulty: float | None
    would_take_again: float | None
    num_ratings: int


def given_names(schedule_name: str) -> list[str]:
    """The names a professor might go by, most likely first.

    "De St Germain, H. James 'Jim'" -> ["Jim", "James"]: a quoted nickname,
    then the given names that aren't initials.
    """
    last, _, given = schedule_name.partition(",")
    if not given:
        # No comma: "Eric Heisler"
        given = " ".join(schedule_name.split()[:-1])
    nicknames = re.findall(r"['\"]([^'\"]+)['\"]", given)
    words = re.sub(r"['\"][^'\"]+['\"]", " ", given).split()
    names = [w for w in words if len(w.rstrip(".")) > 1]
    return nicknames + names or words


def split_name(schedule_name: str) -> tuple[str, str]:
    """ "Heisler, Eric A" -> ("Eric", "Heisler"): the likeliest given name, then surname."""
    last, _, given = schedule_name.partition(",")
    if not given:
        last = (schedule_name.split() or [""])[-1]
    names = given_names(schedule_name)
    return (names[0] if names else ""), last.strip()


def _fold(text: str) -> str:
    """Lowercase without accents or punctuation, so "Núñez-Smith" matches "Nunez Smith"."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(c for c in plain.lower() if c.isalnum())


def best_match(schedule_name: str, nodes: list[dict]) -> dict | None:
    """The search result that is this instructor, or None.

    RMP's search is fuzzy (a search for "Eric Heisler" also returns other
    Erics), so the surname must match exactly, and one of their given names
    must match or one start the other ("Dan" for "Daniel"). Among several, the
    one with the most ratings.
    """
    last = _fold(split_name(schedule_name)[1])
    firsts = [_fold(name) for name in given_names(schedule_name)]
    if not last:
        return None
    matches = []
    for node in nodes:
        their_first, their_last = _fold(node.get("firstName") or ""), _fold(node.get("lastName") or "")
        if their_last != last:
            continue
        if firsts and their_first and not any(their_first.startswith(f) or f.startswith(their_first) for f in firsts):
            continue
        matches.append(node)
    return max(matches, key=lambda n: n.get("numRatings") or 0, default=None)


def _to_professor(node: dict) -> Professor:
    count = node.get("numRatings") or 0
    take_again = node.get("wouldTakeAgainPercent")
    return Professor(
        rmp_id=node["legacyId"],
        department=node.get("department"),
        # RMP reports 0 for a professor nobody has rated, and -1 when no rater answered "would take again"
        avg_rating=node.get("avgRating") if count else None,
        avg_difficulty=node.get("avgDifficulty") if count else None,
        would_take_again=round(take_again, 1) if take_again is not None and take_again >= 0 else None,
        num_ratings=count,
    )


class RateMyProfessorsClient:
    def __init__(self, http: httpx.Client | None = None, school_id: str = UTAH_SCHOOL_ID):
        self.http = http or httpx.Client(timeout=8.0)
        self.school_id = school_id

    def find(self, schedule_name: str) -> Professor | None:
        """The instructor's RMP profile at the U, or None if they have none."""
        first, last = split_name(schedule_name)
        try:
            response = self.http.post(
                GRAPHQL_URL,
                json={"query": SEARCH_QUERY, "variables": {"text": f"{first} {last}".strip(), "schoolID": self.school_id}},
                headers={"Authorization": AUTH_HEADER, "User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            edges = response.json()["data"]["newSearch"]["teachers"]["edges"]
            nodes = [edge["node"] for edge in edges]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise RateMyProfessorsError(str(exc)) from exc
        match = best_match(schedule_name, nodes)
        return _to_professor(match) if match else None
