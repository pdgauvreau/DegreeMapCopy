"""
RequirementCategory Router Module

API endpoints for RequirementCategory operations.
"""

from fastapi import APIRouter, Depends, Query
from typing import List

from app.services.requirement_category_service import RequirementCategoryService
from app.schemas.requirement_category import (
    RequirementCategoryResponse,
    RequirementCategoryUpdate,
)
from app.dependencies import get_req_category_service


router = APIRouter()


# ------------ Read Operations ----------
@router.get("/", response_model=List[RequirementCategoryResponse])
def get_all_categories(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, gt=0, le=200),
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Get all requirement categories with pagination."""
    return service.getAllCategories(offset, limit)


@router.get("/{category_id}", response_model=RequirementCategoryResponse)
def get_category(
    category_id: int,
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Get a single requirement category by ID."""
    return service.getCategoryById(category_id)


# ------------ Update Operations ----------
@router.put("/{category_id}", response_model=RequirementCategoryResponse)
def update_category(
    category_id: int,
    update_data: RequirementCategoryUpdate,
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Update a requirement category's name or required credits."""
    return service.updateCategory(category_id, update_data)


# ------------ Delete Operations ----------
@router.delete("/{category_id}", status_code=204)
def delete_category(
    category_id: int,
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Delete a requirement category by ID."""
    service.deleteCategory(category_id)


# ------------ Course Association Operations ----------
@router.get("/{category_id}/courses", response_model=List[int])
def get_courses_for_category(
    category_id: int,
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Get all course IDs associated with a requirement category."""
    return service.getCoursesForCategory(category_id)


@router.put("/{category_id}/courses/{course_id}", status_code=204)
def add_course_to_category(
    category_id: int,
    course_id: int,
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Add a course to a requirement category."""
    service.addCourseToCategory(category_id, course_id)


@router.delete("/{category_id}/courses/{course_id}", status_code=204)
def remove_course_from_category(
    category_id: int,
    course_id: int,
    service: RequirementCategoryService = Depends(get_req_category_service),
):
    """Remove a course from a requirement category."""
    service.removeCourseFromCategory(category_id, course_id)
