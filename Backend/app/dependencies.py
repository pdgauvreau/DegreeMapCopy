"""
Dependencies Module

Shared FastAPI dependency functions for injecting services into routers.
"""

from fastapi import Depends
from sqlmodel import Session

from app.core.database import get_session
from app.repositories.course_repository import CourseRepository
from app.repositories.program_repository import ProgramRepository
from app.repositories.user_repository import UserRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.services.course_service import CourseService
from app.services.gen_ed_service import GenEdService
from app.services.program_service import ProgramService
from app.services.user_service import UserService
from app.services.requirement_category_service import RequirementCategoryService
from app.services.access_service import AccessService


def get_course_service(session: Session = Depends(get_session)) -> CourseService:
    return CourseService(CourseRepository(session))


def get_gen_ed_service(session: Session = Depends(get_session)) -> GenEdService:
    return GenEdService(CourseRepository(session))


def get_program_service(session: Session = Depends(get_session)) -> ProgramService:
    return ProgramService(ProgramRepository(session))


def get_req_category_service(session: Session = Depends(get_session)) -> RequirementCategoryService:
    return RequirementCategoryService(RequirementCategoryRepository(session))

def get_user_service(session: Session = Depends(get_session),) -> UserService:
    return UserService(
        repository=UserRepository(session),
        course_repository=CourseRepository(session),
    )


def get_access_service(session: Session = Depends(get_session)) -> AccessService:
    return AccessService(session)

