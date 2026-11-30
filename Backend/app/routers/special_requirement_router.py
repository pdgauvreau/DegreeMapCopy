"""
Special Requirement Router Module

Honors Program and experiential learning requirements, shown in their own
section of the plan editor sidebar.
"""

from typing import List
from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.database import get_session
from app.schemas.gen_ed import SpecialRequirementResponse
from app.services.special_requirement_service import SpecialRequirementService

router = APIRouter(prefix="/special-requirements", tags=["special-requirements"])


def get_special_requirement_service(session: Session = Depends(get_session)) -> SpecialRequirementService:
    return SpecialRequirementService(session)


@router.get("/", response_model=List[SpecialRequirementResponse], status_code=200,
            description="Lists Honors and experiential learning requirements with the courses that satisfy each")
def get_special_requirements(service: SpecialRequirementService = Depends(get_special_requirement_service)):
    return service.get_requirements()
