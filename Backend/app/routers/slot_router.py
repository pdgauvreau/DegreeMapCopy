"""
Slot Router Module

API endpoints for open slots in a plan ("Gen Ed (DV)", "CS Elective"):
the courses that can fill one, filling it, and dismissing it.
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.auth import get_current_user
from app.core.database import get_session
from app.dependencies import get_access_service
from app.models.schema import User
from app.services.access_service import AccessService
from app.repositories.course_repository import CourseRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.requirement_category_repository import RequirementCategoryRepository
from app.repositories.semester_repository import SemesterRepository
from app.schemas.slot import SlotOptionsResponse
from app.services.semester_service import SemesterService
from app.services.slot_service import SlotService


router = APIRouter(prefix="/slots", tags=["slots"])


def get_slot_service(session: Session = Depends(get_session)) -> SlotService:
    semester_repository = SemesterRepository(session)
    course_repository = CourseRepository(session)
    return SlotService(
        repository=semester_repository,
        course_repository=course_repository,
        plan_repository=PlanRepository(session),
        requirement_category_repository=RequirementCategoryRepository(session),
        semester_service=SemesterService(semester_repository, course_repository),
    )


@router.get("/{slot_id}/options",
            response_model=SlotOptionsResponse,
            status_code=200,
            description="Lists the courses that can fill an open slot, leaving out those already in the plan")
def get_slot_options(slot_id: int, service: SlotService = Depends(get_slot_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.slot(slot_id, current_user.id)
    return service.get_options(slot_id)


@router.put("/{slot_id}/course/{course_id}",
            status_code=204,
            description="Fills an open slot with a course, placed in the slot's semester. "
                        "ignore_prereqs=true is the student's \"I meet this course's prerequisites\".")
def fill_slot(slot_id: int, course_id: int, ignore_prereqs: bool = False,
              service: SlotService = Depends(get_slot_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.slot(slot_id, current_user.id)
    service.fill(slot_id, course_id, ignore_prereqs=ignore_prereqs)


@router.delete("/{slot_id}",
               status_code=204,
               description="Dismisses an open slot the student won't fill")
def delete_slot(slot_id: int, service: SlotService = Depends(get_slot_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.slot(slot_id, current_user.id)
    service.delete(slot_id)
