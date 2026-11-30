"""
Workload Service Module

How demanding a course is, from DegreeMap students' own ratings: average
difficulty (1-5) and hours per week outside class. A course nobody has rated
yet gets an estimate from its level (a 1000-level course is lighter than a
5000-level one), marked as such so the page can say it isn't from students.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import func
from sqlmodel import Session, select

from app.exceptions.exceptions import EntityNotFoundException
from app.models.schema import Course, CourseRating

# Estimated difficulty by course level (thousands digit), when there are no ratings
LEVEL_ESTIMATE = {1: 2.0, 2: 2.5, 3: 3.0, 4: 3.5}
GRADUATE_ESTIMATE = 4.0


def estimate_difficulty(course_number: int) -> float:
    return LEVEL_ESTIMATE.get(course_number // 1000, GRADUATE_ESTIMATE if course_number >= 5000 else 2.0)


class WorkloadService:
    def __init__(self, session: Session):
        self.session = session

    def get_workload(self, course_ids: list[int], user_id: UUID) -> list[dict]:
        """One entry per known course: its students' average, or an estimate."""
        if not course_ids:
            return []
        courses = self.session.exec(select(Course).where(Course.id.in_(course_ids))).all()
        aggregates = {
            row[0]: row[1:]
            for row in self.session.exec(
                select(CourseRating.course_id, func.avg(CourseRating.difficulty), func.avg(CourseRating.hours_per_week),
                       func.count())
                .where(CourseRating.course_id.in_(course_ids))
                .group_by(CourseRating.course_id)
            ).all()
        }
        mine = {
            r.course_id: r
            for r in self.session.exec(
                select(CourseRating).where(CourseRating.user_id == user_id, CourseRating.course_id.in_(course_ids))
            ).all()
        }
        result = []
        for course in courses:
            avg_difficulty, avg_hours, count = aggregates.get(course.id, (None, None, 0))
            own = mine.get(course.id)
            result.append({
                "course_id": course.id,
                "difficulty": round(float(avg_difficulty), 1) if count else estimate_difficulty(course.course_number),
                "hours_per_week": round(float(avg_hours), 1) if avg_hours is not None else None,
                "rating_count": count,
                "estimated": count == 0,
                "my_difficulty": own.difficulty if own else None,
                "my_hours_per_week": own.hours_per_week if own else None,
            })
        return result

    def rate(self, course_id: int, user_id: UUID, difficulty: int, hours_per_week: int | None) -> dict:
        if self.session.get(Course, course_id) is None:
            raise EntityNotFoundException("Course", course_id)
        rating = self.session.get(CourseRating, (user_id, course_id))
        if rating is None:
            rating = CourseRating(user_id=user_id, course_id=course_id, difficulty=difficulty)
        rating.difficulty = difficulty
        rating.hours_per_week = hours_per_week
        rating.updated_at = datetime.now()
        self.session.add(rating)
        self.session.commit()
        return self.get_workload([course_id], user_id)[0]

    def clear_rating(self, course_id: int, user_id: UUID) -> dict:
        rating = self.session.get(CourseRating, (user_id, course_id))
        if rating is not None:
            self.session.delete(rating)
            self.session.commit()
        found = self.get_workload([course_id], user_id)
        if not found:
            raise EntityNotFoundException("Course", course_id)
        return found[0]
