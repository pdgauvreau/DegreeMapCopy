"""
RequirementCategory Service Module

Business logic layer for RequirementCategory operations.
"""

from typing import List
from app.models.schema import RequirementCategory
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.schemas.requirement_category import RequirementCategoryCreate, RequirementCategoryUpdate
from app.exceptions.exceptions import (
    EntityNotFoundException,
    UnprocessableContentException,
    InvalidOperationException,
)


class RequirementCategoryService:
    def __init__(self, repository: RequirementCategoryRepository):
        self.repository = repository

    #------------Create Operations ----------
    def createCategory(self, category_data: RequirementCategoryCreate) -> RequirementCategory:
        """
        Creates a new requirement category after checking for duplicates

        Args:
            category_data: Validated requirement category data

        Returns:
            The newly created requirement category

        Raises:
            UnprocessableContentException: If a category with the same name
                already exists for this program
        """
        existing = self.repository.getCategoriesByProgramId(category_data.program_id)
        if any(c.name == category_data.name for c in existing):
            raise UnprocessableContentException(
                error="duplicate_category",
                message=f"Category '{category_data.name}' already exists for this program.",
            )

        new_category = RequirementCategory(
            program_id=category_data.program_id,
            name=category_data.name,
            required_credits=category_data.required_credits,
        )

        return self.repository.createCategory(new_category)

    #------------Read Operations ----------
    def getCategoryById(self, category_id: int) -> RequirementCategory:
        """
        Retrieves a single requirement category by its ID

        Args:
            category_id: Primary key of the category

        Returns:
            The corresponding requirement category

        Raises:
            EntityNotFoundException: If the category does not exist
        """
        category = self.repository.getCategoryById(category_id)
        if category is None:
            raise EntityNotFoundException("RequirementCategory", category_id)
        return category

    def getCategoriesByProgramId(self, program_id: int) -> List[RequirementCategory]:
        """
        Retrieves all requirement categories for a given program

        Args:
            program_id: ID of the program

        Returns:
            List of requirement categories for that program
        """
        return self.repository.getCategoriesByProgramId(program_id)

    def getAllCategories(self, offset: int = 0, limit: int = 100) -> List[RequirementCategory]:
        """
        Retrieves all requirement categories

        Args:
            offset: Number of records to skip
            limit: Max number of categories to return

        Returns:
            List of requirement categories
        """
        return self.repository.getAllCategories(offset, limit)
    
    
    
    #-----------Update Operations ----------

    def updateCategory(self, category_id: int, update_data: RequirementCategoryUpdate) -> RequirementCategory:
        """
    Updates an existing requirement category with partial data.

    Args:
        category_id: ID of the category to update
        update_data: Fields to update

    Returns:
        The updated requirement category

    Raises:
        EntityNotFoundException: If the category does not exist
        UnprocessableContentException: If the update would create a duplicate name within the same program
    """
    
        category = self.repository.getCategoryById(category_id)
        if category is None:
            raise EntityNotFoundException("RequirementCategory", category_id)

        update_fields = update_data.model_dump(exclude_unset=True)

        new_name = update_fields.get("name", category.name)
        if new_name != category.name:
            existing = self.repository.getCategoriesByProgramId(category.program_id)
            if any(c.name == new_name and c.id != category_id for c in existing):
                raise UnprocessableContentException(
                    error="duplicate_category",
                    message=f"Category '{new_name}' already exists for this program.",
                )

        for field, value in update_fields.items():
            setattr(category, field, value)

        return self.repository.updateCategory(category)

    #-----------Delete Operations ----------
    def deleteCategory(self, category_id: int) -> bool:
        """
        Deletes a requirement category.

        Args:
            category_id: ID of the category to delete.

        Returns:
            True if the category was deleted.

        Raises:
            EntityNotFoundException: If the category does not exist.
        """
        
        category = self.repository.getCategoryById(category_id)
        if category is None:
            raise EntityNotFoundException("RequirementCategory", category_id)
        return self.repository.deleteCategory(category_id)

    #-----------Course Association Operations ----------
    def addCourseToCategory(self, category_id: int, course_id: int) -> None:
        """
        Associates a course with a requirement category

        Args:
            category_id: ID of the requirement category
            course_id: ID of the course to associate

        Raises:
            EntityNotFoundException: If the category does not exist.
            InvalidOperationException: If the course is already in this category.
        """
        category = self.repository.getCategoryById(category_id)
        if category is None:
            raise EntityNotFoundException("RequirementCategory", category_id)

        existing_courses = self.repository.getCoursesForCategory(category_id)
        if course_id in existing_courses:
            raise InvalidOperationException(
                f"Course {course_id} is already in category '{category.name}'."
            )

        self.repository.addCourseToCategory(category_id, course_id)

    def removeCourseFromCategory(self, category_id: int, course_id: int) -> bool:
        """
        Removes a course from a requirement category.

        Args:
            category_id: ID of the requirement category.
            course_id: ID of the course to remove.

        Returns:
            True if the association was removed.

        Raises:
            EntityNotFoundException: If the category does not exist.
        """
        category = self.repository.getCategoryById(category_id)
        if category is None:
            raise EntityNotFoundException("RequirementCategory", category_id)
        return self.repository.removeCourseFromCategory(category_id, course_id)

    def getCoursesForCategory(self, category_id: int) -> List[int]:
        """
        Retrieves all course IDs for a requirement category.

        Args:
            category_id: ID of the requirement category.

        Returns:
            List of course IDs in this category.

        Raises:
            EntityNotFoundException: If the category does not exist.
        """
        category = self.repository.getCategoryById(category_id)
        if category is None:
            raise EntityNotFoundException("RequirementCategory", category_id)
        return self.repository.getCoursesForCategory(category_id)