from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import create_db_and_tables
from app.models.schema import *
from app.routers.course_router import router as course_router
from app.routers.gen_ed_router import router as gen_ed_router
from app.routers.program_router import router as program_router
from app.routers.plan_router import router as plan_router
from app.routers.semester_router import router as semester_router
from app.routers.requirement_category_router import router as req_category_router
from app.routers.user_router import router as user_router
from app.routers.slot_router import router as slot_router
from app.routers.workload_router import router as workload_router
from app.routers.annotation_router import router as annotation_router
from app.routers.special_requirement_router import router as special_requirement_router
from app.routers.instructor_router import router as instructor_router
from app.exceptions.exceptions import BadRequestException
from fastapi.responses import JSONResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)

@app.exception_handler(BadRequestException)
async def bad_request_handler(request: Request, exc: BadRequestException):
    return exc.response()

@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": "internal_error", "message": "An unexpected error occurred"})

app.add_middleware(
    CORSMiddleware,
    # The deployed frontend, from FRONTEND_ORIGINS in .env
    allow_origins=[o.strip().rstrip("/") for o in settings.frontend_origins.split(",") if o.strip()],
    # The frontend on any local port: Vite moves to 5174, 5175... when 5173 is taken
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(course_router, prefix="/courses", tags=["courses"])
app.include_router(program_router, prefix="/programs", tags=["programs"])
app.include_router(gen_ed_router, prefix="/gen-ed", tags=["gen-ed"])
# Before plan_router: its /plans/{plan_id} would otherwise catch /plans/annotations/...
app.include_router(annotation_router)
app.include_router(plan_router)
app.include_router(semester_router)
app.include_router(req_category_router, prefix="/requirement-categories", tags=["requirement-categories"])
app.include_router(user_router)
app.include_router(slot_router)
app.include_router(workload_router)
app.include_router(special_requirement_router)
app.include_router(instructor_router)

@app.get("/")
async def root():
    return {"message": "Hello world"}