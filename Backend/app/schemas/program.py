"""
Program Schema module

Pydantic models for validating and serializing Program data across API requests and responses
"""

from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import ProgramType


class ProgramCreate(BaseModel):
    """Schema for program creation"""
    
    name: str = Field(min_length=1)
    type: ProgramType


class ProgramResponse(BaseModel):
    """Response shape for when the API sends program data back to the frontend"""
    
    id: int
    name: str
    type: ProgramType


class ProgramSearchParams(BaseModel):
    """Schema for program search query parameters"""
    
    query: str = Field(min_length=1)
    program_type: Optional[ProgramType] = Field(default=None)
    limit: int = Field(default=50, gt=0, le=200)
    

class ProgramUpdate(BaseModel):
    """Schema for partial program updates"""
    
    name: Optional[str] = Field(default=None, min_length=1)
    type: Optional[ProgramType] = None