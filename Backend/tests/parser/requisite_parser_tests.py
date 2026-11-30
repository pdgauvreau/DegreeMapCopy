"""
Tests for the prerequisite text parser.

Every string in here is real text copied out of the U of U catalog export, not
something invented to make the parser look good. When the parser breaks on a new
catalog row, add that row here first, then fix the parser.
"""

import pytest

from requisite_parser import (
    configure_departments,
    describe,
    parse_requisites,
    split_prereq_coreq,
)


@pytest.fixture(autouse=True)
def _departments():
    configure_departments({"CS", "MATH", "ECE", "DS", "ME EN", "CH EN", "PHYS"})


def groups_of(raw: str):
    """[(dept, number), ...] per group, in order."""
    pre, _ = split_prereq_coreq(raw)
    return [sorted(g.members) for g in parse_requisites(pre).groups]


# ── the bug that started this: connector words read as departments ───────────

def test_or_is_never_a_department():
    raw = "Prerequisites: 'C' or better in MATH 1050 OR 1060 OR 1080 OR 1210"
    members = groups_of(raw)[0]
    assert all(dept == "MATH" for dept, _ in members)
    assert ("OR", 1060) not in members


def test_department_carries_over_to_bare_numbers():
    raw = "Prerequisites: 'C-' or better in CS 3505 AND 3810"
    assert groups_of(raw) == [[("CS", 3505)], [("CS", 3810)]]


def test_and_is_never_a_department():
    raw = "Prerequisites: 'C-' or better in (CS1400 AND1410)"
    assert groups_of(raw) == [[("CS", 1400)], [("CS", 1410)]]


# ── AND / OR structure ────────────────────────────────────────────────────────

def test_plain_and_chain_makes_one_group_each():
    raw = "Prerequisites: CS 3500 AND CS 2420 AND MATH 1210"
    assert groups_of(raw) == [[("CS", 3500)], [("CS", 2420)], [("MATH", 1210)]]


def test_plain_or_list_makes_one_group():
    raw = "Prerequisites: 'C-' or better in CS 3505 AND (CS 3550 OR CS 4530 OR CS 5530)"
    assert groups_of(raw) == [
        [("CS", 3505)],
        [("CS", 3550), ("CS", 4530), ("CS", 5530)],
    ]


def test_nested_and_inside_or_distributes():
    """
    (CS 1400 AND CS 1410) OR CS 1420

    means: take the two-course sequence, or take the accelerated single course.
    As AND-of-ORs that is (1400 OR 1420) AND (1410 OR 1420) -- which is why
    CS 1420 appears twice. Taking CS 1420 alone satisfies both groups.
    """
    raw = "Prerequisites: 'C-' or better in ((CS 1400 AND CS 1410) OR CS 1420)"
    assert groups_of(raw) == [
        [("CS", 1400), ("CS", 1420)],
        [("CS", 1410), ("CS", 1420)],
    ]


def test_slash_separated_list_is_an_or_list():
    raw = 'Prerequisites: "C" or better in any of (MATH 1210/1215/1250/1310)'
    assert groups_of(raw) == [
        [("MATH", 1210), ("MATH", 1215), ("MATH", 1250), ("MATH", 1310)]
    ]


def test_ampersand_means_and():
    raw = "Prerequisites: 'C-' or better in CS3505 & CS4400"
    assert groups_of(raw) == [[("CS", 3505)], [("CS", 4400)]]


# ── grade floors are modifiers, not requirements ──────────────────────────────

@pytest.mark.parametrize("raw", [
    "Prerequisites: 'C-' or better in CS 2420",
    'Prerequisites: "C-" or higher in CS 2420',
    'Prerequisites: >="B-" in CS 2420',
    "Prerequisites: 'C-' in CS 2420",
])
def test_grade_floor_does_not_create_an_or(raw):
    assert groups_of(raw) == [[("CS", 2420)]]


# ── human conditions ──────────────────────────────────────────────────────────

