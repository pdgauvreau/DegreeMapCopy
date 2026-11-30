"""
Tests for Program repository
These tests use a real in-memory SQLite database to verify SQL queries and ORM behavior
"""

from app.models.schema import Program
from app.models.enums import ProgramType


# --- Create ---
def test_create_program(program_repo):
    program = Program(
        name="Information Systems",
        type=ProgramType.MAJOR,
    )
    created = program_repo.createProgram(program)
    assert created.id is not None
    assert created.name == "Information Systems"
    assert created.type == ProgramType.MAJOR


# --- Get by ID ---
def test_get_program_by_id_found(program_repo, setup_programs):
    program = program_repo.getProgramById(setup_programs[0].id)
    assert program is not None
    assert program.name == "Computer Science"
    assert program.type == ProgramType.MAJOR


def test_get_program_by_id_not_found(program_repo):
    program = program_repo.getProgramById(9999)
    assert program is None


# --- Get All ---
def test_get_all_programs(program_repo, setup_programs):
    programs = program_repo.getAllPrograms()
    assert len(programs) == 3


def test_get_all_programs_with_limit(program_repo, setup_programs):
    programs = program_repo.getAllPrograms(limit=2)
    assert len(programs) == 2


def test_get_all_programs_with_offset(program_repo, setup_programs):
    programs = program_repo.getAllPrograms(offset=1)
    assert len(programs) == 2


def test_get_all_programs_empty(program_repo):
    programs = program_repo.getAllPrograms()
    assert programs == []


# --- Search ---
def test_search_programs_by_name(program_repo, setup_programs):
    results = program_repo.searchPrograms("Computer")
    assert len(results) == 1
    assert results[0].name == "Computer Science"


def test_search_programs_partial_match(program_repo, setup_programs):
    results = program_repo.searchPrograms("Math")
    assert len(results) == 1
    assert results[0].name == "Mathematics"


def test_search_programs_case_insensitive(program_repo, setup_programs):
    results = program_repo.searchPrograms("computer science")
    assert len(results) == 1
    assert results[0].name == "Computer Science"


def test_search_programs_no_results(program_repo, setup_programs):
    results = program_repo.searchPrograms("nonexistent")
    assert results == []


def test_search_programs_limit(program_repo, setup_programs):
    results = program_repo.searchPrograms("e", limit=1)
    assert len(results) == 1


# --- Update ---
def test_update_program(program_repo, setup_programs):
    program = setup_programs[0]
    program.name = "Computer Science B.S."
    updated = program_repo.updateProgram(program)
    assert updated.name == "Computer Science B.S."

    fetched = program_repo.getProgramById(program.id)
    assert fetched.name == "Computer Science B.S."


# --- Delete ---
def test_delete_program_success(program_repo, setup_programs):
    program_id = setup_programs[0].id
    result = program_repo.deleteProgram(program_id)
    assert result is True

    deleted = program_repo.getProgramById(program_id)
    assert deleted is None


def test_delete_program_not_found(program_repo):
    result = program_repo.deleteProgram(9999)
    assert result is False