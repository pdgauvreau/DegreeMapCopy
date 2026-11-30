"""
Annotation Router Module

Advisor notes on a plan: the student's advisor link, the advisor's view of the
plan (no sign-in, the link is the access), and the notes themselves.

Included before plan_router, so /plans/annotations/... and /plans/advise/...
aren't read as /plans/{plan_id}.
"""

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.auth import get_current_user
from app.core.database import get_session
from app.models.schema import User
from app.routers.plan_router import get_plan_service
from app.schemas.annotation import AnnotationCreate, AnnotationResolve, AnnotationResponse, UnseenAnnotationCount
from app.services.annotation_service import AnnotationService, make_advisor_token, plan_id_from_advisor_token
from app.services.plan_service import PlanService

router = APIRouter(prefix="/plans", tags=["annotations"])


def get_annotation_service(session: Session = Depends(get_session)) -> AnnotationService:
    return AnnotationService(session)


# ── The student ─────────────────────────────────────────────────────────
@router.get("/annotations/unseen",
            response_model=list[UnseenAnnotationCount],
            description="For each of the student's plans with new advisor notes, how many")
def get_unseen_counts(
    current_user: User = Depends(get_current_user),
    service: AnnotationService = Depends(get_annotation_service),
):
    return service.unseen_counts(current_user.id)


@router.post("/{plan_id}/advisor-link", description="Makes a link an advisor can use to see the plan and leave notes")
def create_advisor_link(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    plans: PlanService = Depends(get_plan_service),
):
    plans.get_plan_by_id(plan_id, current_user.id)
    token, expires_at = make_advisor_token(plan_id)
    return {"token": token, "expires_at": expires_at}


@router.get("/{plan_id}/annotations", response_model=list[AnnotationResponse],
            description="The advisor notes on one of the student's plans")
def get_annotations(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: AnnotationService = Depends(get_annotation_service),
):
    return service.list_for_student(plan_id, current_user.id)


@router.post("/{plan_id}/annotations/seen", status_code=204,
             description="Marks the plan's advisor notes as seen by the student")
def mark_annotations_seen(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    service: AnnotationService = Depends(get_annotation_service),
):
    service.mark_seen(plan_id, current_user.id)


@router.patch("/{plan_id}/annotations/{annotation_id}", response_model=AnnotationResponse,
              description="Marks an advisor note done, or not")
def resolve_annotation(
    plan_id: int,
    annotation_id: int,
    body: AnnotationResolve,
    current_user: User = Depends(get_current_user),
    service: AnnotationService = Depends(get_annotation_service),
):
    return service.set_resolved(plan_id, annotation_id, body.resolved, current_user.id)


# ── The advisor (the link is the access) ────────────────────────────────
@router.get("/advise/{token}", description="The plan behind an advisor link, with its notes")
def get_advised_plan(
    token: str,
    plans: PlanService = Depends(get_plan_service),
    service: AnnotationService = Depends(get_annotation_service),
):
    plan_id = plan_id_from_advisor_token(token)
    shared = plans.get_shared_plan(plan_id)
    notes = [AnnotationResponse.model_validate(n).model_dump() for n in service.list_for_plan(plan_id)]
    return {**shared, "annotations": notes}


@router.post("/advise/{token}/annotations", response_model=AnnotationResponse, status_code=201,
             description="Leaves a note on the plan, a semester, or a course in a semester")
def add_annotation(
    token: str,
    body: AnnotationCreate,
    service: AnnotationService = Depends(get_annotation_service),
):
    return service.add(plan_id_from_advisor_token(token), body.semester_id, body.course_id, body.author_name, body.body)


@router.delete("/advise/{token}/annotations/{annotation_id}", status_code=204, description="Deletes a note")
def delete_annotation(
    token: str,
    annotation_id: int,
    service: AnnotationService = Depends(get_annotation_service),
):
    service.delete(plan_id_from_advisor_token(token), annotation_id)
