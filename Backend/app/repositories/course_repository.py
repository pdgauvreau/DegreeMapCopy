"""
Course repository module.

Data access layer for Course entities. This repository handles all database interactions
related to the courses table, including creation, retrieval, update, and delete operations.

"""

import re
from typing import Optional, List
from sqlalchemy import String, and_, case, cast, func
from sqlmodel import Session, select, or_
from app.models.schema import Course, CoursePrerequisite


class CourseRepository:
    def __init__(self, session: Session):
        """
        Initialize the repository with an active DB session

        Args:
            session: SQLModel session instance, used to exeucte queries.
        """
        self.session = session

    ##------------------------Create Operations-----------------------##
    def createCourse(self, course: Course) -> Course:
        """
        Adds a new course to the database.   (populating DB)

        Args:
            course: Course model instance with the required fields populated.

        Returns:
            The new course.

        Raises:
            IntegrityError: If any of the database constraints are violated.
        """
        
        self.session.add(course)
        self.session.commit()
        self.session.refresh(course)
        return course

    ##------------------------Read Operations-----------------------##
    def getCourseById(self, course_id: int) -> Optional[Course]:
        """
        Retrieves a course by its primary key.

        Args:
            course_id: Primary key of the course.

        Returns:
            The matching course if found, otherwise None.
        """
        return self.session.get(Course, course_id)

    def getCourseByNum(self, department: str, course_num: int) -> Optional[Course]:
        """
        Retrieves a course using the department and course number.

        Args:
                department: Department that the course belongs to.
                course_num: Course number.

            Returns:
                Matching course if found, otherwise None.
        """
        
        statement = select(Course).where(
            Course.department == department,
            Course.course_number == course_num
        )
        
        return self.session.exec(statement).first()
    
    
    
    def getCoursesWithAttributes(self) -> List[Course]:
        """
        Retrieves every course that carries at least one gen-ed or bachelor's
        designation (a non-empty `attributes` array), ordered by code.

        Returns:
            List of Course instances.
        """
        if self.session.get_bind().dialect.name == "postgresql":
            has_attributes = func.cardinality(Course.attributes) > 0
        else:
            # The SQLite test database stores the array as JSON text
            has_attributes = func.json_array_length(Course.attributes) > 0
        stmt = (
            select(Course)
            .where(has_attributes)
            .order_by(Course.department, Course.course_number)
        )
        return list(self.session.exec(stmt).all())

    def getCoursesByDepartment(self, department: str) -> List[Course]:
        """
        Retrieves all courses within a given department.
        
        Args:
            department: The department code (i.e. CS)
            
        Returns:
            List of courses within that department       
        """
        
        statement = select(Course).where(Course.department == department).order_by(Course.course_number)
        return list(self.session.exec(statement).all())
    
    
        
    def searchCourses(self, query: str, department: Optional[str] = None, limit: int = 50) -> List[Course]:
        """
        Searches courses by keyword with optional department filter.
        Matches against department, course name, and description.
 
        Args:
            query: Search string to match against course fields
            department: Optional Ddepartment code to filter by
            limit: Maximum number of courses to return
 
        Returns:
            List of matching Course instances.
        """
        query = query.strip()
        pattern = f"%{query}%"

        # A course-code query like "CS 4400", "cs4400" or "CS 44" matches on
        # department + course-number prefix, so it works without the space.
        # A bare department code like "CS" ranks that department first,
        # ahead of titles that merely contain the letters ("Genetics").
        code_match = None
        code = re.fullmatch(r"([A-Za-z]+)\s*(\d*)", query)
        if code:
            dept, number = code.groups()
            code_match = func.upper(Course.department) == dept.upper()
            if number:
                code_match = and_(
                    code_match,
                    cast(Course.course_number, String).like(f"{number}%"),
                )

        title_match = or_(Course.department.ilike(pattern), Course.name.ilike(pattern))
        conditions = [title_match, Course.description.ilike(pattern)]
        if code_match is not None:
            conditions.insert(0, code_match)

        # Rank code matches first, then name/department hits, then
        # description-only hits, so broad queries surface the obvious course.
        ranks = [(title_match, 1)]
        if code_match is not None:
            ranks.insert(0, (code_match, 0))
        rank = case(*ranks, else_=2)

        statement = select(Course).where(or_(*conditions))

        if department is not None:
            statement = statement.where(Course.department == department)
        statement = statement.order_by(rank, Course.department, Course.course_number).limit(limit)
        return list(self.session.exec(statement).all())

    def getCoursesByIds(self, ids: List[int]) -> List[Course]:
        """
        Retrieves all courses matching a list of IDs in a single query.

        Args:
            ids: List of course primary keys.

        Returns:
            List of matching Course instances.
        """
        if not ids:
            return []
        statement = select(Course).where(Course.id.in_(ids))
        return list(self.session.exec(statement).all())

    def getCoursesByCodes(self, codes: List[tuple[str, int]]) -> dict[tuple[str, int], Course]:
        """
        Retrieves courses by (department, course number) in a single query.

        Args:
            codes: List of (department, course_number) pairs.

        Returns:
            Dict keyed by (department, course_number); codes not in the catalog are absent.
        """
        if not codes:
            return {}
        statement = select(Course).where(or_(*(
            and_(Course.department == dept, Course.course_number == num)
            for dept, num in set(codes)
        )))
        return {(c.department, c.course_number): c for c in self.session.exec(statement).all()}

    ##------------------------Update Operations-----------------------##
    def updateCourse(self, course: Course) -> Course:
        """
        Modifies an existing course

        Args:
            course: Course instance to be modified.

        Returns:
            The updated course instance.
        """
        
        self.session.add(course)
        self.session.commit()
        self.session.refresh(course)
        return course

    ##------------------------Delete Operations-----------------------##
    def deleteCourse(self, course_id: int) -> bool:
        """
        Deletes a course from the database. (Delete? Again only used if catalog changes)

        Args:
            course_id: Primary key of the course ot be deleted.

        Returns:
            True if course was successfully deletede, otherwise False.
        """
        course = self.session.get(Course, course_id)
        if course is None:
            return False
        self.session.delete(course)
        self.session.commit()
        return True

    ##------------------------Prerequisite Operations-----------------------##
    def addPrereq(self, course_id: int, prereq_id: int, group_id: int = 0, is_corequisite: bool = False) -> None:
        """
        Creates a prerequisite relationship between two coureses. (populating DB)

        Args:
            course_id: ID of the course
            prereq_id: ID of the course which is the prerequisite.
            group_id: prereqs with the same group_id are OR alternatives
            is_corequisite: if True, prereq may be taken in the same semester
        """

        prereq = CoursePrerequisite(
            course_id=course_id,
            prerequisite_id=prereq_id,
            group_id=group_id,
            is_corequisite=is_corequisite,
        )

        self.session.add(prereq)
        self.session.commit()

    def removePrereq(self, course_id: int, prereq_id: int) -> bool:
        """
        Removes a prerequisite relationship.

        Args:
            course_id: ID of the course
            prereq_id: ID of the course which is the prerequisite.

        Returns:
            True if operation was successfull, otherwise False.
        """
        
        statement = select(CoursePrerequisite).where(
            CoursePrerequisite.course_id == course_id,
            CoursePrerequisite.prerequisite_id == prereq_id
        )
        
        prereq = self.session.exec(statement).first()
        if prereq is None:
            return False
        self.session.delete(prereq)
        self.session.commit()
        return True

    def getPrerequisites(self, course_id: int) -> List[Course]:
        """
        Gets all the prerequisites for a given course.

        Args:
            course_id: ID of course to retrieve prerequisites for.

        Returns:
            List of the prerequisite courses.
        """
        statement = select(Course).join(
            CoursePrerequisite,
            Course.id == CoursePrerequisite.prerequisite_id
        ).where(
            CoursePrerequisite.course_id == course_id
        )
        return list(self.session.exec(statement).all())

    def getPrerequisiteLinks(self, course_id: int) -> List[tuple[Course, CoursePrerequisite]]:
        """
        Gets all prerequisites for a course along with their junction rows.

        Args:
            course_id: ID of course to retrieve prerequisites for.

        Returns:
            List of (Course, CoursePrerequisite) tuples so callers have access
            to group_id and is_corequisite alongside the course data.
        """
        statement = (
            select(Course, CoursePrerequisite)
            .join(CoursePrerequisite, Course.id == CoursePrerequisite.prerequisite_id)
            .where(CoursePrerequisite.course_id == course_id)
        )
        return list(self.session.exec(statement).all())

    def getPrerequisiteLinksForCourses(self, course_ids: List[int]) -> List[tuple[Course, CoursePrerequisite]]:
        """
        Batched getPrerequisiteLinks: prerequisites for many courses in one query.

        Args:
            course_ids: IDs of the courses to retrieve prerequisites for.

        Returns:
            List of (Course, CoursePrerequisite) tuples; the junction row's
            course_id says which requested course each prerequisite belongs to.
        """
        if not course_ids:
            return []
        statement = (
            select(Course, CoursePrerequisite)
            .join(CoursePrerequisite, Course.id == CoursePrerequisite.prerequisite_id)
            .where(CoursePrerequisite.course_id.in_(course_ids))
        )
        return list(self.session.exec(statement).all())
