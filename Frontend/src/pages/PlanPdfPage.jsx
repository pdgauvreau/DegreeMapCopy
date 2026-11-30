import {useEffect, useState} from 'react'
import PlanPdf from '../components/print/PlanPdf'
import {
    getSemesters,
    getPlanPrograms,
    getProgramRequirements,
    getCourse,
} from '../api'
import {mono} from '../constants/theme'

function shapeCourse(course) {
    return {
        ...course,
        code:
            course.code ??
            [course.department, course.course_number]
                .filter(Boolean)
                .join(' '),
        name: course.name ?? '',
        credits: Number(course.credits ?? 0),
    }
}

export default function PlanPdfPage({plan, onBack}) {
    const [semesters, setSemesters] = useState([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState('')

    useEffect(() => {
        if (!plan?.id) return

        setLoading(true)
        setError('')

        Promise.all([
            getSemesters(plan.id),
            getPlanPrograms(plan.id),
        ])
            .then(async ([rawSemesters, programIds]) => {
                // Get all requirement categories so we have each course's
                // name, code, and credit amount.
                const categoryArrays = await Promise.all(
                    programIds.map(programId => getProgramRequirements(programId))
                )

                const allCategories = categoryArrays.flat()
                const courseMap = {}

                allCategories.forEach(category => {
                    ;(category.courses ?? []).forEach(course => {
                        courseMap[course.id] = shapeCourse(course)
                    })
                })

                // Courses added through course lookup may not belong to a
                // requirement category, so load any missing course details.
                const plannedCourseIds = [
                    ...new Set(
                        rawSemesters.flatMap(semester => semester.courses ?? [])
                    ),
                ]

                const missingCourseIds = plannedCourseIds.filter(
                    courseId => !courseMap[courseId]
                )

                const extraCourses = await Promise.all(
                    missingCourseIds.map(courseId =>
                        getCourse(courseId).catch(() => null)
                    )
                )

                extraCourses.forEach(course => {
                    if (course) {
                        courseMap[course.id] = shapeCourse(course)
                    }
                })

                const termLabel = term =>
                    term.charAt(0) + term.slice(1).toLowerCase()

                const shapedSemesters = rawSemesters.map(semester => ({
                    id: semester.id,
                    term:
                        semester.title ??
                        `${termLabel(semester.term)} ${semester.year}`,
                    _term: semester.term,
                    _year: semester.year,
                    courses: (semester.courses ?? [])
                        .map(courseId => courseMap[courseId])
                        .filter(Boolean),
                }))

                setSemesters(shapedSemesters)
            })
            .catch(err => {
                setError(err.message ?? 'Could not load this plan.')
            })
            .finally(() => {
                setLoading(false)
            })
    }, [plan?.id])

    if (loading) {
        return <p style={{padding: '32px'}}>Loading PDF preview…</p>
    }

    if (error) {
        return <p style={{padding: '32px'}}>{error}</p>
    }

    return (
        <div>
            {/* This header is visible on screen, but will be hidden in the PDF. */}
            <header
                className="screen-only"
                style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '16px 32px',
                    backgroundColor: '#f2ebe3',
                    borderBottom: '1px solid #998b7e',
                }}
            >
                <button
                    type="button"
                    onClick={onBack}
                    style={{
                        ...mono,
                        border: 'none',
                        background: 'none',
                        color: '#7f1d1d',
                        cursor: 'pointer',
                        fontSize: '11px',
                        fontWeight: 700,
                        textTransform: 'uppercase',
                        letterSpacing: '0.1em',
                    }}
                >
                    ← back to plan
                </button>

                <button
                    type="button"
                    onClick={() => window.print()}
                    style={{
                        ...mono,
                        border: '1px solid #7f1d1d',
                        borderRadius: '4px',
                        padding: '7px 10px',
                        backgroundColor: '#7f1d1d',
                        color: '#f2ebe3',
                        cursor: 'pointer',
                        fontSize: '10px',
                        fontWeight: 700,
                        textTransform: 'uppercase',
                        letterSpacing: '0.1em',
                    }}
                >
                    Save as PDF
                </button>
            </header>
            <PlanPdf
                planName={plan?.name ?? 'My Degree Plan'}
                semesters={semesters}
            />
        </div>
    )
}