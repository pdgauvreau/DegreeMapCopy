import { useState, useEffect, useRef, useMemo, useCallback } from 'react'
import { mono, progress, surface3D } from '../constants/theme'
import { TOTAL_REQUIRED } from '../constants/planEditorData'
import {
  createSemester, deleteSemester,
  addCourseToSemester, removeCourseFromSem, setSemesterFullTime,
  searchCourses,
  createCourse, addCompletedCourse, removeCompletedCourse, getSharedPlan,
  getAdvisedPlan, addAnnotation, deleteAnnotation,
} from '../api/index'
import { AnnotationContext } from '../lib/annotations'
import NotesButton from '../components/NotesButton'
import AnimatedGrid from '../components/AnimatedGrid'
import SemesterColumn from '../components/readOnly/ROSemesterColumn'
import YearView from '../components/YearView'
import YearSummary from '../components/YearSummary'
import ReadOnlyRequirementCoursesPanel from '../components/readOnly/RORequirementCoursesPanel'
import AddSemesterModal from '../components/AddSemesterModal'
import AddCourseModal from '../components/AddCourseModal'
import ProgressBar from '../components/ProgressBar'
import PrereqErrorModal from '../components/PrereqErrorModal'

// Sidebar panel key for searching the whole catalog rather than one requirement
const ALL_COURSES = 'All Courses'

// Transform a backend course object into the shape the UI expects
function shapeCourse(apiCourse, completedIds = new Set()) {
  return {
    id:      apiCourse.id,
    code:    `${apiCourse.department} ${apiCourse.course_number}`,
    name:    apiCourse.name,
    credits: apiCourse.credits,
    desc:    apiCourse.description,
    status:  completedIds.has(apiCourse.id) ? 'completed' : 'planned',
  }
}

// Build a flat map of courseId → shaped course from all requirement categories
function buildCourseMap(categories, completedIds) {
  const map = {}
  categories.forEach(cat =>
    cat.courses.forEach(c => { map[c.id] = shapeCourse(c, completedIds) })
  )
  return map
}

// ── Semester grid ─────────────────────────────────────────────
// One row per academic year (Fall Y, then Spring and Summer of Y+1), one
// column per term, so a semester's position on the canvas means something.
// Semesters with an 'unsure' term get their own column when there are any.
const GRID_TERMS = [
  { term: 'fall',   label: 'Fall' },
  { term: 'spring', label: 'Spring' },
  { term: 'summer', label: 'Summer' },
]
const academicYear = sem => (sem._term === 'spring' || sem._term === 'summer' ? sem._year - 1 : sem._year)
const calendarYear = (term, ay) => (term === 'spring' || term === 'summer' ? ay + 1 : ay)

function currentAcademicYear() {
  const now = new Date()
  return now.getMonth() >= 6 ? now.getFullYear() : now.getFullYear() - 1   // July onward counts as the new year
}

function buildSemesterGrid(semesters) {
  const years = semesters.map(academicYear)
  const first = years.length ? Math.min(...years) : currentAcademicYear()
  const last  = years.length ? Math.max(...years) : first
  const terms = semesters.some(s => s._term === 'unsure')
    ? [...GRID_TERMS, { term: 'unsure', label: 'Unscheduled' }]
    : GRID_TERMS
  const rows = []
  // One extra row past the last year, so the plan always has somewhere to grow
  for (let ay = first; ay <= last + 1; ay++) {
    rows.push({
      ay,
      cells: terms.map(({ term }) => ({
        term,
        year: calendarYear(term, ay),
        sems: semesters.filter(s => s._term === term && academicYear(s) === ay),
      })),
    })
  }
  return { terms, rows }
}

