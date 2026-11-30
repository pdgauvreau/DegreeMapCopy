import json

import httpx
import pytest

from app.services.rate_my_professors import (
    RateMyProfessorsClient,
    RateMyProfessorsError,
    best_match,
    split_name,
)


def node(first, last, ratings=10, **fields):
    return {"legacyId": hash((first, last)) % 10**6, "firstName": first, "lastName": last, "department": "Computer Science",
            "avgRating": 4.2, "avgDifficulty": 3.1, "wouldTakeAgainPercent": 80.0, "numRatings": ratings, **fields}


def client_answering(nodes=None, status=200, body=None):
    def handler(request):
        handler.sent = json.loads(request.content)
        if body is not None:
            return httpx.Response(status, text=body)
        return httpx.Response(status, json={"data": {"newSearch": {"teachers": {"edges": [{"node": n} for n in nodes]}}}})
    return RateMyProfessorsClient(httpx.Client(transport=httpx.MockTransport(handler))), handler


def test_split_name():
    assert split_name("Heisler, Eric") == ("Eric", "Heisler")
    assert split_name("Heisler, Eric A") == ("Eric", "Heisler")
    assert split_name("Eric Heisler") == ("Eric", "Heisler")
    # A nickname, then given names, before initials
    assert split_name("De St Germain, H. James 'Jim'") == ("Jim", "De St Germain")
    assert split_name("Eide, E. Nathan") == ("Nathan", "Eide")


def test_nicknames_and_middle_names_match():
    rmp = [node("John Davison", "De St Germain"), node("Jim", "De St.Germain")]
    assert best_match("De St Germain, H. James 'Jim'", rmp)["firstName"] == "Jim"
    assert best_match("De St Germain, John", rmp)["firstName"] == "John Davison"


def test_the_surname_must_match_exactly():
    # RMP's search also returns other Erics
    assert best_match("Heisler, Eric", [node("Eric", "Hutton"), node("Eric", "Heisler")])["lastName"] == "Heisler"
    assert best_match("Heisler, Eric", [node("Eric", "Hutton")]) is None


def test_short_first_names_match():
    assert best_match("Johnson, Daniel", [node("Dan", "Johnson")]) is not None
    assert best_match("Johnson, Daniel", [node("David", "Johnson")]) is None


def test_accents_and_punctuation_are_ignored():
    assert best_match("Nunez-Smith, Jose", [node("José", "Núñez Smith")]) is not None


def test_among_several_matches_the_most_rated_wins():
    match = best_match("Lee, Kim", [node("Kim", "Lee", ratings=2, legacyId=1), node("Kim", "Lee", ratings=40, legacyId=2)])
    assert match["legacyId"] == 2


def test_find_searches_the_u_and_reads_the_rating():
    client, handler = client_answering([node("Eric", "Heisler", legacyId=2925438, wouldTakeAgainPercent=45.3333)])
    professor = client.find("Heisler, Eric")
    assert handler.sent["variables"] == {"text": "Eric Heisler", "schoolID": "U2Nob29sLTE2MDY="}
    assert professor.rmp_id == 2925438
    assert (professor.avg_rating, professor.would_take_again, professor.num_ratings) == (4.2, 45.3, 10)


def test_unrated_professors_have_no_averages():
    client, _ = client_answering([node("Eric", "Heisler", ratings=0, avgRating=0, avgDifficulty=0, wouldTakeAgainPercent=-1)])
    professor = client.find("Heisler, Eric")
    assert (professor.avg_rating, professor.avg_difficulty, professor.would_take_again) == (None, None, None)


def test_no_match_is_none():
    client, _ = client_answering([])
    assert client.find("Heisler, Eric") is None


@pytest.mark.parametrize("status, body", [(500, "oops"), (200, "<html>not json</html>"), (200, '{"data": null}')])
def test_failures_raise_one_error(status, body):
    client, _ = client_answering(status=status, body=body)
    with pytest.raises(RateMyProfessorsError):
        client.find("Heisler, Eric")
