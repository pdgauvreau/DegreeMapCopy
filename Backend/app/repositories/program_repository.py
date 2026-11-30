"""
Program repository module.

Data access layer for Program entities. This repository handles all database
interactions related to the programs table, including creation, retrieval,
update, and delete operations.
"""

from typing import Optional, List
from sqlmodel import Session, select
from app.models.schema import Program
from app.models.enums import ProgramType


class ProgramRepository:
    """
    Repository responsible for CRUD operations on Program entities.
    """

    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session.

        Args:
            session: SQLModel session instance, used to execute queries.
        """
        self.session = session

    ##------------------------Create Operations-----------------------##
    def createProgram(self, program: Program) -> Program:
        """
        Adds a new Program to the database.

        Args:
            program: Program model instance with required fields populated.

        Returns:
            The newly created Program instance.

        Raises:
            IntegrityError: If a database constraint is violated.
        """
        
        self.session.add(program)
        self.session.commit()
        self.session.refresh(program)
        return program

    ##------------------------Read Operations-----------------------##
    def getProgramById(self, program_id: int) -> Optional[Program]:
        """
        Retrieves a Program by its primary key.

        Args:
            program_id: Unique identifier of the Program.

        Returns:
            The matching Program instance if found, otherwise None.
        """
        
        return self.session.get(Program, program_id)

    def getProgramsByType(self, program_type: ProgramType) -> List[Program]:
        """
        Retrieves all Programs of a specific type.

        Args:
            program_type: Type of program.

        Returns:
            List of Programs matching the specified type.
        """
        
        statement = select(Program).where(
            Program.type == program_type
        ).order_by(Program.name)
        
        return list(self.session.exec(statement).all())
        
        
    def getAllPrograms(self, offset: int = 0, limit: int = 100) -> List[Program]:
        """
        Retrieves multiple Programs.

        Args:
            offset: Number of records to skip.
            limit: Max number of programs to return.

        Returns:
            List of Program instances.
        """
        
        statement = select(Program).offset(offset).limit(limit).order_by(Program.name)
        return list(self.session.exec(statement).all())
    
    def searchPrograms(self, query: str, limit: int = 50) -> List[Program]:
        """
        Searches programs by keyword with optional type filter.
        Matches against program name.
 
        Args:
            query: Search string to match against program name.
            program_type: Optional program type to filter by.
            limit: Maximum number of programs to return.
 
        Returns:
            List of matching Program instances.
        """
        pattern = f"%{query}%"
        statement = select(Program).where(
            Program.name.ilike(pattern)
        ).limit(limit).order_by(Program.name)
        return list(self.session.exec(statement).all())
    ##------------------------Update Operations-----------------------##
    def updateProgram(self, program: Program) -> Program:
        """
        Modifies an existing Program record.

        Args:
            program: An existing Program instance with modified fields.

        Returns:
            The updated Program instance.

        Raises:
            IntegrityError: If a database constraint is violated.
        """
        
        self.session.add(program)
        self.session.commit()
        self.session.refresh(program)
        return program

    ##------------------------Delete Operations-----------------------##
    def deleteProgram(self, program_id: int) -> bool:
        """
        Deletes a Program record from the database.

        If a Program is deleted, all associated requirement categories
        will automatically be removed as well.

        Args:
            program_id: Primary key of the Program to be deleted.

        Returns:
            True if the Program existed and was deleted, otherwise False.
        """
        
        program = self.session.get(Program, program_id)
        if program is None:
            return False
        self.session.delete(program)
        self.session.commit()
        return True