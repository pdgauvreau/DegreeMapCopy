"""
Course Schema module

Pydantic models for validating and serializing Course data across API requests and responses
"""

from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

class CourseCreate(BaseModel):
    """Schema for course creation"""
    
    department: str = Field(min_length=1, max_length=10)
    course_number: int = Field(gt=0)
    name: str = Field(min_length=1)
    credits: float = Field(gt=0)
    description: str = ""
    

class CourseResponse(BaseModel):
    """Response shape for when the API sends course data back to the frontend (output)"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    department: str
    course_number: int
    name: str
    credits: float
    description: str
    terms_offered: Optional[str] = None
    
    
class PrereqGroup(BaseModel):
    """One prerequisite requirement: any one of `courses` satisfies it (output)"""
    courses: List[str]
    corequisite: bool = False


class CourseWithPrereqs(CourseResponse):
    """Schema for returning a course with its list of prerequisites (output)"""
    prerequisites: List[CourseResponse] = []
    # The same prerequisites as requirements: every group is needed, any course within one
    prerequisite_groups: List[PrereqGroup] = []
    
    
class CourseSearchParams(BaseModel):
    """Schema for course search query parameters"""
    
    query: str = Field(min_length=1)
    department: Optional[str] = Field(default=None)
    limit: int = Field(default=50, gt=0, le=200)
    
    
class CourseUpdate(BaseModel):
    """Schema for partial course updates"""
    
    department: Optional[str] = Field(default=None, min_length=1, max_length=10)
    course_number: Optional[int] = Field(default=None, gt=0)
    name: Optional[str] = Field(default=None, min_length=1)
    credits: Optional[float] = Field(default=None, gt=0)
    description: Optional[str] = None
    
