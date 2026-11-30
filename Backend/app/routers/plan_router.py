from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from app.core.database import get_session
from app.core.auth import get_current_user
from app.models.schema import User
from app.schemas.plan import PlanCreate, PlanResponse, PlanTemplateResponse, RequirementCategoryProgressResponse
from app.repositories.plan_repository import PlanRepository
from app.services.plan_service import PlanService
from app.exceptions.exceptions import EntityNotFoundException
from app.repositories.course_repository import CourseRepository
from app.repositories.semester_repository import SemesterRepository
from app.repositories.user_repository import UserRepository
from app.repositories.plan_template_repository import PlanTemplateRepository
from app.repositories.requirement_category_repository import (
    RequirementCategoryRepository,
)
import jwt
from datetime import datetime, timedelta, timezone
from app.core.config import settings
from app.schemas.plan_generation import ApplyGeneratedPlanRequest, GeneratePlanRequest, GeneratePlanResponse
from app.services.plan_generation_service import PlanGenerationService
router = APIRouter(prefix="/plans")



def get_plan_service(
    session: Session = Depends(get_session),
) -> PlanService:
    return PlanService(
        repository=PlanRepository(session),
        requirement_category_repository=(
            RequirementCategoryRepository(session)
        ),
        semester_repository=SemesterRepository(session),
        user_repository=UserRepository(session),
        course_repository=CourseRepository(session),
        plan_template_repository=PlanTemplateRepository(session),
    )


def get_plan_generation_service(
    session: Session = Depends(get_session),
) -> PlanGenerationService:
    return PlanGenerationService(
        plan_repository=PlanRepository(session),
        requirement_category_repository=RequirementCategoryRepository(session),
        semester_repository=SemesterRepository(session),
        user_repository=UserRepository(session),
        course_repository=CourseRepository(session),
    )


@router.post("/{plan_id}/generate",
             response_model=GeneratePlanResponse,
             status_code=200,
             description="Suggests complete degree plans for the plan's programs and the student's completed courses, "
                         "within a graduation timeline. Nothing is saved.")
def generate_plans(
    plan_id: int,
    request: GeneratePlanRequest,
    current_user: User = Depends(get_current_user),
    service: PlanGenerationService = Depends(get_plan_generation_service),
):
    return service.generate(plan_id, current_user.id, request)


@router.post("/{plan_id}/generate/apply",
             response_model=PlanResponse,
             status_code=201,
             description="Saves a generated plan as a new plan with the same programs")
def apply_generated_plan(
    plan_id: int,
    request: ApplyGeneratedPlanRequest,
    current_user: User = Depends(get_current_user),
    service: PlanGenerationService = Depends(get_plan_generation_service),
):
    return service.apply(plan_id, current_user.id, request)


@router.post("/{plan_id}/share-link")
def create_share_link(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    service.get_plan_by_id(plan_id, current_user.id)

    expires_at = datetime.now(timezone.utc) + timedelta(days=30)

    payload = {
        "sub": str(plan_id),
        "scope": "plan_share",
        "exp": expires_at,
    }

    token = jwt.encode(
        payload,
        settings.share_token_secret,
        algorithm="HS256",
    )

    return {
        "token": token,
        "expires_at": expires_at,
    }


@router.get(
    "/shared/{token}",
    status_code=200,
    description="Retrieves a read-only plan from a valid share link",
)
@router.get("/shared/{token}")
def get_shared_plan(
    token: str,
    service: PlanService = Depends(get_plan_service),
):
    try:
        payload = jwt.decode(
            token,
            settings.share_token_secret,
            algorithms=["HS256"],
        )

        if payload.get("scope") != "plan_share":
            raise HTTPException(
                status_code=404,
                detail="Shared plan not found",
            )

        plan_id = int(payload["sub"])

    except (
        jwt.ExpiredSignatureError,
        jwt.InvalidTokenError,
        KeyError,
        ValueError,
    ):
        raise HTTPException(
            status_code=404,
            detail="Shared plan not found",
        )

    return service.get_shared_plan(plan_id)



@router.post("/",
    response_model=PlanResponse,
    status_code=201,
    description="Creates a new degree plan"
)
def create_plan(
    plan_data: PlanCreate,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.create_plan(plan_data, current_user.id)


# Declared before /{plan_id} so "templates" is not parsed as a plan id.
@router.get("/templates",
            response_model=list[PlanTemplateResponse],
            status_code=200,
            description="Lists the suggested semester-by-semester plans a new plan can start from")
def get_plan_templates(service: PlanService = Depends(get_plan_service)):
    return service.get_plan_templates()


@router.get("/",
            response_model=list[PlanResponse],
            status_code=200,
            description="Retrieves all plans for the current user")
def get_plans_by_user_id(
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.get_plans_by_user_id(current_user.id)


@router.get("/{plan_id}",
            response_model=PlanResponse,
            status_code=200,
            description="Retrieves a plan specified by plan_id")
def get_plan_by_id(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.get_plan_by_id(plan_id, current_user.id)


@router.put("/{plan_id}",
            response_model=PlanResponse,
            status_code=200,
            description="Sets the new name for a plan specified by plan_id")
def update_plan_name(
    plan_id: int,
    new_name: str,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.update_plan_name(plan_id, new_name, current_user.id)


@router.delete("/{plan_id}", status_code=204, description="Deletes the specified plan")
def delete_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    deleted = service.delete_plan(plan_id, current_user.id)
    if not deleted:
        raise EntityNotFoundException(entity_name="Plan", entity_id=plan_id)



@router.put("/{plan_id}/programs/{program_id}",
             status_code=204,
             description="adds a program to a plan")
def add_program_to_plan(
    plan_id: int,
    program_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    service.add_program_to_plan(plan_id, program_id, current_user.id)


@router.delete("/{plan_id}/programs/{program_id}", status_code=204, description="Removes a program from a plan")
def remove_program_from_plan(
    plan_id: int,
    program_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    removed = service.remove_program_from_plan(plan_id, program_id, current_user.id)
    if not removed:
        raise EntityNotFoundException(entity_name="Plan", entity_id=plan_id)


@router.get("/{plan_id}/programs",
            response_model=list[int],
            status_code=200,
            description="Retrieves all programs for a plan")
def get_programs_for_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.get_programs_for_plan(plan_id, current_user.id)

@router.get(
    "/{plan_id}/requirement-progress",
    response_model=list[RequirementCategoryProgressResponse],
    status_code=200,
    description="Calculates progress for each requirement category",
)
def get_requirement_categories_progress(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.calculate_requirement_categories_progress(
        plan_id, current_user.id
    )


@router.get("/{plan_id}/unscheduled",
            response_model=list[int],
            status_code=200,
            description="Lists the courses in the plan's Unscheduled holding tray (from removed semesters)")
def get_unscheduled_courses(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.get_unscheduled_courses(plan_id, current_user.id)


@router.delete("/{plan_id}/unscheduled/{course_id}",
               status_code=204,
               description="Removes a course from the plan's Unscheduled holding tray, and so from the plan")
def remove_unscheduled_course(
    plan_id: int,
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    service.remove_unscheduled_course(plan_id, course_id, current_user.id)


@router.post("/{plan_id}/duplicate",
             response_model=PlanResponse,
             status_code=201,
             description="Copies a plan (semesters, courses, programs, open slots, unscheduled courses) as '<name> (copy)'")
def duplicate_plan(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: PlanService = Depends(get_plan_service),
):
    return service.duplicate_plan(plan_id, current_user.id)
