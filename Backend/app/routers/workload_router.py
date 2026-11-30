"""
Workload Router Module

Course workload signals: students' difficulty ratings, averaged.
"""

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.core.auth import get_current_user
from app.core.database import get_session
from app.models.schema import User
from app.schemas.workload import CourseRatingRequest, CourseWorkloadResponse
from app.services.workload_service import WorkloadService

router = APIRouter(prefix="/workload", tags=["workload"])


def get_workload_service(session: Session = Depends(get_session)) -> WorkloadService:
    return WorkloadService(session)


@router.get("/",
            response_model=list[CourseWorkloadResponse],
            description="How demanding each course is, from student ratings (or estimated from its level)")
def get_workload(
    course_ids: list[int] = Query(max_length=500),
    current_user: User = Depends(get_current_user),
    service: WorkloadService = Depends(get_workload_service),
):
    return service.get_workload(course_ids, current_user.id)


@router.put("/{course_id}/rating",
            response_model=CourseWorkloadResponse,
            description="Sets the signed-in student's rating of a course")
def rate_course(
    course_id: int,
    body: CourseRatingRequest,
    current_user: User = Depends(get_current_user),
    service: WorkloadService = Depends(get_workload_service),
):
    return service.rate(course_id, current_user.id, body.difficulty, body.hours_per_week)


@router.delete("/{course_id}/rating",
               response_model=CourseWorkloadResponse,
               description="Removes the signed-in student's rating of a course")
def clear_course_rating(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: WorkloadService = Depends(get_workload_service),
):
    return service.clear_rating(course_id, current_user.id)
