"""
Course Service Module

Business logic layer for Course operations.
"""

from typing import List
from app.models.schema import Course
from app.repositories.course_repository import CourseRepository
from app.schemas.course import CourseCreate, CourseUpdate
from app.exceptions.exceptions import (
    EntityNotFoundException,
    UnprocessableContentException,
    InvalidOperationException,
)


class CourseService:
    def __init__(self, repository: CourseRepository):
        self.repository = repository
    
    #------------Create Operations ----------
    def createCourse(self, course_data: CourseCreate) -> Course:
        """
        Creates a new course atfer checking for duplicates
        
        Args:
            course_data: Validated course data
            
        Returns: 
            The newly created course
            
        Raises:
            UnprocessableContentException: If a course with the same department & number already exist

        """
        
        existing = self.repository.getCourseByNum(
            course_data.department, course_data.course_number
        )
        if existing is not None:
            raise UnprocessableContentException(
                error="duplicate_course",
                message=f"Course {course_data.department} {course_data.course_number} already exists.",
            )        
        newCourse = Course(
            department=course_data.department,
            course_number=course_data.course_number,
            name = course_data.name,
            credits = course_data.credits,
            description = course_data.description
        )
        
        return self.repository.createCourse(newCourse)
    
    
    #------------Read Operations ---------
    def getCourseById(self, course_id: int) -> Course:
        """
        Retrieves a singel course from the course id
        
        Args:
            course_id: Primary key of the course
            
        Returns:
            The corresponding course
        """
        
        course = self.repository.getCourseById(course_id)
        if course is None:
            raise EntityNotFoundException("Course", course_id)
        return course
    
    def getCourseByNum(self, department: str, course_num: int) -> Course:
        """
        Retrieves a course from the department and course number.
        
        Args:
            department: Department the course belongs to
            course_num: The course number
            
        Returns:
            The corresponding course
        """
        
        course = self.repository.getCourseByNum(department, course_num)
        if course is None:
            raise UnprocessableContentException(
                error="course_not_found",
                message=f"Course {department} {course_num} not found.",
            )
        return course
    
    
    def getCoursesByDepartment(self, department: str) -> List[Course]:
        """
        Retrieves all courses in a given department
        
        Args:
            Department code
        
        Returns:
            List of al courses in that department
        """
        
        return self.repository.getCoursesByDepartment(department)
    
    
    def getCoursesByIds(self, ids: List[int]) -> List[Course]:
        """
        Retrieves all courses matching a list of IDs in a single query.

        Args:
            ids: List of course primary keys.

        Returns:
            List of matching Course instances.
        """
        return self.repository.getCoursesByIds(ids)

    def searchCourses(self, query: str, department: str | None = None, limit: int = 50) -> List[Course]:
        """
        Searches courses by keyword with an optional department filter
        
        Args:
            query: Search keyword
            department: department code
            limit: Maximum results to return
        
        Return:
            List of matching courses
        """
        
        return self.repository.searchCourses(query, department, limit)
    #-----------Update Operations ---------
    def updateCourse(self, course_id: int, update_data: CourseUpdate) -> Course:
        """
        Updates an existing coruse with partial data.
        
        Args:
            course_id: ID of the course to update
            update_data: Fields to update 
            
        Returns:
            The updates course
        
        Raieses:
            EntityNotFoundException: If the coruse does not exist
            UnprocessableContentException: If the update would create a duplicate department + number combination
        """
        
        course = self.repository.getCourseById(course_id)
        if course is None:
            raise EntityNotFoundException("Course", course_id)
        
        update_fields = update_data.model_dump(exclude_unset=True)
        
        new_dept = update_fields.get("department", course.department)
        new_num = update_fields.get("course_number", course.course_number)
        if new_dept != course.department or new_num != course.course_number:
            existing = self.repository.getCourseByNum(new_dept, new_num)
            if existing is not None and existing.id != course_id:
                raise UnprocessableContentException(
                    error="duplicate_course",
                    message=f"Course {new_dept} {new_num} already exists.",
                )
 
        for field, value in update_fields.items():
            setattr(course, field, value)
 
        return self.repository.updateCourse(course)
        
    
    #----------- Delete Operations ----------
    def deleteCourse(self, course_id: int) -> bool:
        """
        Deletes a course
        
        Args:
            course_id: ID of the course to delete
            
        Returns:
            True if the course was deleted, false otherwise
            
        Raises:
            EntityNotFoundException: If the course does not exist
        """
        course = self.repository.getCourseById(course_id)
        if course is None:
            raise EntityNotFoundException("Course", course_id)
        return self.repository.deleteCourse(course_id)
    
    
    
    
    
    #------------Prereq operations-----------
    def addPrerequisites(self, course_id: int, prereq_id: int) -> None:
        """
        Adds a prerequisitie to a course
        
        Args:
            course_id: ID of the course
            prereq_id: Id of the prerequisite course
            
        Returns:
            None
            
        Raises:
            EntityNotFoundException: If either courses don't exist 
            InvalidOperationException: IF a course is set as its own prereq or if adding
            a course creates a circular dependency
        """
        
        if course_id == prereq_id:
            raise InvalidOperationException("A course cannot be a prerequisite of itself")
        
        course = self.repository.getCourseById(course_id)
        if course is None:
            raise EntityNotFoundException("Course", course_id)
 
        prereq = self.repository.getCourseById(prereq_id)
        if prereq is None:
            raise EntityNotFoundException("Course", prereq_id)
 
        # Check for duplicate prerequisite
        existing_prereqs = self.repository.getPrerequisites(course_id)
        if any(p.id == prereq_id for p in existing_prereqs):
            raise InvalidOperationException(
                f"Course {prereq.department} {prereq.course_number} is already a prerequisite."
            )

        # Check for circular prerequisite
        prereq_chain = self.repository.getPrerequisites(prereq_id)
        if any(p.id == course_id for p in prereq_chain):
            raise InvalidOperationException(
                f"Circular prerequisite: {prereq.department} {prereq.course_number} "
                f"already requires {course.department} {course.course_number}."
            )
 
        self.repository.addPrereq(course_id, prereq_id)
        
        
    def getPrerequisiteGroups(self, course_id: int) -> List[dict]:
        """
        Gets a course's prerequisites as requirements: every group is needed,
        and any one course in a group satisfies it ("CS 1400 or CS 1420").

        Returns:
            [{"courses": ["CS 1400", "CS 1420"], "corequisite": False}, ...]

        Raises:
            EntityNotFoundException: If the course does not exist
        """
        if self.repository.getCourseById(course_id) is None:
            raise EntityNotFoundException("Course", course_id)

        groups: dict[int, dict] = {}
        for prereq, link in self.repository.getPrerequisiteLinks(course_id):
            group = groups.setdefault(link.group_id, {"courses": [], "corequisite": link.is_corequisite})
            group["courses"].append(f"{prereq.department} {prereq.course_number}")
        return [groups[g] for g in sorted(groups)]

    def getPrerequisites(self, course_id: int) -> List[Course]:
        """
        Gets all the prerequisites for a given course
        
        Args:
            course_id: ID of the course
            
        Returns:
            List of all the prerequisite courses
        
        Raises:
            EntityNotFoundException: If the course does not exist
        """
        
        course = self.repository.getCourseById(course_id)
        if course is None:
            raise EntityNotFoundException("Course", course_id)
        
        return self.repository.getPrerequisites(course_id)
                
        