"""
Course Router Module

API Endpoints for Course operations.
"""


from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.core.auth import get_current_user, require_admin
from app.core.database import get_session
from app.models.schema import User
from app.repositories.course_repository import CourseRepository
from app.services.course_service import CourseService
from app.schemas.course import (
    CourseCreate,
    CourseResponse,
    CourseUpdate,
    CourseWithPrereqs,
)
from app.dependencies import get_course_service

from typing import List, Optional

router = APIRouter()

# ------------ Create Operations ----------
@router.post("/", response_model=CourseResponse, status_code=201)
def create_course(
    course_data: CourseCreate,
    current_user: User = Depends(get_current_user),
    service: CourseService = Depends(get_course_service),
):
    """Create a new course. Any signed-in student, for custom classes."""
    return service.createCourse(course_data)


# ------------ Read Operations ----------

@router.get("/search", response_model=List[CourseResponse])
def search_courses(
    query: str = Query(min_length=1),
    department: Optional[str] = Query(default=None),
    limit: int = Query(default=50, gt=0, le=200),
    service: CourseService = Depends(get_course_service),
):
    """Search courses by keyword with optional department filter. Plan Editor Screen."""
    return service.searchCourses(query, department, limit)


@router.get("/{course_id}", response_model=CourseWithPrereqs)
def get_course(
    course_id: int,
    service: CourseService = Depends(get_course_service),
):
    """Get a course by ID, including its prerequisites."""
    course = service.getCourseById(course_id)
    prereqs = service.getPrerequisites(course_id)
    return CourseWithPrereqs(
        id=course.id,
        department=course.department,
        course_number=course.course_number,
        name=course.name,
        credits=course.credits,
        description=course.description,
        terms_offered=course.terms_offered,
        prerequisites=prereqs,
        prerequisite_groups=service.getPrerequisiteGroups(course_id),
    )


@router.get("/department/{department}", response_model=List[CourseResponse])
def get_courses_by_department(
    department: str,
    service: CourseService = Depends(get_course_service),
):
    """Get all courses in a department. Plan Editor Screen."""
    return service.getCoursesByDepartment(department)

# ------------ Update Operations ----------
@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: int,
    update_data: CourseUpdate,
    admin: User = Depends(require_admin),
    service: CourseService = Depends(get_course_service),
):
    """Update an existing course. Admin."""
    return service.updateCourse(course_id, update_data)


# ------------ Delete Operations ----------
@router.delete("/{course_id}", status_code=204)
def delete_course(
    course_id: int,
    admin: User = Depends(require_admin),
    service: CourseService = Depends(get_course_service),
):
    """Delete a course by ID. Admin."""
    service.deleteCourse(course_id)


# ------------ Prerequisite Operations ----------
@router.post("/{course_id}/prerequisites/{prereq_id}", status_code=201)
def add_prerequisite(
    course_id: int,
    prereq_id: int,
    admin: User = Depends(require_admin),
    service: CourseService = Depends(get_course_service),
):
    """Add a prerequisite to a course. Admin."""
    service.addPrerequisites(course_id, prereq_id)
    return {"message": "Prerequisite added successfully"}


@router.get("/{course_id}/prerequisites", response_model=List[CourseResponse])
def get_prerequisites(
    course_id: int,
    service: CourseService = Depends(get_course_service),
):
    """Get all prerequisites for a course. Plan Editor Screen."""
    return service.getPrerequisites(course_id)
