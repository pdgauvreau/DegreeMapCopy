"""Database table models."""

from datetime import datetime
from typing import ClassVar
from uuid import UUID, uuid4
from sqlmodel import Field, Relationship, SQLModel
from sqlalchemy import JSON, Column, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from app.models.enums import ProgramType, Term

# text[] in Postgres; JSON elsewhere so the SQLite test database can hold it.
TextArray = JSON().with_variant(ARRAY(Text), "postgresql")

##------------------------Junction Tables------------------------##
class SemesterCourse(SQLModel, table=True):
    """Semester course table.

        Each row represents a course in a semester.

        Fields:
            semester_id (int): primary key and id of the semester
            course_id (int): primary key and id of the course
            prereqs_confirmed (bool): the student confirmed they meet this course's
                prerequisites ("I meet this course's prerequisites"), so they aren't
                checked, and they count as met for courses from this semester on
            abroad_approved (bool): in a study abroad semester, the student's
                equivalency has been approved by the study abroad office

        Relationships:
            semester: the semester the course is in
            course: the course in the semester
    """
    __tablename__: ClassVar[str] = "semester_courses"

    semester_id: int = Field(
        foreign_key="semesters.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    course_id: int = Field(
        foreign_key="courses.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    prereqs_confirmed: bool = Field(
        default=False,
        sa_column_kwargs={"server_default": "false"},
    )
    abroad_approved: bool = Field(
        default=False,
        sa_column_kwargs={"server_default": "false"},
    )

class RequirementCategoryCourse(SQLModel, table=True):
    """Requirement category course table.

        Each row represents a course in a requirement category.

        Fields:
            requirement_category_id (int): primary key and id of the requirement category
            course_id (int): primary key and id of the course

        Relationships:
            requirement_category: the requirement category the course is in
            course: the course in the requirement category
    """
    __tablename__: ClassVar[str] = "requirement_category_courses"

    requirement_category_id: int = Field(
        foreign_key="requirement_categories.id",
        primary_key=True,
        ondelete="CASCADE",
    )
    course_id: int = Field(
        foreign_key="courses.id",
        primary_key=True,
        ondelete="CASCADE"
    )

class CompletedCourse(SQLModel, table=True):
    """Completed courses table.

    Each row represents a course a user has completed.

    Fields:
        user_id (UUID): primary key and id of the user
        course_id (int): primary key and id of the course

    Relationships:
        user: the user who completed the course
        course: the course that was completed
    """
    __tablename__: ClassVar[str] = "completed_courses"

    user_id: UUID = Field(
        foreign_key="users.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    course_id: int = Field(
        foreign_key="courses.id",
        primary_key=True,
        ondelete="CASCADE"
    )

class TransferCredit(SQLModel, table=True):
    """Transfer credit table.

    Each row is a course a user already has credit for from outside their plans
    -- transfer credit, AP, IB, concurrent enrollment. It counts as completed in
    every one of their plans: toward requirements, the degree's credits, and
    prerequisites in any semester.

    Fields:
        user_id (UUID): primary key and id of the user
        course_id (int): primary key and id of the course
    """
    __tablename__: ClassVar[str] = "transfer_credits"

    user_id: UUID = Field(
        foreign_key="users.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    course_id: int = Field(
        foreign_key="courses.id",
        primary_key=True,
        ondelete="CASCADE"
    )

class PlanProgram(SQLModel, table=True):
    """Plan programs table.

    Each row represents a program selected for a plan.

    Fields:
        plan_id (int): primary key and id of the plan
        program_id (int): primary key and id of the program

     Relationships:
        plan: the plan the programs are in
        program: the major/minor/etc in a plan
    """
    __tablename__: ClassVar[str] = "plan_programs"

    plan_id: int = Field(
        foreign_key="plans.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    program_id: int = Field(
        foreign_key="programs.id",
        primary_key=True,
        ondelete="CASCADE"
    )

class CoursePrerequisite(SQLModel, table=True):
    """Course prerequisites table.

    Each row represents a prerequisite relationship between two courses.

    Fields:
        course_id (int): primary key and id of the course
        prerequisite_id (int): primary key and id of the prerequisite course
        group_id (int): prereqs with the same group_id are OR (any one satisfies),
                        different group_ids are AND (one from each group required)
        is_corequisite (bool): if True, prereq may be taken in the same semester
    """
    __tablename__: ClassVar[str] = "course_prerequisites"

    course_id: int = Field(
        foreign_key="courses.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    prerequisite_id: int = Field(
        foreign_key="courses.id",
        primary_key=True,
        ondelete="CASCADE"
    )
    group_id: int = Field(default=0)
    is_corequisite: bool = Field(default=False)

