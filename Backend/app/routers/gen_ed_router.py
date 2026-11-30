"""
Gen Ed Router Module

API endpoints for general education and bachelor's degree requirements.
"""

from typing import List
from fastapi import APIRouter, Depends

from app.dependencies import get_gen_ed_service
from app.schemas.gen_ed import GenEdRequirementResponse
from app.services.gen_ed_service import GenEdService


router = APIRouter()


@router.get("/requirements", response_model=List[GenEdRequirementResponse], status_code=200,
            description="Lists gen-ed and bachelor's degree requirements with the courses that satisfy each")
def get_gen_ed_requirements(service: GenEdService = Depends(get_gen_ed_service)):
    return service.get_requirements()
