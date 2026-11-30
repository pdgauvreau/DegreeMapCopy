"""
Program Router Module

API endpoints for Program operations.
"""

from fastapi import APIRouter, Depends, Query
from app.services.program_service import ProgramService
from app.services.course_service import CourseService
from app.services.requirement_category_service import RequirementCategoryService
from app.schemas.program import (
    ProgramCreate,
    ProgramResponse,
    ProgramUpdate,
)
from app.schemas.requirement_category import RequirementCategoryCreate, RequirementCategoryCreateBody, RequirementCategoryResponse, RequirementCategoryWithCourses
from app.dependencies import get_course_service, get_program_service, get_req_category_service


from typing import List


router = APIRouter()

# ------------ Create Operations ----------
@router.post("/", response_model=ProgramResponse, status_code=201)
def create_program(
    program_data: ProgramCreate,
    service: ProgramService = Depends(get_program_service),
):
    """Create a new program. Admin."""
    return service.createProgram(program_data)


# ------------ Read Operations ----------
@router.get("/", response_model=List[ProgramResponse])
def get_all_programs(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, gt=0, le=200),
    service: ProgramService = Depends(get_program_service),
):
    """Get all programs with pagination. Plan Editor Screen."""
    return service.getAllPrograms(offset, limit)


# ------------ Update Operations ----------
@router.put("/{program_id}", response_model=ProgramResponse)
def update_program(
    program_id: int,
    update_data: ProgramUpdate,
    service: ProgramService = Depends(get_program_service),
):
    """Update an existing program. Admin."""
    return service.updateProgram(program_id, update_data)


# ------------ Delete Operations ----------
@router.delete("/{program_id}", status_code=204)
def delete_program(
    program_id: int,
    service: ProgramService = Depends(get_program_service),
):
    """Delete a program by ID. Admin."""
    service.deleteProgram(program_id)


# ------------ Requirement Category Operations ----------
@router.post("/{program_id}/requirements", response_model=RequirementCategoryResponse, status_code=201)
def create_requirement_category(
    program_id: int,
    body: RequirementCategoryCreateBody,
    program_service: ProgramService = Depends(get_program_service),
    req_category_service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Create a new requirement category for a program."""
    program_service.getProgramById(program_id)
    category_data = RequirementCategoryCreate(program_id=program_id, **body.model_dump())
    return req_category_service.createCategory(category_data)


@router.get("/{program_id}/requirements", response_model=List[RequirementCategoryWithCourses])
def get_program_requirements(
    program_id: int,
    program_service: ProgramService = Depends(get_program_service),
    req_category_service: RequirementCategoryService = Depends(get_req_category_service),
    course_service: CourseService = Depends(get_course_service),
):
    """Get all requirement categories with their courses for a program. Plan Editor Screen."""
    program_service.getProgramById(program_id)

    categories = req_category_service.getCategoriesByProgramId(program_id)

    result = []
    for cat in categories:
        course_ids = req_category_service.getCoursesForCategory(cat.id)
        courses = course_service.getCoursesByIds(course_ids)

        result.append(RequirementCategoryWithCourses(
            id=cat.id,
            program_id=cat.program_id,
            name=cat.name,
            required_credits=cat.required_credits,
            courses=courses,
        ))

    return result