class CourseRating(SQLModel, table=True):
    """Course ratings table: how demanding a student found a course.

    Each row is one student's rating of one course. Averaged over students, they
    are the workload signal on course cards and in a semester's effort score.

    Fields:
        user_id (UUID): primary key and id of the student who rated it
        course_id (int): primary key and id of the course
        difficulty (int): 1 (light) to 5 (very demanding)
        hours_per_week (int): optional, time outside class
        updated_at (datetime): when the rating was last changed
    """
    __tablename__: ClassVar[str] = "course_ratings"

    user_id: UUID = Field(foreign_key="users.id", primary_key=True, ondelete="CASCADE")
    course_id: int = Field(foreign_key="courses.id", primary_key=True, ondelete="CASCADE", index=True)
    difficulty: int = Field(ge=1, le=5)
    hours_per_week: int | None = Field(default=None, ge=0, le=60)
    updated_at: datetime = Field(default_factory=datetime.now)

class CourseInstructor(SQLModel, table=True):
    """Course instructors table: who has recently taught a course.

    Filled from the U's class schedule by seed_instructors.py. Each row is one
    instructor of one course, with the latest term they were listed for it.

    Fields:
        course_id (int): primary key and id of the course
        name (str): primary key, the instructor as the schedule lists them, e.g. "Heisler, Eric"
        term_code (int): the latest term they taught it, in the U's code, e.g. 1268 for Fall 2026
    """
    __tablename__: ClassVar[str] = "course_instructors"

    course_id: int = Field(foreign_key="courses.id", primary_key=True, ondelete="CASCADE", index=True)
    name: str = Field(primary_key=True)
    term_code: int = Field()

class ProfessorRating(SQLModel, table=True):
    """Professor ratings table: Rate My Professors results, cached.

    One row per instructor name looked up, so each is fetched from RMP at most
    once a week. A professor RMP has no page for is cached too (rmp_id None).

    Fields:
        name (str): primary key, the instructor as the schedule lists them
        rmp_id (int): the professor's RMP id (ratemyprofessors.com/professor/<id>); None if not found
        department (str): the department RMP lists them in
        avg_rating (float): 1-5 overall quality
        avg_difficulty (float): 1-5
        would_take_again (float): percent of raters who would take them again; None if not asked
        num_ratings (int): how many ratings the averages come from
        fetched_at (datetime): when this was looked up
    """
    __tablename__: ClassVar[str] = "professor_ratings"

    name: str = Field(primary_key=True)
    rmp_id: int | None = Field(default=None)
    department: str | None = Field(default=None)
    avg_rating: float | None = Field(default=None)
    avg_difficulty: float | None = Field(default=None)
    would_take_again: float | None = Field(default=None)
    num_ratings: int = Field(default=0)
    fetched_at: datetime = Field(default_factory=datetime.now)

class PlanAnnotation(SQLModel, table=True):
    """Plan annotations table: an advisor's notes on a student's plan.

    Left through the plan's advisor link, on the plan as a whole, a semester, or
    a course in a semester (e.g. "Recommend taking CS 4150 before this"). The
    student sees them in the plan editor; new ones are flagged until the
    student opens the plan.

    Fields:
        id (int): primary key
        plan_id (int): the plan
        semester_id (int): the semester it's on, or None for the whole plan
        course_id (int): the course it's on (in that semester), or None
        author_name (str): the advisor's name, as they gave it
        body (str): the note
        created_at (datetime): when it was left
        seen_by_student (bool): the student has opened the plan since
        resolved (bool): the student marked it done
    """
    __tablename__: ClassVar[str] = "plan_annotations"

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="plans.id", ondelete="CASCADE", index=True)
    semester_id: int | None = Field(default=None, foreign_key="semesters.id", ondelete="CASCADE")
    course_id: int | None = Field(default=None, foreign_key="courses.id", ondelete="CASCADE")
    author_name: str = Field(max_length=80)
    body: str = Field(max_length=1000)
    created_at: datetime = Field(default_factory=datetime.now)
    seen_by_student: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})
    resolved: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})

