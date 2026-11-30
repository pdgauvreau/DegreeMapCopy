"""
Read instructors from the U's class schedule (class-schedule.app.utah.edu).

Each subject's class list for a term is one page of sections, e.g.
https://class-schedule.app.utah.edu/main/1268/class_list.html?subject=CS
Every section is a "class-info" card naming its course and, once one is
assigned, its instructor(s). Sections with no instructor yet are skipped.
"""

import html
import re
import time
from collections.abc import Callable
from datetime import date

import httpx

CLASS_LIST_URL = "https://class-schedule.app.utah.edu/main/{term}/class_list.html?subject={subject}"

# The schedule answers a burst of requests with 429 Too Many Requests (four
# parallel fetches tripped it within a few dozen pages, Nov 2026). Pages are
# fetched one at a time, a little apart, and a 429 or 503 waits and retries.
REQUEST_GAP = 0.5        # seconds between pages
RETRY_WAITS = (5, 15, 30, 60, 120)   # seconds before each retry, unless Retry-After says otherwise
_RETRY_STATUSES = {429, 503}

_CARD = re.compile(r'<div class="class-info')
_COURSE = re.compile(r'sections\.html\?subj=([A-Z]+)&amp;catno=(\d+)')
_INSTRUCTOR_ITEM = re.compile(r"Instructor:(.*?)</li>", re.S)
_LINK_TEXT = re.compile(r"<a[^>]*>([^<]+)</a>")

# Term codes end in the month the term starts: 4 Spring (Jan), 6 Summer (May), 8 Fall (Aug)
_TERM_START_MONTH = {4: 1, 6: 5, 8: 8}


def parse_class_list(page: str) -> set[tuple[str, int, str]]:
    """(department, course number, instructor) for every section on a class list page."""
    found = set()
    for card in _CARD.split(page)[1:]:
        course = _COURSE.search(card)
        item = _INSTRUCTOR_ITEM.search(card)
        if not course or not item:
            continue
        for name in _LINK_TEXT.findall(item.group(1)):
            name = " ".join(html.unescape(name).split())
            if name and name.lower() not in {"staff", "tba"}:
                found.add((course.group(1), int(course.group(2)), name))
    return found


def fetch_class_list(
    http: httpx.Client,
    term: int,
    subject: str,
    sleep: Callable[[float], None] = time.sleep,
) -> set[tuple[str, int, str]]:
    """A subject's sections for a term, or none if it isn't offered then.
    Waits and retries while the schedule is rate limiting or dropping
    connections (it does both under load); raises once the retries run out."""
    url = CLASS_LIST_URL.format(term=term, subject=subject)
    for wait in (*RETRY_WAITS, None):
        try:
            response = http.get(url)
        except httpx.TransportError:   # connection reset, timeout
            if wait is None:
                raise
            print(f"    {subject} {term}: connection dropped, retrying in {wait}s", flush=True)
            sleep(wait)
            continue
        if response.status_code not in _RETRY_STATUSES or wait is None:
            break
        delay = _retry_after(response) or wait
        print(f"    {subject} {term}: HTTP {response.status_code}, retrying in {delay:g}s", flush=True)
        sleep(delay)
    if response.status_code == 404:
        return set()   # not offered that term
    response.raise_for_status()
    return parse_class_list(response.text)


def _retry_after(response: httpx.Response) -> float | None:
    """The server's Retry-After in seconds (at most 5 minutes), when it sends one as a number."""
    try:
        return min(300.0, max(0.0, float(response.headers["Retry-After"])))
    except (KeyError, ValueError):
        return None


def term_code(year: int, digit: int) -> int:
    """Fall 2026 -> 1268: 1, the year's last two digits, then 4/6/8."""
    return 1000 + (year % 100) * 10 + digit


def recent_terms(today: date) -> list[int]:
    """Terms that started in the past year or start in the next six months (whose schedules are out)."""
    now = today.year * 12 + today.month - 1   # months since year 0
    terms = []
    for year in (today.year - 1, today.year, today.year + 1):
        for digit, month in sorted(_TERM_START_MONTH.items()):
            start = year * 12 + month - 1
            if now - 12 < start <= now + 6:
                terms.append(term_code(year, digit))
    return terms
