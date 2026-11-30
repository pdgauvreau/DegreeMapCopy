from datetime import date

import httpx
import pytest

from class_schedule import RETRY_WAITS, fetch_class_list, parse_class_list, recent_terms, term_code


def card(course: str, instructors: list[str] | None) -> str:
    """One section card, shaped like the schedule's own markup."""
    subject, number = course.split()
    item = ""
    if instructors is not None:
        links = "".join(f'<a target="_blank" href="https://profiles.faculty.utah.edu/u0000000">{n}</a>' for n in instructors)
        item = f'<li class="col-sm-auto">Instructor:\n<span>\n{links}\n</span>\n</li>'
    return f"""
    <div class="class-info card mt-3" id="4033">
      <h3><a href="sections.html?subj={subject}&amp;catno={number}">{course}</a> - <span>001</span></h3>
      <ul class="row breadcrumb-list list-unstyled">
        <li class="col-sm-auto">Class Number: <a id="4033"></a></li>
        {item}
        <li class="col-sm-auto">Component: <span>Lecture</span></li>
      </ul>
    </div>"""


def test_reads_each_sections_course_and_instructor():
    page = "<html>" + card("CS 1400", ["Heisler, Eric"]) + card("CS 2420", ["Smith, Jane"]) + "</html>"
    assert parse_class_list(page) == {("CS", 1400, "Heisler, Eric"), ("CS", 2420, "Smith, Jane")}


def test_sections_of_one_course_collapse_to_its_instructors():
    page = card("CS 1400", ["Heisler, Eric"]) * 3 + card("CS 1400", ["Smith, Jane"])
    assert parse_class_list(page) == {("CS", 1400, "Heisler, Eric"), ("CS", 1400, "Smith, Jane")}


def test_team_taught_sections_list_every_instructor():
    assert parse_class_list(card("BIOL 1610", ["Ng, Al", "Ortiz, Bea"])) == {
        ("BIOL", 1610, "Ng, Al"), ("BIOL", 1610, "Ortiz, Bea")}


def test_sections_without_an_instructor_are_skipped():
    assert parse_class_list(card("WRTG 2010", None) + card("WRTG 2010", ["Staff"])) == set()


def test_names_are_unescaped_and_tidied():
    assert parse_class_list(card("MATH 1210", ["O&#39;Brien,  Pat"])) == {("MATH", 1210, "O'Brien, Pat")}


def test_term_codes():
    assert term_code(2026, 8) == 1268
    assert term_code(2027, 4) == 1274


def test_recent_terms_cover_the_past_year_and_the_next_term():
    # Nov 2026: Spring/Summer/Fall 2026 have run; Spring and Summer 2027 schedules may be out
    assert recent_terms(date(2026, 11, 8)) == [1264, 1266, 1268, 1274, 1276]


def schedule(*responses: httpx.Response) -> tuple[httpx.Client, list[str]]:
    """A client whose requests get these responses in order; also returns the URLs asked for."""
    asked, queue = [], list(responses)

    def handle(request: httpx.Request) -> httpx.Response:
        asked.append(str(request.url))
        return queue.pop(0)

    return httpx.Client(transport=httpx.MockTransport(handle)), asked


def test_fetch_reads_the_subjects_page_for_that_term():
    http, asked = schedule(httpx.Response(200, text=card("CS 1400", ["Heisler, Eric"])))
    assert fetch_class_list(http, 1268, "CS", sleep=lambda s: None) == {("CS", 1400, "Heisler, Eric")}
    assert asked == ["https://class-schedule.app.utah.edu/main/1268/class_list.html?subject=CS"]


def test_fetch_treats_a_missing_page_as_not_offered():
    http, _ = schedule(httpx.Response(404))
    assert fetch_class_list(http, 1268, "CS", sleep=lambda s: None) == set()


def test_fetch_waits_and_retries_when_rate_limited():
    waits = []
    http, asked = schedule(
        httpx.Response(429),
        httpx.Response(503),
        httpx.Response(200, text=card("CS 1400", ["Heisler, Eric"])),
    )
    assert fetch_class_list(http, 1268, "CS", sleep=waits.append) == {("CS", 1400, "Heisler, Eric")}
    assert len(asked) == 3
    assert waits == list(RETRY_WAITS[:2])


def test_fetch_honors_retry_after():
    waits = []
    http, _ = schedule(httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(404))
    fetch_class_list(http, 1268, "CS", sleep=waits.append)
    assert waits == [7.0]


def test_fetch_gives_up_after_the_last_retry():
    waits = []
    http, asked = schedule(*[httpx.Response(429)] * (len(RETRY_WAITS) + 1))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_class_list(http, 1268, "CS", sleep=waits.append)
    assert len(asked) == len(RETRY_WAITS) + 1
    assert waits == list(RETRY_WAITS)


def test_fetch_does_not_retry_other_errors():
    http, asked = schedule(httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_class_list(http, 1268, "CS", sleep=lambda s: None)
    assert len(asked) == 1


def test_fetch_retries_a_dropped_connection():
    waits, calls = [], []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ReadError("connection reset", request=request)
        return httpx.Response(200, text=card("CS 1400", ["Heisler, Eric"]))

    http = httpx.Client(transport=httpx.MockTransport(handle))
    assert fetch_class_list(http, 1268, "CS", sleep=waits.append) == {("CS", 1400, "Heisler, Eric")}
    assert waits == [RETRY_WAITS[0]]


def test_fetch_raises_when_the_connection_keeps_dropping():
    def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadError("connection reset", request=request)

    http = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(httpx.ReadError):
        fetch_class_list(http, 1268, "CS", sleep=lambda s: None)