##------------------------Entity Table------------------------##

class User(SQLModel, table=True):
    """User (Student) table.

    Each row represents a user of DegreeMap. Identity and password
    management are handled entirely by Supabase Auth; id matches the
    UUID assigned by Supabase Auth to the corresponding auth.users row.

    Fields:
        id (UUID): the primary key used to identify a user (matches Supabase Auth's user id)
        email (str): the user's email
        first_name (str): the user's first name
        last_name (str): the user's last name

    Relationships:
        plans: the degree plans belonging to the user
        completed_courses: the courses the user has completed
    """

    __tablename__: ClassVar[str] = "users"

    # fields
    id: UUID = Field(
        default_factory=uuid4,
        primary_key=True
    )
    email: str = Field(
        unique=True
    )
    first_name: str = Field()
    last_name: str = Field()

    # relationships
    plans: list["Plan"] = Relationship(
        back_populates="user",
        passive_deletes=True
    )
    completed_courses: list["Course"] = Relationship(
        link_model=CompletedCourse,
        back_populates="completed_by",
        passive_deletes=True
    )

class Plan(SQLModel, table=True):
    """Plan (for a major/minor) table.

    Each row represents a plan created by a user.

    Fields:
        id (int): the primary key used to identify a plan
        user_id (UUID) (foreign key): the id identifying the creator of the plan
        created_at (datetime): when the plan was created
        name (str): the name of the plan

    Relationships:
        user: the user that created the plan
        semesters: the semesters that belong to the plan
        programs: the majors/minors/etc. the plan is built around
    """
    __tablename__: ClassVar[str] = "plans"

    # fields
    id: int | None = Field(
        default=None,
        primary_key=True
    )
    user_id: UUID = Field(
        foreign_key="users.id",
        ondelete="CASCADE",
        index=True
    )
    created_at: datetime = Field(
        default_factory=datetime.now
    )
    name: str = Field()

    # relationships
    programs: list["Program"] = Relationship(
        link_model=PlanProgram,
        back_populates="plans",
        passive_deletes=True
    )
    semesters: list["Semester"] = Relationship(
        back_populates="plan",
        passive_deletes=True
    )
    user: "User" = Relationship(back_populates="plans")

class Course(SQLModel, table=True):
    """Course table.

    Each row represents a course offered by the university.

    Fields:
        id (int): the primary key used to identify a course
        department (str): the department that offers the course
        course_number (int): the number identifying the course within its department
        name (str): the name of the course
        credits (float): the number of credits the course is worth
        description (str): a description of the course
        attributes (list[str]): gen-ed and bachelor's designations the course
            satisfies, e.g. ["DV", "HF"]. See data/gen_ed.json.
        terms_offered (str): when the catalog says the course is usually taught,
            e.g. "Fall and Spring" or "Spring Odd Year"; None if not stated

    Relationships:
        completed_by: the users who have completed this course
        prerequisites: the courses that needs to be completed before this course
        semesters: the semesters that a course is in
        requirement_categories: a course category that a course is in
    """

    __tablename__: ClassVar[str] = "courses"
    __table_args__ = (UniqueConstraint("department", "course_number"),)

    # fields
    id: int | None = Field(
        default=None,
        primary_key=True
    )
    department: str = Field()
    course_number: int = Field()
    name: str = Field()
    credits: float = Field()
    description: str = Field()
    attributes: list[str] = Field(
        default_factory=list,
        sa_column=Column(TextArray, nullable=False, server_default="{}"),
    )
    terms_offered: str | None = Field(default=None)

    # relationships
    completed_by: list["User"] = Relationship(
        link_model=CompletedCourse,
        back_populates="completed_courses"
    )
    semesters: list["Semester"] = Relationship(
        link_model=SemesterCourse,
        back_populates="courses"
    )
    requirement_categories: list["RequirementCategory"] = Relationship(
        link_model=RequirementCategoryCourse,
        back_populates="courses"
    )
    prerequisites: list["Course"] = Relationship(
        link_model=CoursePrerequisite,
        sa_relationship_kwargs={
            "primaryjoin": "Course.id==CoursePrerequisite.course_id",
            "secondaryjoin": "Course.id==CoursePrerequisite.prerequisite_id",
        },
    )