def test_instructor_consent_is_an_alternative_not_a_course():
    raw = "Prerequisites: 'C-' or better in CS 1400 OR Instructor Consent"
    result = parse_requisites(split_prereq_coreq(raw)[0])
    group = result.groups[0]
    assert group.members == [("CS", 1400)]
    assert group.is_advisory
    assert "Instructor Consent" in group.conditions[0]


def test_major_status_becomes_a_note_not_a_prerequisite():
    raw = ('Prerequisites: "C-" or better in CS 3505 AND '
           "Major or Minor in Kahlert School of Computing or ECE.")
    result = parse_requisites(split_prereq_coreq(raw)[0])
    assert [g.members for g in result.groups] == [[("CS", 3505)]]
    assert any("Kahlert" in n for n in result.notes)


def test_ap_score_does_not_become_a_course():
    raw = "Prerequisites: 'C-' or better in CS 1410 OR CS 1420 OR AP CS-A score of 5"
    result = parse_requisites(split_prereq_coreq(raw)[0])
    assert result.groups[0].members == [("CS", 1410), ("CS", 1420)]
    assert result.groups[0].is_advisory


def test_monitoring_group_hold_is_a_note():
    raw = ('Prerequisites: "C-" or better in ECE 2280 AND NOT on ECE Monitoring Group')
    result = parse_requisites(split_prereq_coreq(raw)[0])
    assert [g.members for g in result.groups] == [[("ECE", 2280)]]
    assert any("Monitoring" in n for n in result.notes)


# ── corequisites ──────────────────────────────────────────────────────────────

def test_corequisite_section_is_split_off():
    raw = ("Prerequisites: 'C-' or better in CS 1400.\n"
           "Corequisites: MATH 1060 OR 1080")
    pre, co = split_prereq_coreq(raw)
    assert parse_requisites(pre).groups[0].members == [("CS", 1400)]
    co_result = parse_requisites(co, as_corequisite=True)
    assert co_result.groups[0].members == [("MATH", 1060), ("MATH", 1080)]
    assert co_result.groups[0].is_corequisite


def test_misspelled_corerequisites_label_still_splits():
    raw = "Prerequisites: AP CalcAB score of 3+\nCorerequisites: MATH 1050 OR 1060"
    _, co = split_prereq_coreq(raw)
    assert parse_requisites(co).groups[0].members == [("MATH", 1050), ("MATH", 1060)]


def test_pre_slash_corequisite_label_splits():
    raw = 'Prerequisites: "C-" or better in ECE 1240\nPre/Corequisite: ECE 3900'
    pre, co = split_prereq_coreq(raw)
    assert parse_requisites(pre).groups[0].members == [("ECE", 1240)]
    assert parse_requisites(co).groups[0].members == [("ECE", 3900)]


# ── multi-word departments ────────────────────────────────────────────────────

def test_two_word_department_code():
    raw = "Prerequisites: CS 6130 AND ME EN 6200."
    assert groups_of(raw) == [[("CS", 6130)], [("ME EN", 6200)]]


# ── degenerate input ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("raw", ["", "-", "   ", "nan"])
def test_empty_input_yields_nothing(raw):
    result = parse_requisites(raw)
    assert result.groups == []
    assert result.notes == []


def test_prose_only_requirement_produces_a_note_and_no_groups():
    result = parse_requisites("Graduate Standing in Computer Science.")
    assert result.groups == []
    assert result.notes


# ── the full real chain, as a readable regression guard ───────────────────────

def test_cs_3500_full_chain():
    raw = ("Prerequisites: 'C-' or better in ((CS 1400 AND CS 1410) OR CS 1420) "
           "AND ('B-' or better in CS 2420) AND ('C' or better in MATH 1210) "
           "AND Major in Kahlert School of Computing.")
    result = parse_requisites(split_prereq_coreq(raw)[0])
    assert describe(result) == (
        "(CS 1400 OR CS 1420) AND (CS 1410 OR CS 1420) AND CS 2420 AND MATH 1210"
        "  + notes: Major in Kahlert School of Computing"
    )