export default function ReadOnlyPlanPage({ plan, shareToken, advisorMode = false, onBack, onLogout, onReady }) {
  const [planName, setPlanName]               = useState(null)
  const [notes, setNotes]                     = useState([])   // advisor notes (the advisor link only)
  const [activeReq, setActiveReq]             = useState(null)
  // Last opened requirement — keeps the course panel populated while it
  // slides back out after activeReq is cleared.
  const [panelReq, setPanelReq]               = useState(null)
  const openRequirement = label => { setPanelReq(label); setActiveReq(label) }
  const [semesters, setSemesters]             = useState([])
  const [categoryDefs, setCategoryDefs]       = useState([]) // [{ id, label, total, courseIds: Set }]
  const [courseCatalog, setCourseCatalog]     = useState({})
  const [completedIds, setCompletedIds]       = useState(() => new Set())
  const [draggedCourse, setDraggedCourse]     = useState(null)
  const [draggingOver, setDraggingOver]       = useState(null)
  const [highlightedCode, setHighlightedCode] = useState(null)
  const [hoveredReq, setHoveredReq]           = useState(null)
  const [loading, setLoading]                 = useState(true)
  const [error, setError]                     = useState(null)
  const [addCourseSemId, setAddCourseSemId]   = useState(null)
  const [staggerIn, setStaggerIn]             = useState(false)
  const [flashSemId, setFlashSemId]           = useState(null)
  const [prereqError, setPrereqError]         = useState(null) // { course, message }
  const [prereqIssues, setPrereqIssues]       = useState(() => new Map()) // "semId:courseId" → missing[]
  const [compactCards, setCompactCards]       = useState(false)           // one line per course
  const [focusedYear, setFocusedYear]         = useState(null)            // academic year on screen (null = default)

  // Re-check which planned courses have unmet prerequisites. Called after
  // any change that alters course order (add, remove, delete semester);
  // only the latest request's answer is applied.

  // Flash the target semester red and surface the popup explaining
  // which prerequisite(s) are missing.
  const reportPrereqError = (semId, course, err) => {
    setFlashSemId(semId)
    setTimeout(() => setFlashSemId(prev => (prev === semId ? null : prev)), 1100)
    setPrereqError({ course, message: err.message, semId })
  }

  // "Add anyway" from the prereq popup: place the course despite unmet
  // prerequisites. The card then carries the red "Needs …" warning.
  const handleOverridePrereqs = async () => {
    const { course, semId } = prereqError
    setPrereqError(null)
    setSemesters(prev => prev.map(s =>
      s.id === semId ? { ...s, courses: [...s.courses, course] } : s
    ))
    try {
      await addCourseToSemester(semId, course.id, { ignorePrereqs: true })
    } catch (err) {
      console.error('Failed to add course with prerequisite override:', err)
      setSemesters(prev => prev.map(s =>
        s.id === semId ? { ...s, courses: s.courses.filter(c => c.id !== course.id) } : s
      ))
      setPrereqError({ course, message: err.message, semId })
    }
  }

  // Kept in a ref so the load effect can call the latest onReady without
  // needing it in its dependency array (it changes identity once the page
  // transition finishes, which must not re-trigger the data load).
  const onReadyRef = useRef(onReady)
  useEffect(() => { onReadyRef.current = onReady }, [onReady])

  // ── Initial data load ─────────────────────────────────────────
  useEffect(() => {
  if (!shareToken) return

  setLoading(true)

  ;(advisorMode ? getAdvisedPlan : getSharedPlan)(shareToken)
    .then(sharedPlan => {
      setPlanName(sharedPlan.plan?.name ?? null)
      setNotes(sharedPlan.annotations ?? [])
      const completed = new Set(
        sharedPlan.completed_course_ids ?? []
      )

      const rawSemesters = sharedPlan.semesters ?? []
      const allCategories =
        sharedPlan.requirement_categories ?? []

      setCompletedIds(completed)

      const map = buildCourseMap(allCategories, completed)
      ;(sharedPlan.planned_courses ?? []).forEach(course => {
        map[course.id] = shapeCourse(course, completed)
      })

      setCategoryDefs(allCategories.map(cat => ({
        id:        cat.id,
        label:     cat.name,
        total:     cat.required_credits,
        courseIds: new Set(cat.courses.map(c => c.id)),
      })))

      const catalog = {}

      allCategories.forEach(cat => {
        catalog[cat.name] = cat.courses.map(c => ({
          ...shapeCourse(c, completed),
          prerequisites: [],
          offeredTerms: [],
          satisfies: [cat.name],
        }))
      })

      setCourseCatalog(catalog)

      const termLabel = term =>
        term.charAt(0) + term.slice(1).toLowerCase()

      const shapedSemesters = rawSemesters.map(sem => ({
        id: sem.id,
        plan_id: sem.plan_id,
        term: sem.title ?? `${termLabel(sem.term)} ${sem.year}`,
        _term: sem.term,
        _year: sem.year,
        is_full_time: sem.is_full_time !== false,
        courses: (sem.courses ?? [])
          .map(id => map[id] ? { ...map[id] } : null)
          .filter(Boolean),
      }))

      setSemesters(shapedSemesters)
    })
    .catch(err => setError(err.message))
    .finally(() => {
      setLoading(false)
      onReadyRef.current?.()
      setStaggerIn(true)
      setTimeout(() => setStaggerIn(false), 3200)
    })
}, [shareToken, advisorMode])

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') setActiveReq(null) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // ── Derived state ─────────────────────────────────────────────
  const allCourses   = semesters.flatMap(s => s.courses)
  const plannedCodes = new Set(allCourses.map(c => c.code))
  const completedCredits = allCourses.reduce((s, c) => s + (c.status === 'completed' ? c.credits : 0), 0)
  const plannedCredits   = allCourses.reduce((s, c) => s + (c.status !== 'completed' ? c.credits : 0), 0)
  const totalPlanned = completedCredits + plannedCredits
  const pctTotal     = Math.round((totalPlanned / TOTAL_REQUIRED) * 100)

  // Per-requirement completed/planned credit split, derived from which
  // planned courses fall in each category's course set.
  const requirements = useMemo(() => categoryDefs.map(cat => {
    let catCompleted = 0
    let catPlanned = 0
    allCourses.forEach(c => {
      if (!cat.courseIds.has(c.id)) return
      if (c.status === 'completed') catCompleted += c.credits
      else catPlanned += c.credits
    })
    return { id: cat.id, label: cat.label, total: cat.total, completedCredits: catCompleted, plannedCredits: catPlanned }
  }), [categoryDefs, allCourses])

  // Catalog-wide search for the drawer's "All Courses" mode. Results are
  // shaped like requirement courses so drag/drop and the info modal just work.
  const searchAllCourses = useCallback(async (query) => {
    const results = await searchCourses(query)
    return results.map(c => ({
      ...shapeCourse(c, completedIds),
      prerequisites: [],
      offeredTerms:  [],
      satisfies:     categoryDefs.filter(cat => cat.courseIds.has(c.id)).map(cat => cat.label),
    }))
  }, [completedIds, categoryDefs])

  // ── Mutations ─────────────────────────────────────────────────
  // Place a catalog course in a semester, optimistically. Its status carries
  // over -- it's already 'completed' if the user has marked that course
  // complete elsewhere in the plan.
  const placeCourse = async (semId, course) => {
    const newCourse = { ...course }
    setSemesters(prev => prev.map(s =>
      s.id === semId ? { ...s, courses: [...s.courses, newCourse] } : s
    ))
    try {
      await addCourseToSemester(semId, course.id)
    } catch (err) {
      console.error('Failed to add course:', err)
      setSemesters(prev => prev.map(s =>
        s.id === semId ? { ...s, courses: s.courses.filter(c => c.id !== newCourse.id) } : s
      ))
      reportPrereqError(semId, newCourse, err)
    }
  }

  const handleDrop = (semId) => {
    if (!draggedCourse) return
    const course = draggedCourse
    setDraggedCourse(null)
    setDraggingOver(null)
    placeCourse(semId, course)
  }

  const handleAddSemester = async (term, year) => {
    const termLabel = t => t.charAt(0).toUpperCase() + t.slice(1)
    const title = `${termLabel(term)} ${year}`
    const newSem = await createSemester({ plan_id: plan.id, title, term, year })
    // Bring the new semester's year into view
    if (newSem.year != null) setFocusedYear(academicYear({ _term: newSem.term, _year: newSem.year }))
    setSemesters(prev => [...prev, {
      id:      newSem.id,
      plan_id: newSem.plan_id,
      term:    newSem.title ?? title,
      _term:   newSem.term,
      _year:   newSem.year,
      is_full_time: newSem.is_full_time !== false,
      courses: [],
    }])
  }

  const handleSetFullTime = async (semId, isFullTime) => {
    const sem = semesters.find(s => s.id === semId)
    if (!sem) return
    setSemesters(prev => prev.map(s => s.id === semId ? { ...s, is_full_time: isFullTime } : s))
    try {
      await setSemesterFullTime(semId, isFullTime)
    } catch (err) {
      console.error('Failed to update semester enrollment type:', err)
      setSemesters(prev => prev.map(s => s.id === semId ? { ...s, is_full_time: sem.is_full_time } : s))
    }
  }

  const handleToggleComplete = async (courseId) => {
    const wasCompleted = completedIds.has(courseId)

    setCompletedIds(prev => {
      const next = new Set(prev)
      wasCompleted ? next.delete(courseId) : next.add(courseId)
      return next
    })
    setSemesters(prev => prev.map(s => ({
      ...s,
      courses: s.courses.map(c => c.id === courseId ? { ...c, status: wasCompleted ? 'planned' : 'completed' } : c),
    })))

    try {
      if (wasCompleted) await removeCompletedCourse(courseId)
      else await addCompletedCourse(courseId)
    } catch (err) {
      console.error('Failed to update course completion:', err)
      setCompletedIds(prev => {
        const next = new Set(prev)
        wasCompleted ? next.add(courseId) : next.delete(courseId)
        return next
      })
      setSemesters(prev => prev.map(s => ({
        ...s,
        courses: s.courses.map(c => c.id === courseId ? { ...c, status: wasCompleted ? 'completed' : 'planned' } : c),
      })))
    }
  }

  const closeAddCourse = useCallback(() => setAddCourseSemId(null), [])

  const handleAddCustomCourse = async (courseData) => {
    const semId = addCourseSemId
    const newCourse = await createCourse(courseData)
    try {
      await addCourseToSemester(semId, newCourse.id)
    } catch (err) {
      console.error('Failed to add course:', err)
      reportPrereqError(semId, shapeCourse(newCourse, completedIds), err)
      return
    }
    setSemesters(prev => prev.map(s =>
      s.id === semId ? { ...s, courses: [...s.courses, shapeCourse(newCourse, completedIds)] } : s
    ))
  }

  const handleDeleteSemester = async (semId) => {
    const backup = semesters.find(s => s.id === semId)
    setSemesters(prev => prev.filter(s => s.id !== semId))
    try {
      await deleteSemester(semId)
    } catch (err) {
      console.error('Failed to delete semester:', err)
      if (backup) setSemesters(prev => [...prev, backup])
    }
  }

  const handleRemoveCourse = async (semId, courseId) => {
    const sem     = semesters.find(s => s.id === semId)
    const removed = sem?.courses.find(c => c.id === courseId)
    setSemesters(prev => prev.map(s =>
      s.id === semId ? { ...s, courses: s.courses.filter(c => c.id !== courseId) } : s
    ))
    try {
      await removeCourseFromSem(semId, courseId)
    } catch (err) {
      console.error('Failed to remove course:', err)
      if (removed) {
        setSemesters(prev => prev.map(s =>
          s.id === semId ? { ...s, courses: [...s.courses, removed] } : s
        ))
      }
    }
  }

  // ── Render ────────────────────────────────────────────────────
  const grid = buildSemesterGrid(semesters)
  // Reading order within each year for the entrance stagger (only one year
  // is on screen, so each starts its cascade from the beginning)
  const riseOrder = new Map(
    grid.rows.flatMap(r => r.cells.flatMap(c => c.sems).map((sem, i) => [sem.id, i]))
  )
  // Staggered animation-delay for the i-th populating element (capped so a
  // late addition doesn't wait behind a long cascade)
  const riseDelay = i => (staggerIn ? `${Math.min(i, 14) * 130}ms` : '0ms')
  // The year on screen: the one last chosen, else the current school year, else the first
  const yearIndex = (() => {
    const chosen = grid.rows.findIndex(r => r.ay === focusedYear)
    if (chosen !== -1) return chosen
    const current = grid.rows.findIndex(r => r.ay === currentAcademicYear())
    return current !== -1 ? current : 0
  })()

  // The advisor link's notes: added and deleted here, read by the student in the plan editor
  const annotations = advisorMode ? {
    notes,
    canWrite: true,
    add: async ({ semesterId, courseId }, authorName, body) => {
      const note = await addAnnotation(shareToken, { semester_id: semesterId, course_id: courseId, author_name: authorName, body })
      setNotes(prev => [...prev, note])
    },
    remove: async note => {
      await deleteAnnotation(shareToken, note.id)
      setNotes(prev => prev.filter(n => n.id !== note.id))
    },
    labelFor: note => noteLabel(note, semesters),
  } : null

  return (
    <AnnotationContext.Provider value={annotations}>
    <div style={{ backgroundColor: '#f1eeeb', height: '100vh', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <AnimatedGrid />

      {/* Nav */}
      <nav className="relative z-10" style={{ backgroundColor: 'transparent', flexShrink: 0 }}>
        <div
          className="flex items-center justify-between"
          style={{ padding: '0 40px', height: '56px' }}
        >
          <div className="flex items-center gap-5">
            <span className="text-sm font-bold uppercase tracking-[0.2em]" style={{ ...mono, color: '#4a2216' }}>
              Degree<span style={{ color: '#7f1d1d' }}>Map</span>
            </span>
            <span style={{ color: '#998b7e', fontSize: '12px' }}>|</span>
            <span className="text-xs uppercase tracking-[0.15em]" style={{ ...mono, color: '#7f1d1d' }}>
              {planName ?? plan?.name ?? 'Degree Plan'}
            </span>
          </div>
          <div className="flex items-center gap-6">
            {advisorMode && (
              <>
                <span className="text-xs" style={{ ...mono, color: '#756859' }}>
                  Advisor view: use the note buttons on courses and semesters
                </span>
                <NotesButton label="Plan notes" />
              </>
            )}
          </div>
        </div>
      </nav>

      {/* Body */}
      <div className="relative z-10 flex" style={{ flex: 1, minHeight: 0, paddingLeft: '40px' }}>

        {/* Sidebar — the requirements list slides aside to reveal the
            selected requirement's courses (no separate drawer). */}
        <aside className="plan-slide-in" style={{
          width: '300px', flexShrink: 0, paddingTop: '32px',
          height: '100%',
          display: 'flex', flexDirection: 'column',
        }}>
          <div style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
            <div className="sidebar-track" style={{
              display: 'flex', width: '200%', height: '100%',
              transform: activeReq ? 'translateX(-50%)' : 'translateX(0)',
            }}>
              <div inert={!!activeReq} style={{
                width: '50%', height: '100%', overflowY: 'auto', paddingRight: '32px', paddingBottom: '32px',
                opacity: activeReq ? 0 : 1, transition: 'opacity 0.3s',
              }}>

              <p className="text-xs uppercase tracking-[0.2em] mb-2" style={{ ...mono, color: '#756859' }}>Requirements</p>

              {loading && <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>Loading...</p>}
              {error   && <p className="text-xs" style={{ ...mono, color: '#7f1d1d' }}>{error}</p>}

              <div style={{ display: 'flex', flexDirection: 'column', gap: '1px' }}>
                {requirements.map(req => {
                  const active  = activeReq === req.label
                  const hovered = hoveredReq === req.label
                  return (
                    <button
                      key={req.label}
                      onClick={() => openRequirement(req.label)}
                      onMouseEnter={() => setHoveredReq(req.label)}
                      onMouseLeave={() => setHoveredReq(null)}
                      title={req.label}
                      style={{
                        width: '100%', textAlign: 'left', border: 'none',
                        background: active ? '#7f1d1d' : hovered ? 'rgba(127,29,29,0.08)' : 'transparent',
                        borderRadius: '5px', padding: '5px 10px 6px', cursor: 'pointer',
                        display: 'flex', flexDirection: 'column', gap: '4px',
                        transition: 'background 0.15s',
                      }}
                    >
                      {/* Name gets the full row width so it isn't truncated */}
                      <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', width: '100%' }}>
                        <span className="uppercase tracking-[0.06em] truncate"
                          style={{ ...mono, fontSize: '12px', color: active ? '#f2ebe3' : '#4a2216', lineHeight: '1.3', transition: 'color 0.15s', flex: '1 1 auto', minWidth: 0 }}>
                          {req.label}
                        </span>
                        <span className="whitespace-nowrap"
                          style={{ ...mono, fontSize: '11px', color: active ? 'rgba(242,235,227,0.65)' : '#756859', lineHeight: '1.3', transition: 'color 0.15s', flex: '0 0 auto' }}>
                          {req.completedCredits + req.plannedCredits}/{req.total}
                        </span>
                      </div>
                      <ProgressBar
                        completed={req.completedCredits}
                        planned={req.plannedCredits}
                        total={req.total}
                        height="4px"
                        {...(active && {
                          trackColor: progress.trackOnDark,
                          completedColor: progress.completedOnDark,
                          plannedColor: progress.plannedOnDark,
                          seamColor: '#7f1d1d',
                        })}
                      />
                    </button>
                  )
                })}
              </div>
              </div>

              <div inert={!activeReq} style={{
                width: '50%', height: '100%', paddingRight: '32px',
                opacity: activeReq ? 1 : 0, transition: 'opacity 0.3s',
              }}>
                {panelReq && (
                    <ReadOnlyRequirementCoursesPanel
                        requirement={panelReq}
                        requirementData={requirements.find(r => r.label === panelReq)}
                        courses={courseCatalog[panelReq] ?? []}
                        plannedCodes={plannedCodes}
                        onBack={() => setActiveReq(null)}
                    />
                )}
              </div>
            </div>
          </div>
        </aside>

        {/* Semester grid */}
        <main style={{ flex: 1, paddingTop: '32px', minWidth: 0, display: 'flex', flexDirection: 'column' }}>
          {loading ? (
            <p className="text-xs uppercase tracking-[0.15em]" style={{ ...mono, color: '#998b7e', flex: 1 }}>Loading semesters...</p>
          ) : error ? (
            <p className="text-xs" style={{ ...mono, color: '#7f1d1d', flex: 1 }}>{error}</p>
          ) : (
            <YearView
              years={grid.rows}
              terms={grid.terms}
              index={yearIndex}
              onIndexChange={i => setFocusedYear(grid.rows[i].ay)}
              isDragging={!!draggedCourse}
              renderSummary={row => <YearSummary row={row} terms={grid.terms} prereqIssues={prereqIssues} />}
              toolbar={<>
                <CanvasButton onClick={() => setCompactCards(c => !c)}
                  title={compactCards ? 'Show full course cards' : 'Show one line per course'}>
                  {compactCards ? 'Detailed' : 'Compact'}
                </CanvasButton>
              </>}
              renderCell={(cell, row, rowIdx) => <>
                {cell.sems.map(sem => (
                  <div key={sem.id} className="plan-rise" style={{ animationDelay: riseDelay(riseOrder.get(sem.id)) }}>
                    <SemesterColumn
                      semester={sem}
                      draggingOver={draggingOver}
                      setDraggingOver={setDraggingOver}
                      isDragging={!!draggedCourse}
                      onDrop={handleDrop}
                      highlightedCode={highlightedCode}
                      onRemoveCourse={handleRemoveCourse}
                      onDeleteSemester={handleDeleteSemester}
                      onToggleComplete={handleToggleComplete}
                      onAddCourse={setAddCourseSemId}
                      onSetFullTime={handleSetFullTime}
                      errorFlash={flashSemId === sem.id}
                      prereqIssues={prereqIssues}
                      compact={compactCards}
                    />
                  </div>
                ))}
              </>}
            />
          )}

          {/* Overall progress, pinned to the bottom of the page. Numbers on
              one line, full-width bar below, so the bar never gets squeezed
              out on narrower windows */}
          <div style={{ padding: '16px 40px 24px 0', borderTop: '1px solid #ddd3c9', marginTop: '8px', flexShrink: 0 }}>
            <div className="flex items-baseline gap-4" style={{ marginBottom: '10px' }}>
              <p className="text-xs uppercase tracking-[0.2em] whitespace-nowrap" style={{ ...mono, color: '#756859' }}>
                Overall Progress
              </p>
              <span className="text-lg font-bold whitespace-nowrap" style={{ color: '#4a2216', marginLeft: 'auto', lineHeight: 1 }}>
                {totalPlanned}<span className="text-xs font-normal" style={{ ...mono, color: '#756859' }}> / {TOTAL_REQUIRED} cr</span>
              </span>
              <span className="text-xs whitespace-nowrap" style={{ ...mono, color: '#756859' }}>
                {pctTotal}% complete
              </span>
            </div>
            <ProgressBar completed={completedCredits} planned={plannedCredits} total={TOTAL_REQUIRED} height="9px" />
          </div>
        </main>
      </div>

      {addCourseSemId !== null && (
        <AddCourseModal
          semesterLabel={semesters.find(s => s.id === addCourseSemId)?.term ?? 'Semester'}
          onSearch={searchAllCourses}
          plannedCodes={plannedCodes}
          onAddExisting={course => placeCourse(addCourseSemId, course)}
          onAddCustom={handleAddCustomCourse}
          onClose={closeAddCourse}
        />
      )}

      {prereqError && (
        <PrereqErrorModal
          course={prereqError.course}
          message={prereqError.message}
          onClose={() => setPrereqError(null)}
          onOverride={handleOverridePrereqs}
        />
      )}
    </div>
    </AnnotationContext.Provider>
  )
}

// ── Year view toolbar button (add semester, compact toggle) ─────────────────
function CanvasButton({ onClick, title, strong, children }) {
  const [hovered, setHovered] = useState(false)
  const [pressed, setPressed] = useState(false)
  return (
    <button
      onClick={onClick}
      title={title}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => { setHovered(false); setPressed(false) }}
      onMouseDown={() => setPressed(true)}
      onMouseUp={() => setPressed(false)}
      style={{
        ...surface3D({ hovered, pressed }),
        ...mono,
        height: '30px', padding: '0 12px', borderRadius: '4px',
        fontSize: '10px', fontWeight: strong ? 700 : 400, textTransform: 'uppercase', letterSpacing: '0.14em',
        color: hovered ? '#7f1d1d' : '#4a2216',
      }}
    >
      {children}
    </button>
  )
}

// ── Sidebar entry that opens the drawer in catalog-wide search mode ─────────
function AllCoursesButton({ active, onClick }) {
  const [hovered, setHovered] = useState(false)
  const color = active ? '#f2ebe3' : hovered ? '#7f1d1d' : '#4a2216'
  return (
    <button
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        ...mono,
        width: '100%', marginBottom: '18px', padding: '8px 10px',
        display: 'flex', alignItems: 'center', gap: '8px',
        fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.12em',
        color, cursor: 'pointer', textAlign: 'left',
        backgroundColor: active ? '#7f1d1d' : hovered ? 'rgba(127,29,29,0.045)' : 'rgba(242,235,227,0.5)',
        border: `1px solid ${active || hovered ? '#7f1d1d' : '#998b7e'}`,
        borderRadius: '4px',
        transition: 'background-color 0.15s, border-color 0.15s, color 0.15s',
      }}
    >
      <svg width="12" height="12" viewBox="0 0 12 12" fill="none" style={{ flexShrink: 0 }}>
        <circle cx="5" cy="5" r="3.5" stroke="currentColor" strokeWidth="1.2" />
        <line x1="7.8" y1="7.8" x2="10.5" y2="10.5" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" />
      </svg>
      Search all courses
    </button>
  )
}

// Where a note is, for the plan-wide list: "CS 2420 · Fall 2026", "Fall 2026" or "Whole plan"
function noteLabel(note, semesters) {
  const sem = semesters.find(s => s.id === note.semester_id)
  const course = note.course_id != null && semesters.flatMap(s => s.courses).find(c => c.id === note.course_id)
  if (course) return sem ? `${course.code} · ${sem.term}` : course.code
  return sem ? sem.term : 'Whole plan'
}