class Program(SQLModel, table=True):
    """Program table.

    Each row represents an academic program offered by the university. E.g. Computer Science

    Fields:
        id (int): the primary key used to identify a program
        name (str): the name of the program
        type (ProgramType): the type of the program (major, minor, emphasis)

    Relationships:
        plans: the plans that include this program
        groups: the course groups that make up this program
    """

    __tablename__: ClassVar[str] = "programs"

    # fields
    id: int | None = Field(
        default=None,
        primary_key=True
    )
    name: str = Field()
    type: ProgramType = Field()

    # relationships
    plans: list["Plan"] = Relationship(
        link_model=PlanProgram,
        back_populates="programs"
    )
    groups: list["RequirementCategory"] = Relationship(
        back_populates="program",
        passive_deletes=True
    )


class RequirementCategory(SQLModel, table=True):
    """Requirement category table.

    Each row represents a category of courses required for a program.

    Fields:
        id (int): the primary key used to identify a requirement category
        program_id (int): the id of the program this category belongs to
        name (str): the name of the requirement category
        required_credits (float): the number of credits required from this category

    Relationships:
        program: the program this category belongs to
        courses: the courses in this category
    """
    __tablename__: ClassVar[str] = "requirement_categories"

    # fields
    id: int | None = Field(
        default=None,
        primary_key=True
    )
    program_id: int = Field(
        foreign_key="programs.id",
        ondelete="CASCADE",
        index=True
    )
    name: str = Field()
    required_credits: float = Field()

    # relationships
    program: "Program" = Relationship(back_populates="groups")
    courses: list["Course"] = Relationship(
        link_model=RequirementCategoryCourse,
        back_populates="requirement_categories",
        passive_deletes=True
    )

class Semester(SQLModel, table=True):
    """Semester table.

    Each row represents a semester in a plan.

    Fields:
        id (int): the primary key used to identify a semester
        plan_id (int): the id of the plan this semester belongs to
        title (str): the optional title given to the semester by the user
        term (Term): the term of the semester
        year (int): the year of the semester
        is_full_time (bool): whether the student is enrolled full time this semester
        kind (str): "regular", "abroad" (study abroad) or "gap" (no classes); see SemesterKind
        note (str): optional, e.g. "Utah Asia Campus, Korea" or "Internship at Adobe"

    Relationships:
        plan: the plan this semester belongs to
        courses: the courses in this semester
    """
    __tablename__: ClassVar[str] = "semesters"

    # fields
    id: int | None = Field(
        default=None,
        primary_key=True
    )
    plan_id: int = Field(
        foreign_key="plans.id",
        ondelete="CASCADE",
        index=True
    )
    title: str | None = Field(
        default=None
    )
    term: Term = Field()
    year: int = Field()
    is_full_time: bool = Field(default=True)
    kind: str = Field(default="regular", sa_column_kwargs={"server_default": "regular"})
    note: str | None = Field(default=None, max_length=120)

    # relationships
    plan: "Plan" = Relationship(back_populates="semesters")
    courses: list["Course"] = Relationship(
        link_model=SemesterCourse,
        back_populates="semesters"
    )


class UnscheduledCourse(SQLModel, table=True):
    """Unscheduled courses table: the plan's holding tray.

    A course from a semester the student removed. It's still part of the plan,
    waiting to be placed in another semester; it isn't counted toward progress
    or checked for prerequisites until it is. Placing it removes it from here.

    Fields:
        plan_id (int): primary key and id of the plan
        course_id (int): primary key and id of the course
        prereqs_confirmed (bool): carried over from its semester, and back again
    """
    __tablename__: ClassVar[str] = "unscheduled_courses"

    plan_id: int = Field(foreign_key="plans.id", primary_key=True, ondelete="CASCADE")
    course_id: int = Field(foreign_key="courses.id", primary_key=True, ondelete="CASCADE")
    prereqs_confirmed: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})


