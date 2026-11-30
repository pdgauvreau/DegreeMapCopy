"""
Instructor Router Module

Who recently taught a course, with their Rate My Professors ratings.
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.database import get_session
from app.schemas.instructor import InstructorResponse
from app.services.instructor_service import InstructorService

router = APIRouter(prefix="/courses", tags=["instructors"])


def get_instructor_service(session: Session = Depends(get_session)) -> InstructorService:
    return InstructorService(session)


@router.get("/{course_id}/instructors",
            response_model=list[InstructorResponse],
            description="The course's recent instructors (latest term first) and their Rate My Professors ratings")
def get_instructors(
    course_id: int,
    service: InstructorService = Depends(get_instructor_service),
):
    return service.get_instructors(course_id)
