"""
Annotation Service Module

Advisor notes on a student's plan. The student makes an advisor link (a signed
token, like the read-only share link but with its own scope); whoever holds it
can see the plan and leave notes on it, on the plan as a whole, a semester or
a course in a semester. Advisors don't have DegreeMap accounts, so a note
carries the name they give.
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from sqlmodel import Session, select

from app.core.config import settings
from app.exceptions.exceptions import EntityNotFoundException, UnprocessableContentException
from app.models.schema import Plan, PlanAnnotation, Semester, SemesterCourse

ADVISOR_SCOPE = "plan_advise"
ADVISOR_LINK_DAYS = 120   # about a semester


def make_advisor_token(plan_id: int) -> tuple[str, datetime]:
    expires_at = datetime.now(timezone.utc) + timedelta(days=ADVISOR_LINK_DAYS)
    token = jwt.encode({"sub": str(plan_id), "scope": ADVISOR_SCOPE, "exp": expires_at},
                       settings.share_token_secret, algorithm="HS256")
    return token, expires_at


def plan_id_from_advisor_token(token: str) -> int:
    """The plan an advisor link is for. Raises EntityNotFoundException if it's invalid or expired."""
    try:
        payload = jwt.decode(token, settings.share_token_secret, algorithms=["HS256"])
        if payload.get("scope") != ADVISOR_SCOPE:
            raise ValueError("wrong scope")
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise EntityNotFoundException("Advisor link", 0)


class AnnotationService:
    def __init__(self, session: Session):
        self.session = session

    def _owned_plan(self, plan_id: int, user_id: UUID) -> Plan:
        plan = self.session.get(Plan, plan_id)
        if plan is None or plan.user_id != user_id:
            raise EntityNotFoundException("Plan", plan_id)
        return plan

    def list_for_plan(self, plan_id: int) -> list[PlanAnnotation]:
        return list(self.session.exec(
            select(PlanAnnotation).where(PlanAnnotation.plan_id == plan_id).order_by(PlanAnnotation.created_at)
        ).all())

    # ── The student ──────────────────────────────────────────────────────
    def list_for_student(self, plan_id: int, user_id: UUID) -> list[PlanAnnotation]:
        self._owned_plan(plan_id, user_id)
        return self.list_for_plan(plan_id)

    def mark_seen(self, plan_id: int, user_id: UUID) -> None:
        self._owned_plan(plan_id, user_id)
        for note in self.list_for_plan(plan_id):
            if not note.seen_by_student:
                note.seen_by_student = True
                self.session.add(note)
        self.session.commit()

    def set_resolved(self, plan_id: int, annotation_id: int, resolved: bool, user_id: UUID) -> PlanAnnotation:
        self._owned_plan(plan_id, user_id)
        note = self.session.get(PlanAnnotation, annotation_id)
        if note is None or note.plan_id != plan_id:
            raise EntityNotFoundException("Annotation", annotation_id)
        note.resolved = resolved
        self.session.add(note)
        self.session.commit()
        self.session.refresh(note)
        return note

    def unseen_counts(self, user_id: UUID) -> list[dict]:
        """Per plan of the student's with new notes: how many."""
        rows = self.session.exec(
            select(PlanAnnotation.plan_id)
            .join(Plan, Plan.id == PlanAnnotation.plan_id)
            .where(Plan.user_id == user_id, PlanAnnotation.seen_by_student == False)  # noqa: E712
        ).all()
        counts: dict[int, int] = {}
        for plan_id in rows:
            counts[plan_id] = counts.get(plan_id, 0) + 1
        return [{"plan_id": plan_id, "count": count} for plan_id, count in counts.items()]

    # ── The advisor ──────────────────────────────────────────────────────
    def add(self, plan_id: int, semester_id: int | None, course_id: int | None, author_name: str, body: str) -> PlanAnnotation:
        author_name, body = author_name.strip(), body.strip()
        if not author_name or not body:
            raise UnprocessableContentException("empty_annotation", "A note needs your name and some text")
        if course_id is not None and semester_id is None:
            raise UnprocessableContentException("invalid_target", "A note on a course says which semester it's in")
        if semester_id is not None:
            semester = self.session.get(Semester, semester_id)
            if semester is None or semester.plan_id != plan_id:
                raise EntityNotFoundException("Semester", semester_id)
        if course_id is not None and self.session.get(SemesterCourse, (semester_id, course_id)) is None:
            raise EntityNotFoundException("Course", course_id)
        note = PlanAnnotation(plan_id=plan_id, semester_id=semester_id, course_id=course_id,
                              author_name=author_name[:80], body=body[:1000])
        self.session.add(note)
        self.session.commit()
        self.session.refresh(note)
        return note

    def delete(self, plan_id: int, annotation_id: int) -> None:
        note = self.session.get(PlanAnnotation, annotation_id)
        if note is None or note.plan_id != plan_id:
            raise EntityNotFoundException("Annotation", annotation_id)
        self.session.delete(note)
        self.session.commit()
