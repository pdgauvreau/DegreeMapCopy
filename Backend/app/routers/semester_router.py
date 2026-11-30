from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from app.core.auth import get_current_user
from app.core.database import get_session
from app.dependencies import get_access_service
from app.models.schema import User
from app.services.access_service import AccessService
from app.repositories.semester_repository import SemesterRepository
from app.repositories.course_repository import CourseRepository
from app.services.semester_service import SemesterService
from app.exceptions.exceptions import EntityNotFoundException
from app.schemas.semester import (SemesterCreate, SemesterUpdateBody, SemesterResponse,
                                          SemesterWithCoursesResponse, SemesterUpdate,
                                          SemesterFullTimeUpdate, PrereqIssueResponse,
                                          TermWarningResponse, SemesterKindUpdate,
                                          PlaceholderCreate, SlotResponse, AbroadApprovalUpdate)


router = APIRouter(prefix="/semesters")

def get_semester_service(session: Session = Depends(get_session)) -> SemesterService:
    return SemesterService(SemesterRepository(session), CourseRepository(session))


@router.post("/",
             response_model=SemesterResponse,
             status_code=201,
             description="Creates a new semester in a plan")
def create_semester(semester_data: SemesterCreate, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.plan(semester_data.plan_id, current_user.id)
    return service.create_semester(semester_data)


@router.get("/",
            response_model=list[SemesterWithCoursesResponse],
            status_code=200,
            description="Retrieves all semesters for a plan")
def get_semesters_by_plan_id(plan_id: int, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.plan(plan_id, current_user.id)
    return service.get_semesters_with_courses(plan_id)


@router.get("/prereq-issues",
            response_model=list[PrereqIssueResponse],
            status_code=200,
            description="Lists planned courses whose prerequisites aren't met in a plan")
def get_prereq_issues(plan_id: int, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.plan(plan_id, current_user.id)
    return service.get_prereq_issues(plan_id)


@router.get("/term-warnings",
            response_model=list[TermWarningResponse],
            status_code=200,
            description="Lists planned courses placed in a term they usually aren't offered")
def get_term_warnings(plan_id: int, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.plan(plan_id, current_user.id)
    return service.get_term_warnings(plan_id)


@router.put("/{semester_id}",
            response_model=SemesterResponse,
            status_code=200,
            description="Updates semester details")
def update_semester(semester_id: int, body: SemesterUpdateBody, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    access.plan(body.plan_id, current_user.id)   # and it can't be moved into someone else's plan
    semester_data = SemesterUpdate(id=semester_id, **body.model_dump())
    return service.update_semester(semester_data)


@router.patch("/{semester_id}/full-time",
              response_model=SemesterResponse,
              status_code=200,
              description="Marks a semester as full time or part time")
def set_semester_full_time(semester_id: int, body: SemesterFullTimeUpdate, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    return service.set_full_time(semester_id, body.is_full_time)


@router.patch("/{semester_id}/kind",
              response_model=SemesterResponse,
              status_code=200,
              description="Makes a semester regular, study abroad or a gap (no classes), with an optional note")
def set_semester_kind(semester_id: int, body: SemesterKindUpdate, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    return service.set_kind(semester_id, body.kind, body.note)


@router.post("/{semester_id}/placeholders",
             response_model=SlotResponse,
             status_code=201,
             description="Adds placeholder credits to a study abroad semester, e.g. 'Abroad elective', 3")
def add_placeholder(semester_id: int, body: PlaceholderCreate, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    return service.add_placeholder(semester_id, body.label, body.credits)


@router.delete("/{semester_id}",
               status_code=204,
               description="Removes a semester")
def delete_semester(semester_id: int, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    deleted = service.delete_semester(semester_id)
    if not deleted:
        raise EntityNotFoundException(entity_name="Semester", entity_id=semester_id)


@router.put("/{semester_id}/courses/{course_id}",
            status_code=204,
            description="Places a course in a semester. ignore_prereqs=true skips the "
                        "prerequisite check (user override).")
def add_course_to_semester(semester_id: int, course_id: int, ignore_prereqs: bool = False,
                           service: SemesterService = Depends(get_semester_service),
                           current_user: User = Depends(get_current_user),
                           access: AccessService = Depends(get_access_service)):
    access.semester(semester_id, current_user.id)
    service.add_course_to_semester(semester_id, course_id, ignore_prereqs=ignore_prereqs)


@router.put("/{semester_id}/courses/{course_id}/move",
            status_code=204,
            description="Moves a planned course from from_semester_id into this semester. "
                        "ignore_prereqs=true skips the prerequisite check (user override).")
def move_course_to_semester(semester_id: int, course_id: int, from_semester_id: int, ignore_prereqs: bool = False,
                            service: SemesterService = Depends(get_semester_service),
                            current_user: User = Depends(get_current_user),
                            access: AccessService = Depends(get_access_service)):
    access.semester(semester_id, current_user.id)
    access.semester(from_semester_id, current_user.id)
    service.move_course_to_semester(from_semester_id, semester_id, course_id, ignore_prereqs=ignore_prereqs)


@router.patch("/{semester_id}/courses/{course_id}/approval",
              status_code=204,
              description="Marks a course in a study abroad semester as approved by the study abroad office, or not yet")
def set_abroad_approval(semester_id: int, course_id: int, body: AbroadApprovalUpdate,
    service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    service.set_abroad_approved(semester_id, course_id, body.approved)


@router.delete("/{semester_id}/courses/{course_id}",
               status_code=204,
               description="Removes a course from a semester")
def remove_course_from_semester(semester_id: int, course_id: int, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    service.remove_course_from_semester(semester_id, course_id)


@router.get("/{semester_id}/courses",
            response_model=list[int],
            status_code=200,
            description="Retrieves all courses in a semester")
def get_courses_for_semester(semester_id: int, service: SemesterService = Depends(get_semester_service),
    current_user: User = Depends(get_current_user),
    access: AccessService = Depends(get_access_service),
):
    access.semester(semester_id, current_user.id)
    return service.get_courses_for_semester(semester_id)