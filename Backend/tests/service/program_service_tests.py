"""
Unit tests for Program service
"""

import pytest
from unittest.mock import MagicMock
from app.models.schema import Program
from app.models.enums import ProgramType
from app.services.program_service import ProgramService
from app.schemas.program import ProgramCreate
from app.exceptions.exceptions import (
    EntityNotFoundException,
    UnprocessableContentException,
)


@pytest.fixture
def mock_repo():
    return MagicMock()


@pytest.fixture
def program_service(mock_repo):
    return ProgramService(mock_repo)


# ---- Create ----

def test_create_program_success(program_service, mock_repo):
    """Service should create a program when no duplicate exists."""
    mock_repo.searchPrograms.return_value = []
    mock_repo.createProgram.return_value = Program(
        id=1,
        name="Computer Science",
        type=ProgramType.MAJOR,
    )

    data = ProgramCreate(name="Computer Science", type=ProgramType.MAJOR)
    result = program_service.createProgram(data)

    assert result.id == 1
    assert result.name == "Computer Science"
    mock_repo.createProgram.assert_called_once()


def test_create_program_duplicate_raises(program_service, mock_repo):
    """Service should raise UnprocessableContentException if program name already exists."""
    mock_repo.searchPrograms.return_value = [
        Program(id=1, name="Computer Science", type=ProgramType.MAJOR)
    ]

    data = ProgramCreate(name="Computer Science", type=ProgramType.MAJOR)

    with pytest.raises(UnprocessableContentException):
        program_service.createProgram(data)

    mock_repo.createProgram.assert_not_called()


def test_create_program_similar_name_not_duplicate(program_service, mock_repo):
    """Service should allow creation when search returns a similar but non-exact name."""
    mock_repo.searchPrograms.return_value = [
        Program(id=1, name="Computer Engineering", type=ProgramType.MAJOR)
    ]
    mock_repo.createProgram.return_value = Program(
        id=2,
        name="Computer Science",
        type=ProgramType.MAJOR,
    )

    data = ProgramCreate(name="Computer Science", type=ProgramType.MAJOR)
    result = program_service.createProgram(data)

    assert result.name == "Computer Science"
    mock_repo.createProgram.assert_called_once()


# ---- Get by ID ----

def test_get_program_by_id_found(program_service, mock_repo):
    """Service should return the program when it exists."""
    mock_repo.getProgramById.return_value = Program(
        id=1, name="Computer Science", type=ProgramType.MAJOR
    )

    result = program_service.getProgramById(1)

    assert result.name == "Computer Science"
    mock_repo.getProgramById.assert_called_once_with(1)


def test_get_program_by_id_not_found(program_service, mock_repo):
    """Service should raise EntityNotFoundException when program doesn't exist."""
    mock_repo.getProgramById.return_value = None

    with pytest.raises(EntityNotFoundException):
        program_service.getProgramById(9999)


# ---- Get All ----

def test_get_all_programs_delegates_to_repo(program_service, mock_repo):
    """Service should pass offset and limit through to the repository."""
    mock_repo.getAllPrograms.return_value = [
        Program(id=1, name="Computer Science", type=ProgramType.MAJOR),
        Program(id=2, name="Mathematics", type=ProgramType.MINOR),
    ]

    result = program_service.getAllPrograms(offset=0, limit=50)

    assert len(result) == 2
    mock_repo.getAllPrograms.assert_called_once_with(0, 50)


def test_get_all_programs_empty(program_service, mock_repo):
    """Service should return empty list when no programs exist."""
    mock_repo.getAllPrograms.return_value = []

    result = program_service.getAllPrograms()

    assert result == []


# ---- Search ----

def test_search_programs_delegates_to_repo(program_service, mock_repo):
    """Service should pass query and limit through to the repository."""
    mock_repo.searchPrograms.return_value = [
        Program(id=1, name="Computer Science", type=ProgramType.MAJOR)
    ]

    result = program_service.searchPrograms("Computer", limit=10)

    assert len(result) == 1
    assert result[0].name == "Computer Science"
    mock_repo.searchPrograms.assert_called_once_with("Computer", 10)


def test_search_programs_no_results(program_service, mock_repo):
    """Service should return empty list when search finds nothing."""
    mock_repo.searchPrograms.return_value = []

    result = program_service.searchPrograms("nonexistent")

    assert result == []


# ---- Delete ----

def test_delete_program_success(program_service, mock_repo):
    """Service should delete when program exists."""
    mock_repo.getProgramById.return_value = Program(
        id=1, name="Computer Science", type=ProgramType.MAJOR
    )
    mock_repo.deleteProgram.return_value = True

    result = program_service.deleteProgram(1)

    assert result is True
    mock_repo.deleteProgram.assert_called_once_with(1)


def test_delete_program_not_found(program_service, mock_repo):
    """Service should raise EntityNotFoundException when program doesn't exist."""
    mock_repo.getProgramById.return_value = None

    with pytest.raises(EntityNotFoundException):
        program_service.deleteProgram(9999)

    mock_repo.deleteProgram.assert_not_called()