class SemesterSlot(SQLModel, table=True):
    """Semester slot table.

    An open spot in a semester that a student still fills with a course of their
    choosing, e.g. "Gen Ed (DV)" or "CS Elective". Copied from a suggested plan's
    placeholders when a plan starts from one; filling it with a course removes it.
    Which courses qualify is decided from the label (see services/slot_rules.py).

    Fields:
        id (int): primary key
        semester_id (int): the semester the slot is in
        label (str): as the suggested plan prints it, e.g. "Gen Ed (IR, 3000+)"
        credits (float): credits the slot stands for
        sort_order (int): position in the semester
        is_optional (bool): e.g. "Free Elective, if needed"
        is_placeholder (bool): credits the student expects to earn there (e.g.
            study abroad courses not matched to a U course yet). Unlike an open
            slot, these count toward the semester's and the degree's credits.
    """
    __tablename__: ClassVar[str] = "semester_slots"

    id: int | None = Field(default=None, primary_key=True)
    semester_id: int = Field(foreign_key="semesters.id", ondelete="CASCADE", index=True)
    label: str = Field()
    credits: float = Field()
    sort_order: int = Field(default=0)
    is_optional: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})
    is_placeholder: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})


##------------------------Suggested Plan Templates------------------------##
# These tables are loaded directly into Supabase from the department's
# published 4 and 4.5 year plans; the app only reads them.


class DegreeProgram(SQLModel, table=True):
    """Degree program a suggested plan belongs to.

    Fields:
        code (str): primary key, e.g. "CS"
        name (str): display name, e.g. "Computer Science B.S."
        catalog_program_name (str): the matching Program.name, e.g. "Computer Science"
    """
    __tablename__: ClassVar[str] = "degree_programs"

    code: str = Field(primary_key=True)
    name: str = Field()
    catalog_program_name: str | None = Field(default=None)


class PlanTemplate(SQLModel, table=True):
    """A suggested semester-by-semester plan for one program, duration and track.

    Fields:
        id (int): primary key
        program_code (str): the DegreeProgram this plan is for
        duration (str): "4" or "4.5" (years)
        track (str): "A", "B", ...
        track_description (str): who the track is for
        semester_count (int): number of fall/spring semesters in the plan
        stated_total_credits (int): total credits as printed in the source plan
        computed_total_credits (float): total credits summed from the items
        source_file (str): the department document the plan came from
        source_updated (str): when that document was last updated
    """
    __tablename__: ClassVar[str] = "plan_templates"

    id: int | None = Field(default=None, primary_key=True)
    program_code: str = Field(foreign_key="degree_programs.code")
    duration: str = Field()
    track: str = Field()
    track_description: str = Field()
    semester_count: int = Field()
    stated_total_credits: int = Field()
    computed_total_credits: float = Field()
    source_file: str = Field()
    source_updated: str = Field()


class PlanTemplateItem(SQLModel, table=True):
    """One entry in a suggested plan's semester.

    Fields:
        id (int): primary key
        template_id (int): the PlanTemplate this item belongs to
        semester_index (int): 1-based semester position in the plan
        year_index (int): 1-based year of the plan
        term (str): "fall" or "spring"
        sort_order (int): position within the semester
        kind (str): "course" (a set course), "choice" (pick one of options; the
                    course fields hold the default) or "placeholder" (a slot the
                    student fills, e.g. a CS elective)
        display_label (str): the label as the plan prints it
        credits (float): credits for the entry
        course_code, department, course_number, course_title: the course, if any
        options (list[str]): a choice's alternatives; "@category" means a placeholder
        placeholder_category (str): e.g. "cs_elective", "gen_ed"
        attributes (list[str]): gen-ed designations and similar, e.g. ["DV"]
        is_optional (bool): e.g. "Free Elective, if needed"
    """
    __tablename__: ClassVar[str] = "plan_template_items"

    id: int | None = Field(default=None, primary_key=True)
    template_id: int = Field(foreign_key="plan_templates.id", index=True)
    semester_index: int = Field()
    year_index: int = Field()
    term: str = Field()
    sort_order: int = Field()
    kind: str = Field()
    display_label: str = Field()
    credits: float = Field()
    course_code: str | None = Field(default=None)
    department: str | None = Field(default=None)
    course_number: int | None = Field(default=None)
    course_title: str | None = Field(default=None)
    options: list[str] | None = Field(default=None, sa_column=Column(TextArray, nullable=True))
    placeholder_category: str | None = Field(default=None)
    attributes: list[str] = Field(default_factory=list, sa_column=Column(TextArray, nullable=False))
    is_optional: bool = Field(default=False)
