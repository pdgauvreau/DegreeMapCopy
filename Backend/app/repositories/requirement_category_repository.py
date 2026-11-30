"""
RequirementCategory repository module.

Data access layer for RequirementCategory entities. This repository handles
all database interactions related to the requirement_categories table,
including creation, retrieval, update, and delete operations.
"""

from typing import Optional, List
from sqlmodel import Session, select
from app.models.schema import RequirementCategory, RequirementCategoryCourse


class RequirementCategoryRepository:
    """
    Repository responsible for CRUD operations on RequirementCategory entities.
    """

    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session.

        Args:
            session: SQLModel session instance, used to execute queries.
        """
        self.session = session

    ##------------------------Create Operations-----------------------##
    def createCategory(self, category: RequirementCategory) -> RequirementCategory:
        """
        Adds a new RequirementCategory to the database.

        Args:
            category: RequirementCategory model instance with required fields populated.

        Returns:
            The newly created RequirementCategory instance.

        Raises:
            IntegrityError: If a database constraint is violated.
        """
        
        self.session.add(category)
        self.session.commit()
        self.session.refresh(category)
        return category

    ##------------------------Read Operations-----------------------##
    def getCategoryById(self, category_id: int) -> Optional[RequirementCategory]:
        """
        Retrieves a RequirementCategory by its primary key.

        Args:
            category_id: Unique identifier of the RequirementCategory.

        Returns:
            The matching RequirementCategory instance if found, otherwise None.
        """
        
        return self.session.get(RequirementCategory, category_id)

    def getCategoriesByProgramId(self, program_id: int) -> List[RequirementCategory]:
        """
        Retrieves all RequirementCategories associated with a specific Program.

        Args:
            program_id: Unique identifier of the Program.

        Returns:
            List of RequirementCategory instances belonging to the specified Program.
        """
        
        statement = select(RequirementCategory).where(
        RequirementCategory.program_id == program_id
        ).order_by(RequirementCategory.name)
        
        return list(self.session.exec(statement).all())

    def getAllCategories(self, offset: int = 0, limit: int = 100) -> List[RequirementCategory]:
        """
        Retrieves multiple RequirementCategories.

        Args:
            offset: Number of records to skip.
            limit: Maximum number of categories to return.

        Returns:
            List of RequirementCategory instances.
        """
        
        statement = select(RequirementCategory).offset(offset).limit(limit).order_by(RequirementCategory.name)
        return list(self.session.exec(statement).all())

    ##------------------------Update Operations-----------------------##
    def updateCategory(self, category: RequirementCategory) -> RequirementCategory:
        """
        Modifies an existing RequirementCategory record.

        Args:
            category: An existing RequirementCategory instance with modified fields.

        Returns:
            The updated RequirementCategory instance.

        Raises:
            IntegrityError: If a database constraint is violated.
        """
        
        self.session.add(category)
        self.session.commit()
        self.session.refresh(category)
        return category

    ##------------------------Delete Operations-----------------------##
    def deleteCategory(self, category_id: int) -> bool:
        """
        Deletes a RequirementCategory record from the database.

        If a category is deleted, all associated course links will automatically
        be removed as well.

        Args:
            category_id: Primary key of the RequirementCategory to be deleted.

        Returns:
            True if the category existed and was deleted, otherwise False.
        """
        
        category = self.session.get(RequirementCategory, category_id)
        if category is None:
            return False
        self.session.delete(category)
        self.session.commit()
        return True

    ##------------------------Course Association Operations-----------------------##
    def addCourseToCategory(self, category_id: int, course_id: int) -> None:
        """
        Associates a Course with a RequirementCategory.

        Args:
            category_id: ID of the RequirementCategory.
            course_id: ID of the Course to associate.
        """
        
        link = RequirementCategoryCourse(
            requirement_category_id=category_id,
            course_id=course_id,
        )
        self.session.add(link)
        self.session.commit()

    def removeCourseFromCategory(self, category_id: int, course_id: int) -> bool:
        """
        Removes a Course from a RequirementCategory.

        Args:
            category_id: ID of the RequirementCategory.
            course_id: ID of the Course to remove.

        Returns:
            True if the association existed and was removed, otherwise False.
        """
        
        statement = select(RequirementCategoryCourse).where(
            RequirementCategoryCourse.requirement_category_id == category_id,
            RequirementCategoryCourse.course_id == course_id,
        )
        link = self.session.exec(statement).first()
        if link is None:
            return False
        self.session.delete(link)
        self.session.commit()
        return True

    def getCoursesForCategory(self, category_id: int) -> List[int]:
        """
        Retrieves all Course IDs associated with a RequirementCategory.

        Args:
            category_id: ID of the RequirementCategory.

        Returns:
            List of Course IDs linked to the category.
        """
        
        statement = select(RequirementCategoryCourse.course_id).where(
            RequirementCategoryCourse.requirement_category_id == category_id
        )
        return list(self.session.exec(statement).all())