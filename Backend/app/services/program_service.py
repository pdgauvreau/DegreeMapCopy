"""
Program Service Module

Business logic layer for Program operations
"""

from typing import List
from app.models.schema import Program
from app.models.enums import ProgramType
from app.repositories.program_repository import ProgramRepository
from app.schemas.program import ProgramCreate, ProgramUpdate
from app.exceptions.exceptions import (
    EntityNotFoundException,
    UnprocessableContentException,
)


class ProgramService:
    def __init__(self, repository: ProgramRepository):
        self.repository = repository

    #------------Create Operations ----------
    def createProgram(self, program_data: ProgramCreate) -> Program:
        """
        Creates a new program after checking for duplicates

        Args:
            program_data: Validated program data

        Returns:
            The newly created program

        Raises:
            UnprocessableContentException: If a program with the same name already exists
        """
        existing = self.repository.searchPrograms(program_data.name, limit=1)
        if existing and existing[0].name == program_data.name and existing[0].type == program_data.type:
            raise UnprocessableContentException(
                error="duplicate_program",
                message=f"Program '{program_data.name}' already exists.",
            )

        new_program = Program(
            name=program_data.name,
            type=program_data.type,
        )

        return self.repository.createProgram(new_program)

    #------------Read Operations ----------
    def getProgramById(self, program_id: int) -> Program:
        """
        Retrieves a program by its ID

        Args:
            program_id: Primary key of the program

        Returns:
            The corresponding program.

        Raises:
            EntityNotFoundException: If the program does not exist
        """
        program = self.repository.getProgramById(program_id)
        if program is None:
            raise EntityNotFoundException("Program", program_id)
        return program
       

    def getProgramsByType(self, program_type: ProgramType) -> List[Program]:
        """
        Retrieves all program of a given type
        
        Args:
            program_type: The type of program (major, minor, emphasis)
            
        Returns:
            List of all programs of that type
        """
        
        return self.repository.getProgramsByType(program_type)
    
    
    def getAllPrograms(self, offset: int = 0, limit: int = 100) -> List[Program]:
        """
        Retrieves all programs

        Args:
            offset: Number of records to skip
            limit: Max number of programs to return

        Returns:
            List of all programs
        """
        return self.repository.getAllPrograms(offset, limit)
    
    
    def searchPrograms(self, query: str, limit: int = 50) -> List[Program]:
        """
        Searches programs by keyword with optional type filter

        Args:
            query: Search keyword
            program_type: Optional program type to filter by
            limit: Maximum results to return

        Returns:
            List of matching programs
        """
        return self.repository.searchPrograms(query, limit)     
        
    #------------Update Operations ----------
    def updateProgram(self, program_id: int, update_data: ProgramUpdate) -> Program:
        """
    Updates an existing program with partial data.

    Args:
        program_id: ID of the program to update
        update_data: Fields to update

    Returns:
        The updated program

    Raises:
        EntityNotFoundException: If the program does not exist
        UnprocessableContentException: If the update would create a duplicate name + type
    """
        program = self.repository.getProgramById(program_id)
        if program is None:
            raise EntityNotFoundException("Program", program_id)

        update_fields = update_data.model_dump(exclude_unset=True)

        new_name = update_fields.get("name", program.name)
        new_type = update_fields.get("type", program.type)
        if new_name != program.name or new_type != program.type:
            existing = self.repository.searchPrograms(new_name, limit=1)
            if existing and existing[0].name == new_name and existing[0].type == new_type and existing[0].id != program_id:
                raise UnprocessableContentException(
                    error="duplicate_program",
                    message=f"Program '{new_name}' ({new_type}) already exists.",
                )

        for field, value in update_fields.items():
            setattr(program, field, value)

        return self.repository.updateProgram(program)

    #-----------Delete Operations ----------
    def deleteProgram(self, program_id: int) -> bool:
        """
        Deletes a program

        Args:
            program_id: ID of the program to delete

        Returns:
            True if the program was deleted, false otherwise

        Raises:
            EntityNotFoundException: If the program does not exist
        """
        program = self.repository.getProgramById(program_id)
        if program is None:
            raise EntityNotFoundException("Program", program_id)
        return self.repository.deleteProgram(program_id)