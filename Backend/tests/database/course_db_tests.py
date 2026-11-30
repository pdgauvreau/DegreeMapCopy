"""
Tests for Course repository.
"""

from app.models.schema import Course


# --- Create ---
def test_create_course(course_repo):
    course = Course(
        department="PHYS",
        course_number=2210,
        name="Physics I",
        credits=4.0,
        description="Mechanics"
    )
    created = course_repo.createCourse(course)
    assert created.id is not None
    assert created.department == "PHYS"
    assert created.course_number == 2210
    assert created.name == "Physics I"


# --- Get by ID ---
def test_get_course_by_id_found(course_repo, setup_courses):
    course = course_repo.getCourseById(setup_courses[0].id)
    assert course is not None
    assert course.department == "CS"
    assert course.course_number == 1410


def test_get_course_by_id_not_found(course_repo):
    course = course_repo.getCourseById(9999)
    assert course is None


# --- Get by Department + Number ---
def test_get_course_by_num_found(course_repo, setup_courses):
    course = course_repo.getCourseByNum("CS", 2420)
    assert course is not None
    assert course.name == "Data Structures"


def test_get_course_by_num_not_found(course_repo, setup_courses):
    course = course_repo.getCourseByNum("CS", 9999)
    assert course is None


# --- Get by Department ---
def test_get_courses_by_department(course_repo, setup_courses):
    cs_courses = course_repo.getCoursesByDepartment("CS")
    assert len(cs_courses) == 3
    assert cs_courses[0].course_number == 1410
    assert cs_courses[1].course_number == 2420
    assert cs_courses[2].course_number == 3500


def test_get_courses_by_department_empty(course_repo, setup_courses):
    courses = course_repo.getCoursesByDepartment("HIST")
    assert courses == []


# --- Search ---
def test_search_courses_by_name(course_repo, setup_courses):
    results = course_repo.searchCourses("Data Structures")
    assert len(results) == 1
    assert results[0].course_number == 2420


def test_search_courses_by_description(course_repo, setup_courses):
    results = course_repo.searchCourses("derivatives")
    assert len(results) == 1
    assert results[0].department == "MATH"


def test_search_courses_by_department_keyword(course_repo, setup_courses):
    results = course_repo.searchCourses("CS")
    assert len(results) == 3


def test_search_courses_with_department_filter(course_repo, setup_courses):
    results = course_repo.searchCourses("CS", department="CS")
    assert len(results) == 3


def test_search_courses_no_results(course_repo, setup_courses):
    results = course_repo.searchCourses("nonexistent")
    assert results == []


def test_search_courses_limit(course_repo, setup_courses):
    results = course_repo.searchCourses("CS", limit=2)
    assert len(results) == 2



def test_search_courses_by_code_without_space(course_repo, setup_courses):
    results = course_repo.searchCourses("cs2420")
    assert [c.course_number for c in results] == [2420]


def test_search_courses_by_code_number_prefix(course_repo, setup_courses):
    results = course_repo.searchCourses("CS 24")
    assert [c.course_number for c in results] == [2420]


def test_search_courses_ranks_name_matches_before_description(course_repo, session):
    session.add(Course(department="PHYS", course_number=1000, name="Physics", credits=3.0,
                       description="Covers graphs of motion"))
    session.add(Course(department="MATH", course_number=2000, name="Graphs", credits=3.0,
                       description="Graph theory"))
    session.commit()
    results = course_repo.searchCourses("graphs")
    assert [c.name for c in results] == ["Graphs", "Physics"]


def test_search_courses_department_code_ranks_department_first(course_repo, session, setup_courses):
    session.add(Course(department="BIOL", course_number=1000, name="Genetics", credits=3.0,
                       description=""))
    session.commit()
    results = course_repo.searchCourses("cs")
    assert [c.department for c in results] == ["CS", "CS", "CS", "BIOL"]

# --- Update ---
def test_update_course(course_repo, setup_courses):
    course = setup_courses[0]
    course.name = "Updated Name"
    updated = course_repo.updateCourse(course)
    assert updated.name == "Updated Name"

    fetched = course_repo.getCourseById(course.id)
    assert fetched.name == "Updated Name"


# --- Delete ---
def test_delete_course_success(course_repo, setup_courses):
    course_id = setup_courses[0].id
    result = course_repo.deleteCourse(course_id)
    assert result is True

    deleted = course_repo.getCourseById(course_id)
    assert deleted is None


def test_delete_course_not_found(course_repo):
    result = course_repo.deleteCourse(9999)
    assert result is False


# --- Prerequisites ---
def test_add_and_get_prereqs(course_repo, setup_courses):
    course_repo.addPrereq(setup_courses[1].id, setup_courses[0].id)
    prereqs = course_repo.getPrerequisites(setup_courses[1].id)
    assert len(prereqs) == 1
    assert prereqs[0].id == setup_courses[0].id


def test_get_prereqs_empty(course_repo, setup_courses):
    prereqs = course_repo.getPrerequisites(setup_courses[0].id)
    assert prereqs == []


def test_remove_prereq_success(course_repo, setup_courses):
    course_repo.addPrereq(setup_courses[1].id, setup_courses[0].id)
    result = course_repo.removePrereq(setup_courses[1].id, setup_courses[0].id)
    assert result is True

    prereqs = course_repo.getPrerequisites(setup_courses[1].id)
    assert prereqs == []


def test_remove_prereq_not_found(course_repo, setup_courses):
    result = course_repo.removePrereq(setup_courses[0].id, setup_courses[1].id)
    assert result is False

def test_get_courses_by_codes(course_repo, setup_courses):
    result = course_repo.getCoursesByCodes([("CS", 1410), ("CS", 2420), ("CS", 9999)])

    assert set(result) == {("CS", 1410), ("CS", 2420)}
    assert result[("CS", 1410)].name == "Intro to CS"


def test_get_courses_by_codes_empty(course_repo):
    assert course_repo.getCoursesByCodes([]) == {}
