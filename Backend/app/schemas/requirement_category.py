"""
RequirementCategory Schema module

Pydantic models for validating and serializing RequirementCategory data
across API requests and responses.
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.course import CourseResponse


class RequirementCategoryCreateBody(BaseModel):
    """Request body for creating a requirement category (program_id comes from path)"""

    name: str = Field(min_length=1)
    required_credits: float = Field(gt=0)


class RequirementCategoryCreate(BaseModel):
    """Schema for creating a new requirement category"""

    program_id: int
    name: str = Field(min_length=1)
    required_credits: float = Field(gt=0)


class RequirementCategoryResponse(BaseModel):
    """Response shape for when the API sends requirement category data back to the frontend"""

    id: int
    program_id: int
    name: str
    required_credits: float


class RequirementCategoryWithCourses(RequirementCategoryResponse):
    """Response shape for a requirement category with its associated courses"""

    courses: List[CourseResponse] = []
    
class RequirementCategoryUpdate(BaseModel):
    """Schema for partial requirement category updates"""
    
    name: Optional[str] = Field(default=None, min_length=1)
    required_credits: Optional[float] = Field(default=None, gt=0)