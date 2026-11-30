from fastapi import APIRouter, Depends
from app.core.auth import get_current_user
from app.models.schema import User
from app.services.user_service import UserService
from app.schemas.course import CourseResponse
from app.schemas.user import UserResponse
from app.dependencies import get_user_service


router = APIRouter(prefix="/users")

@router.get("/me",
            status_code=200,
            response_model=UserResponse,
            description="get the current authenticated user's profile")
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/me/completed-courses",
            status_code=200,
            response_model=list[CourseResponse],
            description="get the list of courses completed by the current user")
def get_completed_courses(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return service.get_completed_courses(current_user.id)

@router.post("/me/completed-courses/{course_id}",
            status_code=204,
            description="adds a course to the current user's list of completed courses")
def add_completed_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    service.add_completed_course(current_user.id, course_id)

@router.delete("/me/completed-courses/{course_id}",
               status_code=204,
               description="removes a course from the current user's list of completed courses")
def remove_completed_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    service.remove_completed_course(current_user.id, course_id)

@router.get("/me/transfer-credits",
            status_code=200,
            response_model=list[CourseResponse],
            description="get the courses the current user has transfer credit for (also AP, IB, concurrent enrollment)")
def get_transfer_credits(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return service.get_transfer_courses(current_user.id)

@router.put("/me/transfer-credits/{course_id}",
            status_code=204,
            description="records transfer credit for a course for the current user")
def add_transfer_credit(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    service.add_transfer_credit(current_user.id, course_id)

@router.delete("/me/transfer-credits/{course_id}",
               status_code=204,
               description="removes the current user's transfer credit for a course")
def remove_transfer_credit(
    course_id: int,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    service.remove_transfer_credit(current_user.id, course_id)
