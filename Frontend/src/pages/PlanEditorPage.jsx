import { useState, useEffect, useRef, useMemo, useCallback } from 'react'
import { mono, progress, surface3D } from '../constants/theme'
import { TOTAL_REQUIRED, FULL_TIME_MIN, HEAVY_LOAD } from '../constants/planEditorData'
import {
  getSemesters,
  createSemester,
  deleteSemester,
  createShareLink,
  getSlotOptions,
  fillSlot,
  deleteSlot,
  addCourseToSemester,
  moveCourseToSemester,
  removeCourseFromSem,
  setSemesterFullTime,
  getPlanPrograms,
  getPrograms,
  addProgramToPlan,
  removeProgramFromPlan,
  getProgramRequirements,
  getUnscheduled,
  removeUnscheduled,
  getGenEdRequirements,
  getSpecialRequirements,
  getCourse,
  searchCourses,
  getPrereqIssues,
  getTermWarnings,
  setSemesterKind,
  addPlaceholder,
  setAbroadApproval,
  createCourse,
  getCompletedCourses,
  addCompletedCourse,
  removeCompletedCourse,
  getTransferCredits,
  addTransferCredit,
  removeTransferCredit,
  generatePlans,
  applyGeneratedPlan,
  getWorkload,
  rateCourse,
  clearCourseRating,
  createAdvisorLink,
  getAnnotations,
  markAnnotationsSeen,
  resolveAnnotation,
} from '../api/index'
import { AnnotationContext } from '../lib/annotations'
import NotesButton from '../components/NotesButton'
import AnimatedGrid from '../components/AnimatedGrid'
import Button3D from '../components/Button3D'
import SemesterColumn from '../components/SemesterColumn'
import YearView from '../components/YearView'
import YearSummary from '../components/YearSummary'
import RequirementCoursesPanel from '../components/RequirementCoursesPanel'
import AddSemesterModal from '../components/AddSemesterModal'
import AddCourseModal from '../components/AddCourseModal'
import ProgressBar from '../components/ProgressBar'
import PrereqErrorModal from '../components/PrereqErrorModal'
import ConflictDetailModal from '../components/ConflictDetailModal'
import SaveIndicator from '../components/SaveIndicator'
import ReadinessLabel from '../components/ReadinessLabel'
import ConflictsPanel from '../components/ConflictsPanel'
import SemesterKindModal from '../components/SemesterKindModal'
import { semesterCredits } from '../constants/semesterKinds'
import PlanPrograms from '../components/PlanPrograms'
import UnscheduledTray from '../components/UnscheduledTray'
import { PlanContext } from '../lib/planContext'
import SlotPickerModal from '../components/SlotPickerModal'
import AlreadyPlannedModal from '../components/AlreadyPlannedModal'
import SidebarResizer from '../components/SidebarResizer'
import { useSidebarWidth, useSidebarCollapsed } from '../lib/useSidebarWidth'
import { SidebarHideButton, SidebarShowTab } from '../components/SidebarCollapse'
import { offeredTermLabels } from '../lib/termsOffered'
import { useUserEmail } from '../lib/useUserEmail'
import TutorialCoach from '../components/TutorialCoach'
import HelpMenu from '../components/HelpMenu'
import GeneratePlanModal from '../components/GeneratePlanModal'
import ScheduleBuilderExportModal from '../components/ScheduleBuilderExportModal'
import { isTutorialDone, markTutorialDone, tutorialEvent } from '../lib/tutorial'

// Where a course dragged from the Unscheduled tray comes from
const TRAY = 'tray'

// Sidebar panel key for searching the whole catalog rather than one requirement
const ALL_COURSES = 'All Courses'
// Sidebar panel key for electives: catalog search plus a starting list
const ELECTIVES = 'Electives'

// Sidebar headings for the gen-ed requirement groups the backend returns
const GEN_ED_GROUPS = [
  { group: 'general_education', label: 'General Education' },
  { group: 'bachelors',         label: "Bachelor's Degree" },
]

// Sidebar headings for the Honors and experiential learning groups
const SPECIAL_GROUPS = [
  { group: 'honors',       label: 'Honors Program' },
  { group: 'experiential', label: 'Experiential Learning' },
]
const SPECIAL_OPEN_KEY = 'degreemap.specialRequirementsOpen'

// Calendar order of terms within a year, for listing semesters in order
const TERM_SEQUENCE = { spring: 0, summer: 1, fall: 2, unsure: 3 }

// A course with transfer credit: completed, though it's in no semester
// (from the API, or already shaped, e.g. from the sidebar)
const asTransfer = course => ({ ...(course.code ? course : shapeCourse(course)), status: 'completed', transfer: true })

// Transform a backend course object into the shape the UI expects
function shapeCourse(apiCourse, completedIds = new Set()) {
  return {
    id:      apiCourse.id,
    code:    `${apiCourse.department} ${apiCourse.course_number}`,
    name:    apiCourse.name,
    credits: apiCourse.credits,
    desc:    apiCourse.description,
    offeredTerms: offeredTermLabels(apiCourse.terms_offered),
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


export default function PlanEditorPage({ plan, onBack, onLogout, onReady, onExportPdf, onOpenPlan }) {
  const [sidebarWidth, setSidebarWidth] = useSidebarWidth()
  const [sidebarCollapsed, setSidebarCollapsed] = useSidebarCollapsed()
  const userEmail = useUserEmail()
  const [activeReq, setActiveReq]             = useState(null)
  // Last opened requirement — keeps the course panel populated while it
  // slides back out after activeReq is cleared.
  const [panelReq, setPanelReq]               = useState(null)
  const openRequirement = label => { setPanelReq(label); setActiveReq(label) }
  const [semesters, setSemesters]             = useState([])
  const [categoryDefs, setCategoryDefs]       = useState([]) // [{ id, label, total, courseIds: Set, genEdGroup? }]
  const [courseCatalog, setCourseCatalog]     = useState({})
  const [completedIds, setCompletedIds]       = useState(() => new Set())
  const [transferCourses, setTransferCourses] = useState([]) // courses with transfer credit: completed, but in no semester
  const [draggedCourse, setDraggedCourse]     = useState(null)
  const [dragFromSemId, setDragFromSemId]     = useState(null)            // set when dragging a planned course
  const [draggingOver, setDraggingOver]       = useState(null)
  const [highlightedCode, setHighlightedCode] = useState(null)
  const [conflict, setConflict]               = useState(null) // { semId, course }: the flagged course whose details are open
  const [checkAnchor, setCheckAnchor]         = useState(null) // the readiness label, while the Plan check panel is open
  const [kindEditor, setKindEditor]           = useState(null) // { semId, mode: 'kind' | 'placeholder' }: the semester popup that's open
  const [allPrograms, setAllPrograms]         = useState([])   // every major/minor, for the Programs dropdown
  const [planProgramIds, setPlanProgramIds]   = useState([])
  const [programsBusy, setProgramsBusy]       = useState(false)
  const [unscheduled, setUnscheduled]         = useState([])   // the holding tray: courses from removed semesters
  const genEdsRef = useRef([])                                  // gen-ed requirements, kept for rebuilding the sidebar
  const specialsRef = useRef([])                                // Honors / experiential requirements, likewise
  const [specialOpen, setSpecialOpen] = useState(() => {
    try { return localStorage.getItem(SPECIAL_OPEN_KEY) !== 'false' } catch { return true }
  })
  const toggleSpecial = () => setSpecialOpen(open => {
    try { localStorage.setItem(SPECIAL_OPEN_KEY, String(!open)) } catch { /* private window: just don't remember */ }
    return !open
  })
  const [hoveredReq, setHoveredReq]           = useState(null)
  const [loading, setLoading]                 = useState(true)
  const [error, setError]                     = useState(null)
  const [showAddSemester, setShowAddSemester] = useState(false)
  const [addCourseSemId, setAddCourseSemId]   = useState(null)
  const [staggerIn, setStaggerIn]             = useState(false)
  const [flashSemId, setFlashSemId]           = useState(null)
  const [prereqError, setPrereqError]         = useState(null) // { course, message, semId, fromSemId?, slot? }
  const [alreadyPlanned, setAlreadyPlanned]   = useState(null) // { course, fromSemId, toSemId }: adding a course planned elsewhere
  const [slotPicker, setSlotPicker]           = useState(null) // { semId, slot }: choosing a course for an open slot
  const [prereqIssues, setPrereqIssues]       = useState(() => new Map()) // "semId:courseId" → missing[]
  const [termWarnings, setTermWarnings]       = useState(() => new Map()) // "semId:courseId" → "Spring" (when not offered there)
  const [compactCards, setCompactCards]       = useState(false)           // one line per course
  const [focusedYear, setFocusedYear]         = useState(null)            // academic year on screen (null = default)
  const prereqRequestRef = useRef(0)
  const [showShareMenu, setShowShareMenu] = useState(false)
  const [shareMessage, setShareMessage] = useState('')
  // The onboarding tour: null until we know whether this user has seen it
  const [tourRunning, setTourRunning] = useState(null)
  const [tourRun, setTourRun]         = useState(0)   // bumped to restart the tour from step one
  const [showGenerate, setShowGenerate] = useState(false)
  const [showScheduleExport, setShowScheduleExport] = useState(false)
  const [workload, setWorkload]       = useState(() => new Map()) // courseId → { difficulty, rating_count, estimated, ... }
  const [notes, setNotes]             = useState([])               // advisor notes
  const [newNoteIds, setNewNoteIds]   = useState(() => new Set())  // the ones new since the student last opened the plan

  // Re-check which planned courses have unmet prerequisites, and which sit in
  // a term they usually aren't offered. Called after any change that alters
  // course order (add, remove, delete semester); only the latest request's
  // answer is applied.
  const planId = plan?.id
  const refreshPrereqIssues = useCallback(async () => {
    if (!planId) return
    const requestId = ++prereqRequestRef.current
    try {
      const [issues, warnings] = await Promise.all([getPrereqIssues(planId), getTermWarnings(planId)])
      if (requestId !== prereqRequestRef.current) return
      setPrereqIssues(new Map(issues.map(i => [`${i.semester_id}:${i.course_id}`, i.missing])))
      setTermWarnings(new Map(warnings.map(w => [`${w.semester_id}:${w.course_id}`, w.terms_offered])))
    } catch (err) {
      console.error('Failed to check prerequisites:', err)
    }
  }, [planId])

  // Flash the target semester red and surface the popup explaining
  // which prerequisite(s) are missing.
  const reportPrereqError = (semId, course, err, fromSemId = null) => {
    setFlashSemId(semId)
    setTimeout(() => setFlashSemId(prev => (prev === semId ? null : prev)), 1100)
    setPrereqError({ course, message: err.message, semId, fromSemId })
  }

  // "I meet this course's prerequisites" from the prereq popup: place the
  // course without the check. The backend remembers the confirmation, so the
  // card isn't flagged and later courses needing the same prerequisites can follow.
  const handleOverridePrereqs = async () => {
    const { course, semId, fromSemId, slot } = prereqError
    setPrereqError(null)
    if (slot) {
      fillSlotWith(semId, slot, course, { ignorePrereqs: true })
      return
    }
    if (fromSemId != null) {
      moveCourse(fromSemId, semId, course, { ignorePrereqs: true })
      return
    }
    setSemesters(prev => prev.map(s =>
      s.id === semId ? { ...s, courses: [...s.courses, course] } : s
    ))
    try {
      await addCourseToSemester(semId, course.id, { ignorePrereqs: true })
      leaveTray(course.id)
      refreshPrereqIssues()
      tutorialEvent('course-added', { courseId: course.id })
    } catch (err) {
      console.error('Failed to add course with prerequisite override:', err)
      setSemesters(prev => prev.map(s =>
        s.id === semId ? { ...s, courses: s.courses.filter(c => c.id !== course.id) } : s
      ))
      setPrereqError({ course, message: err.message, semId })
    }
  }

  // "Copy share link" from the Share menu: create a public read-only URL
  // for this plan, then copy it to the user's clipboard.
  const handleCopyShareLink = async () => {
  try {
    setShareMessage('Creating link…')

    const { token } = await createShareLink(plan.id)

    const shareLink =
      `${window.location.origin}/share/${encodeURIComponent(token)}`

    await navigator.clipboard.writeText(shareLink)

    setShareMessage('Share link copied!')
  } catch (error) {
    setShareMessage('Could not create a share link.')
  }
}

  // "Copy advisor link": like the share link, but whoever has it can leave notes
  const handleCopyAdvisorLink = async () => {
    try {
      setShareMessage('Creating link…')
      const { token } = await createAdvisorLink(plan.id)
      await navigator.clipboard.writeText(`${window.location.origin}/advise/${encodeURIComponent(token)}`)
      setShareMessage('Advisor link copied! Whoever has it can see this plan and leave notes.')
    } catch {
      setShareMessage('Could not create an advisor link.')
    }
  }

  // Kept in a ref so the load effect can call the latest onReady without
  // needing it in its dependency array (it changes identity once the page
  // transition finishes, which must not re-trigger the data load).
  const onReadyRef = useRef(onReady)
  useEffect(() => { onReadyRef.current = onReady }, [onReady])

  // Requirement categories for the sidebar: every program's, plus the gen eds.
  // Returns them, and (as courseId -> course) the courses they list.
  const applyRequirements = useCallback((categoryArrays, genEds, completed) => {
    // Gen-ed requirements ride along as categories, so progress, the
    // course panel and drag-and-drop treat them like any requirement
    const allCategories = [
      ...categoryArrays.flat(),
      ...genEds.map(g => ({
        id: `gen-ed-${g.code}`, name: g.name, required_credits: g.required_credits,
        courses: g.courses, genEdGroup: g.group, genEdCode: g.code,
      })),
      // Honors and experiential learning: tracked, but not part of the degree's
      // credits (so they don't take from electives or show in Plan check)
      ...specialsRef.current.map(r => ({
        id: `special-${r.code}`, name: r.name, required_credits: r.required_credits,
        courses: r.courses, specialGroup: r.group, rule: r.rule, description: r.description,
      })),
    ]

    setCategoryDefs(allCategories.map(cat => ({
      id:        cat.id,
      label:     cat.name,
      total:     cat.required_credits,
      courseIds: new Set(cat.courses.map(c => c.id)),
      genEdGroup: cat.genEdGroup,
      genEdCode: cat.genEdCode,
      specialGroup: cat.specialGroup,
      rule: cat.rule,
      description: cat.description,
    })))

    const catalog = {}
    allCategories.forEach(cat => {
      catalog[cat.name] = cat.courses.map(c => ({
        ...shapeCourse(c, completed),
        prerequisites: [],
        satisfies:     [cat.name],
      }))
    })
    setCourseCatalog(catalog)
    return buildCourseMap(allCategories, completed)
  }, [])

  // Advisor notes: the new ones keep a NEW tag for this visit, and stop counting
  // as new on the dashboard once the plan is open
  useEffect(() => {
    if (!planId) return
    let live = true
    getAnnotations(planId)
      .then(found => {
        if (!live) return
        setNotes(found)
        const fresh = found.filter(n => !n.seen_by_student)
        setNewNoteIds(new Set(fresh.map(n => n.id)))
        if (fresh.length) markAnnotationsSeen(planId).catch(err => console.error('Failed to mark notes seen:', err))
      })
      .catch(err => console.error('Failed to load advisor notes:', err))
    return () => { live = false }
  }, [planId])

  // Every program, for adding one to the plan
  useEffect(() => {
    getPrograms().then(setAllPrograms).catch(err => console.error('Failed to load programs:', err))
  }, [])

  // Add or remove a major/minor, then rebuild the sidebar's requirements
  const changeProgram = async (programId, add) => {
    setProgramsBusy(true)
    try {
      await (add ? addProgramToPlan(plan.id, programId) : removeProgramFromPlan(plan.id, programId))
      if (add) tutorialEvent('program-added')
      const ids = await getPlanPrograms(plan.id)
      setPlanProgramIds(ids)
      const categoryArrays = await Promise.all(ids.map(pid => getProgramRequirements(pid)))
      applyRequirements(categoryArrays, genEdsRef.current, completedIds)
      setActiveReq(null)
    } catch (err) {
      console.error('Failed to change programs:', err)
    } finally {
      setProgramsBusy(false)
    }
  }

  // ── Initial data load ─────────────────────────────────────────
  useEffect(() => {
    if (!plan?.id) return
    setLoading(true)

    Promise.all([
      getSemesters(plan.id),
      getPlanPrograms(plan.id),
      getCompletedCourses().catch(() => []),
      // Gen eds are a bonus section; the plan still works without them
      getGenEdRequirements().catch(err => { console.error('Failed to load gen eds:', err); return [] }),
      getTransferCredits().catch(() => []),
      getUnscheduled(plan.id).catch(() => []),
      getSpecialRequirements().catch(err => { console.error('Failed to load honors/experiential requirements:', err); return [] }),
    ])
      .then(async ([rawSemesters, programIds, completedCourses, genEds, transfers, trayIds, specials]) => {
        specialsRef.current = specials
        const completed = new Set(completedCourses.map(c => c.id))
        setCompletedIds(completed)
        setTransferCourses(transfers.map(asTransfer))

        // Load requirements from ALL linked programs, merge into one flat list
        setPlanProgramIds(programIds)
        genEdsRef.current = genEds
        const categoryArrays = programIds.length > 0
          ? await Promise.all(programIds.map(pid => getProgramRequirements(pid)))
          : []
        const map = applyRequirements(categoryArrays, genEds, completed)

        // Courses placed in a semester but not tied to any requirement
        // category (e.g. custom classes) won't be in `map` — fetch them
        // directly so they don't silently disappear on reload.
        const plannedIds = new Set([...rawSemesters.flatMap(sem => sem.courses ?? []), ...trayIds])
        const missingIds = [...plannedIds].filter(id => !map[id])
        const fetchedCourses = await Promise.all(missingIds.map(id => getCourse(id).catch(() => null)))
        fetchedCourses.forEach(c => { if (c) map[c.id] = shapeCourse(c, completed) })
        setUnscheduled(trayIds.map(id => map[id]).filter(Boolean).map(c => ({ ...c })))

        const termLabel = t =>
          t.charAt(0) + t.slice(1).toLowerCase()

        const shapedSemesters = rawSemesters.map(sem => ({
          id:      sem.id,
          plan_id: sem.plan_id,
          term:    sem.title ?? `${termLabel(sem.term)} ${sem.year}`,
          _term:   sem.term,
          _year:   sem.year,
          is_full_time: sem.is_full_time !== false,
          kind:    sem.kind ?? 'regular',
          note:    sem.note ?? null,
          courses: (sem.courses ?? [])
            .map(id => map[id] ? { ...map[id], abroadApproved: (sem.approved_courses ?? []).includes(id) } : null)
            .filter(Boolean),
          slots:   sem.slots ?? [],
        }))
        setSemesters(shapedSemesters)
        refreshPrereqIssues()
      })
      .catch(err => setError(err.message))
      .finally(() => {
        setLoading(false)
        onReadyRef.current?.()
        // Kick off the staggered entrance, then clear the flag once the
        // cascade is done so later additions just pop in without delay.
        setStaggerIn(true)
        setTimeout(() => setStaggerIn(false), 3200)
      })
  }, [plan?.id, refreshPrereqIssues, applyRequirements])

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') setActiveReq(null) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // ── Derived state ─────────────────────────────────────────────
  const scheduled     = semesters.flatMap(s => s.courses)
  const plannedCodes  = new Set(scheduled.map(c => c.code))
  const transferCodes = new Set(transferCourses.map(c => c.code))
  // Everything that counts toward the degree: the semesters' courses, plus
  // transfer credit (completed, in no semester; counted once if also planned)
  // Study abroad placeholder credits count too, as planned credits in no
  // requirement (so toward electives).
  const allCourses = useMemo(() => {
    const inSemesters = semesters.flatMap(s => s.courses)
    const codes = new Set(inSemesters.map(c => c.code))
    const placeholders = semesters.flatMap(s => (s.slots ?? []).filter(x => x.is_placeholder).map(x => ({
      id: `placeholder-${x.id}`, code: `placeholder-${x.id}`, name: x.label, credits: x.credits, status: 'planned',
    })))
    return [...inSemesters, ...transferCourses.filter(c => !codes.has(c.code)), ...placeholders]
  }, [semesters, transferCourses])
  const completedCredits = allCourses.reduce((s, c) => s + (c.status === 'completed' ? c.credits : 0), 0)
  const plannedCredits   = allCourses.reduce((s, c) => s + (c.status !== 'completed' ? c.credits : 0), 0)
  const totalPlanned = completedCredits + plannedCredits
  const pctTotal     = Math.round((totalPlanned / TOTAL_REQUIRED) * 100)

  // Per-requirement completed/planned credit split, derived from which
  // planned courses fall in each category's course set.
  const requirements = useMemo(() => categoryDefs.map(cat => {
    let catCompleted = 0
    let catPlanned = 0
    if (cat.rule === 'abroad_credits') {
      semesters.filter(s => s.kind === 'abroad').forEach(s => {
        s.courses.forEach(c => { if (c.status === 'completed') catCompleted += c.credits; else catPlanned += c.credits })
        ;(s.slots ?? []).forEach(x => { if (x.is_placeholder) catPlanned += x.credits })
      })
    } else {
      allCourses.forEach(c => {
        if (!cat.courseIds.has(c.id)) return
        if (c.status === 'completed') catCompleted += c.credits
        else catPlanned += c.credits
      })
    }
    return {
      id: cat.id, label: cat.label, total: cat.total, genEdGroup: cat.genEdGroup, genEdCode: cat.genEdCode,
      specialGroup: cat.specialGroup, rule: cat.rule, title: cat.description ? `${cat.label}: ${cat.description}` : undefined,
      completedCredits: catCompleted, plannedCredits: catPlanned,
    }
  }), [categoryDefs, allCourses, semesters])
  const specialRequirements = requirements.filter(r => r.specialGroup)
  const degreeRequirements  = requirements.filter(r => !r.specialGroup)
  const programRequirements = requirements.filter(r => !r.genEdGroup && !r.specialGroup)
  const genEdRequirements   = requirements.filter(r => r.genEdGroup)
  const genEdsLeft = genEdRequirements.filter(r => r.completedCredits + r.plannedCredits < r.total).length
  // Everything the header's Plan check label counts and its panel lists, in plan order. Completed courses
  // aren't flagged: they were already taken.
  const planIssues = (() => {
    const prereqs = [], terms = [], loads = [], pending = []
    semesters.forEach(s => {
      // Study abroad: a reminder for each course and placeholder awaiting approval
      if (s.kind === 'abroad') {
        s.courses.forEach(c => { if (c.status !== 'completed' && !c.abroadApproved) pending.push({ semId: s.id, semLabel: s.term, label: c.code, code: c.code }) })
        for (const x of s.slots ?? []) {
          if (x.is_placeholder) pending.push({ semId: s.id, semLabel: s.term, label: `${x.label} (${x.credits} cr)` })
        }
      }
      if (s.kind === 'gap') return
      s.courses.forEach(c => {
        if (c.status === 'completed') return
        const missing = prereqIssues.get(`${s.id}:${c.id}`)
        if (missing?.length > 0) prereqs.push({ semId: s.id, semLabel: s.term, course: c, missing })
        const offered = termWarnings.get(`${s.id}:${c.id}`)
        if (offered) terms.push({ semId: s.id, semLabel: s.term, course: c, offered })
      })
      // Same rules as the semester's own warnings
      const credits = semesterCredits(s)
      if (s.is_full_time !== false && credits > 0 && credits < FULL_TIME_MIN) {
        loads.push({ semId: s.id, semLabel: s.term, credits, kind: 'short', limit: FULL_TIME_MIN })
      } else if (credits > HEAVY_LOAD) {
        loads.push({ semId: s.id, semLabel: s.term, credits, kind: 'heavy', limit: HEAVY_LOAD })
      }
    })
    const groups = degreeRequirements
      .filter(r => r.completedCredits + r.plannedCredits < r.total)
      .map(r => ({ label: r.label, short: r.total - r.completedCredits - r.plannedCredits }))
    return { prereqs, terms, loads, groups, pending }
  })()

  // Electives: the credits a degree needs beyond its requirements to reach
  // TOTAL_REQUIRED. Like a degree audit, each course's credits go to its
  // requirements first, but only as many as those still need; the rest
  // counts as elective credit. (A course in two requirements fills both
  // bars with the same credits.) The target is TOTAL_REQUIRED minus what the
  // requirements use, planned or still missing, so it holds steady as
  // courses are added and fills exactly when Overall Progress does once
  // every requirement is met. Until then it's an estimate: a future course
  // that fills two requirements at once would leave room for more electives.
  const electiveAllocation = useMemo(() => {
    const degreeCategories = categoryDefs.filter(cat => !cat.specialGroup)
    const remaining = new Map(degreeCategories.map(cat => [cat.id, cat.total]))
    let reqApplied = 0, completed = 0, planned = 0
    // Completed courses claim requirement space before planned ones
    const ordered = [...allCourses].sort((a, b) => (a.status === 'completed' ? 0 : 1) - (b.status === 'completed' ? 0 : 1))
    ordered.forEach(c => {
      let applied = 0
      degreeCategories.forEach(cat => {
        if (!cat.courseIds.has(c.id)) return
        const take = Math.min(c.credits, remaining.get(cat.id))
        remaining.set(cat.id, remaining.get(cat.id) - take)
        applied = Math.max(applied, take)
      })
      reqApplied += applied
      const extra = c.credits - applied
      if (c.status === 'completed') completed += extra
      else planned += extra
    })
    const reqMissing = [...remaining.values()].reduce((sum, r) => sum + Math.max(0, r), 0)
    return { remaining, reqApplied, reqMissing, completed, planned }
  }, [categoryDefs, allCourses])

  const electives = {
    id: 'electives', label: ELECTIVES,
    total: Math.max(0, TOTAL_REQUIRED - electiveAllocation.reqApplied - electiveAllocation.reqMissing),
    completedCredits: electiveAllocation.completed, plannedCredits: electiveAllocation.planned,
    title: `Credits beyond your requirements count here, toward the ${TOTAL_REQUIRED} credits a degree needs`,
  }

  // Starting list for the Electives panel, so it isn't a blank search box:
  // lower-division gen-ed courses (broad intro courses meant for any major)
  // that would count as electives right now -- not in the plan's program
  // requirements, and not in a gen ed that still needs credits (it would
  // fill that bar instead; it's listed under that gen ed meanwhile).
  const electiveSuggestions = useMemo(() => {
    const { remaining } = electiveAllocation
    const fillsRequirement = c => categoryDefs.some(cat =>
      !cat.specialGroup && cat.courseIds.has(c.id) && (!cat.genEdGroup || remaining.get(cat.id) > 0))
    const byId = new Map()
    categoryDefs.filter(c => c.genEdGroup).forEach(cat =>
      (courseCatalog[cat.label] ?? []).forEach(c => {
        if (byId.has(c.id) || fillsRequirement(c)) return
        if (Number(c.code.split(' ').pop()) >= 3000) return
        byId.set(c.id, c)
      })
    )
    return [...byId.values()].sort((a, b) => a.code.localeCompare(b.code, undefined, { numeric: true }))
  }, [categoryDefs, courseCatalog, electiveAllocation])

  // Catalog-wide search for the drawer's "All Courses" mode. Results are
  // shaped like requirement courses so drag/drop and the info modal just work.
  const searchAllCourses = useCallback(async (query) => {
    const results = await searchCourses(query)
    return results.map(c => ({
      ...shapeCourse(c, completedIds),
      prerequisites: [],
      satisfies:     categoryDefs.filter(cat => cat.courseIds.has(c.id)).map(cat => cat.label),
    }))
  }, [completedIds, categoryDefs])

  // ── Mutations ─────────────────────────────────────────────────
  // Place a catalog course in a semester, optimistically. Its status carries
  // over -- it's already 'completed' if the user has marked that course
  // complete elsewhere in the plan.
  const placeCourse = async (semId, course) => {
    // A course can be planned once. If it already is, offer to move it here.
    const existing = semesters.find(s => s.courses.some(c => c.id === course.id))
    if (existing) {
      if (existing.id !== semId) {
        setAlreadyPlanned({ course: existing.courses.find(c => c.id === course.id), fromSemId: existing.id, toSemId: semId })
      }
      return
    }
    const newCourse = { ...course }
    setSemesters(prev => prev.map(s =>
      s.id === semId ? { ...s, courses: [...s.courses, newCourse] } : s
    ))
    try {
      await addCourseToSemester(semId, course.id)
      leaveTray(course.id)
      refreshPrereqIssues()
      tutorialEvent('course-added', { courseId: course.id })
    } catch (err) {
      console.error('Failed to add course:', err)
      setSemesters(prev => prev.map(s =>
        s.id === semId ? { ...s, courses: s.courses.filter(c => c.id !== newCourse.id) } : s
      ))
      // The page's copy of the plan was out of date: the course is planned elsewhere
      if (err.message?.includes('already exists in another semester')) {
        const fresh = await getSemesters(plan.id).catch(() => [])
        const from = fresh.find(s => s.courses?.includes(course.id))
        if (from) {
          setAlreadyPlanned({ course: newCourse, fromSemId: from.id, toSemId: semId, fromLabel: from.title })
          return
        }
      }
      reportPrereqError(semId, newCourse, err)
    }
  }

  // Move a planned course to another semester, optimistically. The server
  // checks its prerequisites against the new semester; on failure it goes
  // back where it was and the prereq popup offers "I meet this course's prerequisites".
  const moveCourse = async (fromSemId, toSemId, course, { ignorePrereqs = false } = {}) => {
    // A study abroad approval belongs to its semester, so a moved course loses it
    const moved = { ...course, abroadApproved: false }
    const shift = (from, to) => prev => prev.map(s =>
      s.id === from ? { ...s, courses: s.courses.filter(c => c.id !== course.id) }
      : s.id === to ? { ...s, courses: [...s.courses, to === toSemId ? moved : course] }
      : s
    )
    setSemesters(shift(fromSemId, toSemId))
    try {
      await moveCourseToSemester(toSemId, course.id, fromSemId, { ignorePrereqs })
      refreshPrereqIssues()
      tutorialEvent('course-moved')
    } catch (err) {
      console.error('Failed to move course:', err)
      setSemesters(shift(toSemId, fromSemId))
      reportPrereqError(toSemId, course, err, fromSemId)
    }
  }

  // ── Open slots ("Gen Ed (DV)", "CS Elective") from a premade track ──
  // The courses that can fill one, shaped like the rest of the page's courses
  const loadSlotOptions = useCallback(async slotId => {
    const { description, courses } = await getSlotOptions(slotId)
    return { description, courses: courses.map(c => shapeCourse(c, completedIds)) }
  }, [completedIds])

  // Put a course in a slot's place, optimistically. On a prerequisite failure the
  // slot comes back and the prereq popup offers "I meet this course's prerequisites".
  const fillSlotWith = async (semId, slot, course, { ignorePrereqs = false } = {}) => {
    const swap = (remove, add) => prev => prev.map(s => s.id !== semId ? s : {
      ...s,
      slots:   remove ? s.slots.filter(x => x.id !== slot.id) : [...s.slots, slot].sort((a, b) => a.sort_order - b.sort_order),
      courses: add ? [...s.courses, course] : s.courses.filter(c => c.id !== course.id),
    })
    setSemesters(swap(true, true))
    try {
      await fillSlot(slot.id, course.id, { ignorePrereqs })
      leaveTray(course.id)
      refreshPrereqIssues()
      tutorialEvent('course-added', { courseId: course.id })
    } catch (err) {
      console.error('Failed to fill slot:', err)
      setSemesters(swap(false, false))
      reportPrereqError(semId, course, err)
      setPrereqError(prev => prev && { ...prev, slot })
    }
  }

  const handlePickForSlot = course => {
    const { semId, slot } = slotPicker
    setSlotPicker(null)
    fillSlotWith(semId, slot, course)
  }

  const handleDismissSlot = async (semId, slot) => {
    const without = prev => prev.map(s => s.id === semId ? { ...s, slots: s.slots.filter(x => x.id !== slot.id) } : s)
    setSemesters(without)
    try {
      await deleteSlot(slot.id)
    } catch (err) {
      console.error('Failed to remove slot:', err)
      setSemesters(prev => prev.map(s => s.id === semId
        ? { ...s, slots: [...s.slots, slot].sort((a, b) => a.sort_order - b.sort_order) } : s))
    }
  }

  // Bring a semester into view (its year)
  const jumpToSemester = semId => {
    const sem = semesters.find(s => s.id === semId)
    if (sem) setFocusedYear(academicYear(sem))
  }

  // Bring a planned course into view: switch to its year and outline it briefly
  const jumpToCourse = code => {
    const sem = semesters.find(s => s.courses.some(c => c.code === code))
    if (!sem) return
    setConflict(null)
    setFocusedYear(academicYear(sem))
    setHighlightedCode(code)
    setTimeout(() => setHighlightedCode(current => (current === code ? null : current)), 2500)
  }

  // Workload for every planned course, fetched for the ones not loaded yet
  const plannedIdsKey = [...new Set(semesters.flatMap(s => s.courses.map(c => c.id)))].sort((a, b) => a - b).join(',')
  useEffect(() => {
    if (!plannedIdsKey) return
    let live = true
    const missing = plannedIdsKey.split(',').map(Number).filter(id => !workload.has(id))
    if (missing.length === 0) return
    getWorkload(missing)
      .then(rows => { if (live) setWorkload(prev => new Map([...prev, ...rows.map(w => [w.course_id, w])])) })
      .catch(err => console.error('Failed to load workload:', err))
    return () => { live = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only refetch when the planned courses change
  }, [plannedIdsKey])

  const saveRating = async (courseId, difficulty, hours) => {
    const updated = await (difficulty == null ? clearCourseRating(courseId) : rateCourse(courseId, difficulty, hours))
    setWorkload(prev => new Map(prev).set(courseId, updated))
    return updated
  }

  // For components deep in the page, e.g. the course info popup, which offers
  // transfer credit (and its undo) for any course, including ones in semesters
  const planContext = {
    satisfiesFor: courseId => categoryDefs.filter(cat => cat.courseIds.has(courseId)).map(cat => cat.label),
    isTransfer:   courseId => transferCourses.some(c => c.id === courseId),
    setTransfer:  (course, on) => setTransferCredit(course, on),
    workloadFor:  courseId => workload.get(courseId),
    saveRating,
  }

  const endDrag = useCallback(() => {
    setDraggedCourse(null)
    setDragFromSemId(null)
    setDraggingOver(null)
  }, [])

  const handleDrop = (semId) => {
    if (!draggedCourse) return
    const course = draggedCourse
    const fromSemId = dragFromSemId
    endDrag()
    // A gap semester has no classes (the column says so while dragging over it)
    if (semesters.find(s => s.id === semId)?.kind === 'gap') {
      setFlashSemId(semId)
      setTimeout(() => setFlashSemId(prev => (prev === semId ? null : prev)), 1100)
      return
    }
    if (fromSemId == null || fromSemId === TRAY) placeCourse(semId, course)
    else if (fromSemId !== semId) moveCourse(fromSemId, semId, course)
  }

  // A dragged semester card can unmount mid-drag (holding it over a year
  // arrow switches years), and then its dragend never fires. Mouse events
  // are suppressed during a native drag, so the first one after means the
  // drag is over.
  useEffect(() => {
    if (!draggedCourse) return
    window.addEventListener('mousemove', endDrag, { once: true })
    return () => window.removeEventListener('mousemove', endDrag)
  }, [draggedCourse, endDrag])

  const handleAddSemester = async (term, year, kind = 'regular', note = '') => {
    const termLabel = t => t.charAt(0).toUpperCase() + t.slice(1)
    const title = `${termLabel(term)} ${year}`
    const newSem = await createSemester({ plan_id: plan.id, title, term, year, kind, note: note || null })
    // Bring the new semester's year into view
    if (newSem.year != null) setFocusedYear(academicYear({ _term: newSem.term, _year: newSem.year }))
    setSemesters(prev => [...prev, {
      id:      newSem.id,
      plan_id: newSem.plan_id,
      term:    newSem.title ?? title,
      _term:   newSem.term,
      _year:   newSem.year,
      is_full_time: newSem.is_full_time !== false,
      kind:    newSem.kind ?? kind,
      note:    newSem.note ?? null,
      courses: [],
      slots:   [],
    }])
  }

  // Make a semester regular, study abroad or a gap. Not optimistic: the
  // server refuses to make a semester with courses a gap, and the popup
  // shows why.
  const handleSetKind = async (semId, kind, note, isFullTime) => {
    const sem = semesters.find(s => s.id === semId)
    if (kind !== sem?.kind || (note || null) !== (sem?.note ?? null)) {
      const updated = await setSemesterKind(semId, kind, note || null)
      setSemesters(prev => prev.map(s => s.id === semId ? { ...s, kind: updated.kind, note: updated.note } : s))
      refreshPrereqIssues()   // study abroad has no "usually offered" warnings
    }
    if (isFullTime != null && kind !== 'gap' && isFullTime !== (sem?.is_full_time !== false)) {
      await handleSetFullTime(semId, isFullTime)
    }
  }

  // A study abroad course approved by the study abroad office, or not yet (optimistic)
  const handleSetApproval = async (semId, courseId, approved) => {
    const set = value => setSemesters(prev => prev.map(s => s.id !== semId ? s
      : { ...s, courses: s.courses.map(c => c.id === courseId ? { ...c, abroadApproved: value } : c) }))
    set(approved)
    try {
      await setAbroadApproval(semId, courseId, approved)
    } catch (err) {
      console.error('Failed to update approval:', err)
      set(!approved)
    }
  }

  // Study abroad credits not matched to a U course yet
  const handleAddPlaceholder = async (semId, label, credits) => {
    const slot = await addPlaceholder(semId, label, credits)
    setSemesters(prev => prev.map(s => s.id === semId ? { ...s, slots: [...(s.slots ?? []), slot] } : s))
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
    refreshPrereqIssues()
    tutorialEvent('course-added', { courseId: newCourse.id })
  }

  // Its courses aren't lost: they go to the Unscheduled tray below the plan
  const handleDeleteSemester = async (semId) => {
    const backup = semesters.find(s => s.id === semId)
    const moved = backup?.courses ?? []
    setSemesters(prev => prev.filter(s => s.id !== semId))
    setUnscheduled(prev => [...prev, ...moved.filter(c => !prev.some(p => p.id === c.id))])
    try {
      await deleteSemester(semId)
      refreshPrereqIssues()
    } catch (err) {
      console.error('Failed to delete semester:', err)
      if (backup) setSemesters(prev => [...prev, backup])
      setUnscheduled(prev => prev.filter(c => !moved.some(m => m.id === c.id)))
    }
  }

  const leaveTray = courseId => setUnscheduled(prev => prev.filter(c => c.id !== courseId))

  // × in the tray: the course leaves the plan
  const handleRemoveFromTray = async course => {
    leaveTray(course.id)
    try {
      await removeUnscheduled(plan.id, course.id)
    } catch (err) {
      console.error('Failed to remove unscheduled course:', err)
      setUnscheduled(prev => [...prev, course])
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
      refreshPrereqIssues()
    } catch (err) {
      console.error('Failed to remove course:', err)
      if (removed) {
        setSemesters(prev => prev.map(s =>
          s.id === semId ? { ...s, courses: [...s.courses, removed] } : s
        ))
      }
    }
  }

  // A generated plan is saved as a new plan (with this one's programs), then opened
  const saveGeneratedPlan = async (variant, prior, name) => {
    const semesters = [...prior, ...variant.semesters].map(s => ({
      term: s.term, year: s.year, title: s.title, course_ids: s.courses.map(c => c.id), elective_slots: s.elective_slots,
    }))
    const created = await applyGeneratedPlan(plan.id, { name, semesters })
    setShowGenerate(false)
    onOpenPlan?.(created)
  }

  // ── Onboarding tour ───────────────────────────────────────────
  // A first-time user gets it once the plan has loaded
  if (tourRunning === null && !loading && userEmail) setTourRunning(!isTutorialDone(userEmail))

  const finishTour = () => {
    setTourRunning(false)
    if (userEmail) markTutorialDone(userEmail)
  }
  const replayTour = () => {
    setTourRun(n => n + 1)
    setTourRunning(true)
  }

  // Get each step's element on screen before the tour rings it
  const prepareTourStep = id => {
    if (id === 'program' || id === 'add') {
      if (sidebarCollapsed) setSidebarCollapsed(false)
      if (id === 'program') setActiveReq(null)
    }
    if (id === 'conflict' && planIssues.prereqs.length > 0) jumpToSemester(planIssues.prereqs[0].semId)
  }

  // ── Render ────────────────────────────────────────────────────
  // One sidebar row: name, credits and progress. Clicking it slides in the
  // requirement's courses.
  // Record (or undo) transfer credit for a course, optimistically
  const setTransferCredit = async (course, on) => {
    const apply = add => setTransferCourses(prev => add
      ? [...prev.filter(c => c.id !== course.id), asTransfer(course)]
      : prev.filter(c => c.id !== course.id))
    apply(on)
    try {
      await (on ? addTransferCredit(course.id) : removeTransferCredit(course.id))
      refreshPrereqIssues()
    } catch (err) {
      console.error('Failed to update transfer credit:', err)
      apply(!on)
    }
  }

  const renderRequirementRow = req => {
    const active  = activeReq === req.label
    const hovered = hoveredReq === req.label
    return (
      <button
        key={req.label}
        onClick={() => openRequirement(req.panel ?? req.label)}
        onMouseEnter={() => setHoveredReq(req.label)}
        onMouseLeave={() => setHoveredReq(null)}
        title={req.title ?? req.label}
        style={{
          width: '100%', textAlign: 'left', border: 'none',
          background: active ? '#7f1d1d' : hovered ? 'rgba(127,29,29,0.08)' : 'transparent',
          borderRadius: '5px', padding: '5px 10px 6px', cursor: 'pointer',
          display: 'flex', flexDirection: 'column', gap: '4px',
          transition: 'background 0.15s',
        }}
      >
        {/* Name gets the full row width, and a long one wraps
            rather than being truncated or running into the credits. A
            slash ("Social/Behavioral") is a place it may break. */}
        <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', width: '100%' }}>
          <span className="uppercase tracking-[0.06em]"
            style={{ ...mono, fontSize: '12px', color: active ? '#f2ebe3' : '#4a2216', lineHeight: '1.3', transition: 'color 0.15s', flex: '1 1 auto', minWidth: 0, overflowWrap: 'anywhere' }}>
            {req.label.replaceAll('/', '/\u200b')}
          </span>
          <span className="whitespace-nowrap"
            style={{ ...mono, fontSize: '11px', color: active ? 'rgba(242,235,227,0.65)' : '#756859', lineHeight: '1.3', transition: 'color 0.15s', flex: '0 0 auto' }}>
            {req.completedCredits + req.plannedCredits}/{req.total} cr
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
  }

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

  // The student reads the notes here and marks them done; the advisor writes them
  const annotations = {
    notes,
    newIds: newNoteIds,
    canResolve: true,
    resolve: async (note, resolved) => {
      const set = value => setNotes(prev => prev.map(n => (n.id === note.id ? { ...n, resolved: value } : n)))
      set(resolved)
      try {
        await resolveAnnotation(plan.id, note.id, resolved)
      } catch (err) {
        console.error('Failed to update note:', err)
        set(!resolved)
      }
    },
    labelFor: note => {
      const sem = semesters.find(s => s.id === note.semester_id)
      const course = note.course_id != null && scheduled.find(c => c.id === note.course_id)
      if (course) return sem ? `${course.code} · ${sem.term}` : course.code
      return sem ? sem.term : 'Whole plan'
    },
  }

  return (
    <PlanContext.Provider value={planContext}>
    <AnnotationContext.Provider value={annotations}>
      <div style={{ backgroundColor: '#f1eeeb', height: '100vh', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <AnimatedGrid />
        {/* Nav */}
        <nav
          className="relative"
          style={{
            backgroundColor: 'transparent',
            flexShrink: 0,
            position: 'relative',
            zIndex: 100,
            overflow: 'visible',
          }}
        >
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
                {plan?.name ?? 'Degree Plan'}
              </span>
              {!loading && (
                <ReadinessLabel
                  issues={planIssues}
                  creditsShort={Math.max(0, TOTAL_REQUIRED - totalPlanned)}
                  totalRequired={TOTAL_REQUIRED}
                  expanded={!!checkAnchor}
                  onClick={e => {
                    const el = e.currentTarget
                    if (!checkAnchor) tutorialEvent('plan-check-opened')
                    setCheckAnchor(a => (a ? null : el))
                  }}
                />
              )}
            </div>
            <div className="flex items-center gap-6">
              <NotesButton label="Advisor notes" />
              <Button3D onClick={onBack} style={{ fontSize: '10px', letterSpacing: '0.14em' }}>
                ← Dashboard
              </Button3D>
              <SaveIndicator />
              <span className="text-xs" style={{ ...mono, color: '#756859' }}>{userEmail}</span>
              <Button3D onClick={onLogout} tone="danger" style={{ fontSize: '10px', letterSpacing: '0.14em' }}>
                Sign Out
              </Button3D>
              <div style={{ position: 'relative' }}>
              <Button3D
                  onClick={() => {
                    setShowShareMenu(current => !current)
                    setShareMessage('')
                  }}
                  style={{fontSize: '10px', letterSpacing: '0.14em'}}
              >
                Share Plan
              </Button3D>

              {showShareMenu && (
                  <div
                      style={{
                        position: 'absolute',
                        top: 'calc(100% + 8px)',
                        right: 0,
                        zIndex: 30,
                        width: '185px',
                        padding: '6px',
                        border: '1px solid #998b7e',
                        borderRadius: '6px',
                        backgroundColor: '#f2ebe3',
                        boxShadow: '0 8px 20px rgba(74, 34, 22, 0.18)',
                      }}
                  >
                    <button
                        type="button"
                        onClick={handleCopyShareLink}
                        style={{
                          ...mono,
                          width: '100%',
                          padding: '9px 10px',
                          border: 'none',
                          borderRadius: '4px',
                          background: 'transparent',
                          color: '#4a2216',
                          cursor: 'pointer',
                          textAlign: 'left',
                          fontSize: '10px',
                          fontWeight: 700,
                          letterSpacing: '0.06em',
                          textTransform: 'uppercase',
                        }}
                    >
                      Copy share link
                    </button>

                    <button
                        type="button"
                        onClick={handleCopyAdvisorLink}
                        title="A link your advisor can use to leave notes on courses and semesters"
                        style={{
                          ...mono,
                          width: '100%',
                          padding: '9px 10px',
                          border: 'none',
                          borderRadius: '4px',
                          background: 'transparent',
                          color: '#4a2216',
                          cursor: 'pointer',
                          textAlign: 'left',
                          fontSize: '10px',
                          fontWeight: 700,
                          letterSpacing: '0.06em',
                          textTransform: 'uppercase',
                        }}
                    >
                      Copy advisor link
                    </button>

                    <button
                        type="button"
                        onClick={() => {
                          setShowShareMenu(false)
                          onExportPdf()
                        }}
                        style={{
                          ...mono,
                          width: '100%',
                          padding: '9px 10px',
                          border: 'none',
                          borderRadius: '4px',
                          background: 'transparent',
                          color: '#4a2216',
                          cursor: 'pointer',
                          textAlign: 'left',
                          fontSize: '10px',
                          fontWeight: 700,
                          letterSpacing: '0.06em',
                          textTransform: 'uppercase',
                        }}
                    >
                      Export as PDF
                    </button>

                    <button
                        type="button"
                        onClick={() => {
                          setShowShareMenu(false)
                          setShowScheduleExport(true)
                        }}
                        title="Your semesters' courses, laid out for the U's Schedule Builder"
                        style={{
                          ...mono,
                          width: '100%',
                          padding: '9px 10px',
                          border: 'none',
                          borderRadius: '4px',
                          background: 'transparent',
                          color: '#4a2216',
                          cursor: 'pointer',
                          textAlign: 'left',
                          fontSize: '10px',
                          fontWeight: 700,
                          letterSpacing: '0.06em',
                          textTransform: 'uppercase',
                        }}
                    >
                      Schedule Builder
                    </button>

                    {shareMessage && (
                        <p
                            style={{
                              ...mono,
                              margin: '6px 10px 3px',
                              color: '#756859',
                              fontSize: '9px',
                            }}
                        >
                          {shareMessage}
                        </p>
                    )}
                  </div>
              )}
            </div>

              <HelpMenu
                tourRunning={!!tourRunning}
                onReplay={replayTour}
                onEndTour={finishTour}
              />
            </div>
          </div>
        </nav>

        {/* Body */}
        <div className="relative z-10 flex" style={{ flex: 1, minHeight: 0, paddingLeft: sidebarCollapsed ? '16px' : '40px', transition: 'padding-left 0.25s' }}>

          {/* A hidden sidebar leaves just this tab, to bring it back */}
          {sidebarCollapsed && <SidebarShowTab onShow={() => setSidebarCollapsed(false)} />}

          {/* Sidebar — the requirements list slides aside to reveal the
              selected requirement's courses (no separate drawer). */}
          {/* Hidden, it's zero wide but stays mounted, so an open requirement is
              still open when it comes back */}
          <aside className="plan-slide-in" inert={sidebarCollapsed} aria-hidden={sidebarCollapsed} style={{
            width: sidebarCollapsed ? 0 : `${sidebarWidth}px`, flexShrink: 0, paddingTop: '32px',
            height: '100%', position: 'relative', overflow: sidebarCollapsed ? 'hidden' : undefined,
            display: 'flex', flexDirection: 'column',
            opacity: sidebarCollapsed ? 0 : 1, transition: 'width 0.25s, opacity 0.2s',
          }}>
            {!sidebarCollapsed && <>
              <SidebarHideButton onHide={() => setSidebarCollapsed(true)} />
              <SidebarResizer width={sidebarWidth} onResize={setSidebarWidth} />
            </>}
            <div style={{ flex: 1, minHeight: 0, overflow: 'hidden', minWidth: `${sidebarWidth}px` }}>
              <div className="sidebar-track" style={{
                display: 'flex', width: '200%', height: '100%',
                transform: activeReq ? 'translateX(-50%)' : 'translateX(0)',
              }}>
                <div inert={!!activeReq} style={{
                  width: '50%', height: '100%', overflowY: 'auto', paddingRight: '32px', paddingBottom: '32px',
                  opacity: activeReq ? 0 : 1, transition: 'opacity 0.3s',
                }}>
                <PlanPrograms
                  programs={allPrograms}
                  selectedIds={planProgramIds}
                  busy={programsBusy}
                  onAdd={id => changeProgram(id, true)}
                  onRemove={id => changeProgram(id, false)}
                />

                <AllCoursesButton
                  active={activeReq === ALL_COURSES}
                  onClick={() => openRequirement(ALL_COURSES)}
                />

                <p className="text-xs uppercase tracking-[0.2em] mb-2" style={{ ...mono, color: '#756859' }}>Requirements</p>

                {loading && <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>Loading...</p>}
                {error   && <p className="text-xs" style={{ ...mono, color: '#7f1d1d' }}>{error}</p>}

                <div style={{ display: 'flex', flexDirection: 'column', gap: '1px' }}>
                  {programRequirements.map(renderRequirementRow)}
                  {!loading && !error && renderRequirementRow(electives)}
                </div>

                {/* Gen eds: what's left to take; click one for its courses */}
                {genEdRequirements.length > 0 && (
                  <section style={{ marginTop: '22px' }}>
                    <div className="flex items-baseline justify-between mb-2">
                      <p className="text-xs uppercase tracking-[0.2em]" style={{ ...mono, color: '#756859' }}>General Education</p>
                      <span className="text-xs" style={{ ...mono, fontSize: '10px', color: genEdsLeft > 0 ? '#7f1d1d' : '#15803d' }}>
                        {genEdsLeft > 0 ? `${genEdsLeft} left` : 'All planned'}
                      </span>
                    </div>
                    {GEN_ED_GROUPS.map(({ group, label }) => {
                      const reqs = genEdRequirements.filter(r => r.genEdGroup === group)
                      if (reqs.length === 0) return null
                      return (
                        <div key={group} style={{ marginBottom: '10px' }}>
                          {/* The first group is the section itself, so only later ones get a subheading */}
                          {group !== GEN_ED_GROUPS[0].group && (
                            <p className="uppercase tracking-[0.16em]" style={{ ...mono, fontSize: '10px', color: '#998b7e', margin: '6px 10px 4px' }}>{label}</p>
                          )}
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '1px' }}>
                            {reqs.map(renderRequirementRow)}
                          </div>
                        </div>
                      )
                    })}
                  </section>
                )}

                {/* Honors and experiential learning: tracked apart from the degree's credits */}
                {specialRequirements.length > 0 && (
                  <section style={{ marginTop: '22px' }}>
                    <button type="button" onClick={toggleSpecial} aria-expanded={specialOpen}
                      className="flex items-baseline justify-between mb-2"
                      style={{ width: '100%', background: 'none', border: 'none', padding: 0, cursor: 'pointer', textAlign: 'left' }}>
                      <span className="text-xs uppercase tracking-[0.2em]" style={{ ...mono, color: '#756859' }}>
                        Honors &amp; Experiential
                      </span>
                      <span className="text-xs" style={{ ...mono, fontSize: '10px', color: '#998b7e' }}>
                        {specialOpen ? 'Hide' : 'Show'}
                      </span>
                    </button>
                    {specialOpen && SPECIAL_GROUPS.map(({ group, label }) => {
                      const reqs = specialRequirements.filter(r => r.specialGroup === group)
                      if (reqs.length === 0) return null
                      return (
                        <div key={group} style={{ marginBottom: '10px' }}>
                          <p className="uppercase tracking-[0.16em]" style={{ ...mono, fontSize: '10px', color: '#998b7e', margin: '6px 10px 4px' }}>{label}</p>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '1px' }}>
                            {reqs.map(renderRequirementRow)}
                          </div>
                        </div>
                      )
                    })}
                  </section>
                )}
                </div>

                <div inert={!activeReq} style={{
                  width: '50%', height: '100%', paddingRight: '32px',
                  opacity: activeReq ? 1 : 0, transition: 'opacity 0.3s',
                }}>
                  {panelReq && (
                    <RequirementCoursesPanel
                      requirement={panelReq}
                      requirementData={panelReq === ELECTIVES ? electives : requirements.find(r => r.label === panelReq)}
                      courses={panelReq === ELECTIVES ? electiveSuggestions : courseCatalog[panelReq] ?? []}
                      onSearch={panelReq === ALL_COURSES || panelReq === ELECTIVES ? searchAllCourses : undefined}
                      browseHint={panelReq === ELECTIVES ? 'Intro courses open to any major. Search to find any other course.' : undefined}
                      note={categoryDefs.find(c => c.label === panelReq)?.rule === 'abroad_credits'
                        ? 'Counts the credits in your study abroad semesters. Make a semester study abroad from its Edit button.'
                        : categoryDefs.find(c => c.label === panelReq)?.specialGroup
                          ? `${categoryDefs.find(c => c.label === panelReq).description}. Not yet checked against the official U list: confirm with your advisor.`
                          : undefined}
                      plannedCodes={plannedCodes}
                      active={!!activeReq}
                      onBack={() => setActiveReq(null)}
                      onDragStart={setDraggedCourse}
                      onDragEnd={endDrag}
                      onHighlight={setHighlightedCode}
                      transferCodes={transferCodes}
                      onSetTransfer={setTransferCredit}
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
              <>
            <YearView
                years={grid.rows}
                terms={grid.terms}
                index={yearIndex}
                layoutKey={compactCards ? 'compact' : 'detailed'}
                onIndexChange={i => setFocusedYear(grid.rows[i].ay)}
                isDragging={!!draggedCourse}
                renderSummary={row => <YearSummary row={row} terms={grid.terms} prereqIssues={prereqIssues} />}
                toolbar={<>
                  <CanvasButton onClick={() => setCompactCards(c => !c)}
                    title={compactCards ? 'Show full course cards' : 'Show one line per course'}>
                    {compactCards ? 'Detailed' : 'Compact'}
                  </CanvasButton>
                  <CanvasButton onClick={() => setShowGenerate(true)}
                    title="Build complete plans from your requirements and timeline">
                    Generate plan
                  </CanvasButton>
                  <CanvasButton onClick={() => setShowAddSemester(true)} strong>+ Semester</CanvasButton>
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
                        isDragSource={dragFromSemId === sem.id}
                        onCourseDragStart={course => { setDraggedCourse(course); setDragFromSemId(sem.id) }}
                        onCourseDragEnd={endDrag}
                        highlightedCode={highlightedCode}
                        onShowConflict={(semId, course) => { setConflict({ semId, course }); tutorialEvent('conflict-opened') }}
                        onRemoveCourse={handleRemoveCourse}
                        onDeleteSemester={handleDeleteSemester}
                        onToggleComplete={handleToggleComplete}
                        onAddCourse={setAddCourseSemId}
                        onSetFullTime={handleSetFullTime}
                        errorFlash={flashSemId === sem.id}
                        prereqIssues={prereqIssues}
                        termWarnings={termWarnings}
                        onOpenSlot={(semId, slot) => setSlotPicker({ semId, slot })}
                        onDismissSlot={handleDismissSlot}
                        onEditKind={semId => setKindEditor({ semId, mode: 'kind' })}
                        onAddPlaceholder={semId => setKindEditor({ semId, mode: 'placeholder' })}
                        onSetApproval={handleSetApproval}
                        compact={compactCards}
                      />
                    </div>
                  ))}
                  {/* An open slot in the year: click to add that exact semester */}
                  {cell.sems.length === 0 && cell.term !== 'unsure' && (
                    <EmptySlot
                      label={`${cell.term.charAt(0).toUpperCase() + cell.term.slice(1)} ${cell.year}`}
                      faint={cell.term === 'summer' || rowIdx === grid.rows.length - 1}
                      onClick={() => handleAddSemester(cell.term, cell.year)}
                    />
                  )}
                </>}
              />
              <UnscheduledTray
                courses={unscheduled}
                onDragStart={course => { setDraggedCourse(course); setDragFromSemId(TRAY) }}
                onDragEnd={endDrag}
                onRemove={handleRemoveFromTray}
              />
            </>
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


        {showAddSemester && (
          <AddSemesterModal
            onConfirm={handleAddSemester}
            onClose={() => setShowAddSemester(false)}
          />
        )}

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

        {alreadyPlanned && (
          <AlreadyPlannedModal
            course={alreadyPlanned.course}
            fromLabel={alreadyPlanned.fromLabel ?? semesters.find(s => s.id === alreadyPlanned.fromSemId)?.term ?? 'another semester'}
            toLabel={semesters.find(s => s.id === alreadyPlanned.toSemId)?.term ?? 'this semester'}
            onClose={() => setAlreadyPlanned(null)}
            onMove={() => {
              const { fromSemId, toSemId, course } = alreadyPlanned
              setAlreadyPlanned(null)
              moveCourse(fromSemId, toSemId, course)
            }}
          />
        )}

        {slotPicker && (
          <SlotPickerModal
            slot={slotPicker.slot}
            semesterLabel={semesters.find(s => s.id === slotPicker.semId)?.term ?? ''}
            loadOptions={loadSlotOptions}
            onSearch={searchAllCourses}
            onPick={handlePickForSlot}
            onClose={() => setSlotPicker(null)}
          />
        )}

        {kindEditor && semesters.some(s => s.id === kindEditor.semId) && (
          <SemesterKindModal
            mode={kindEditor.mode}
            semester={semesters.find(s => s.id === kindEditor.semId)}
            onConfirm={kindEditor.mode === 'placeholder'
              ? (label, credits) => handleAddPlaceholder(kindEditor.semId, label, credits)
              : (kind, note, isFullTime) => handleSetKind(kindEditor.semId, kind, note, isFullTime)}
            onClose={() => setKindEditor(null)}
          />
        )}

        {checkAnchor && (
          <ConflictsPanel
            anchor={checkAnchor}
            issues={planIssues}
            onShowConflict={(semId, course) => { setCheckAnchor(null); setConflict({ semId, course }) }}
            onJumpCourse={code => { setCheckAnchor(null); jumpToCourse(code) }}
            onJumpSemester={semId => { setCheckAnchor(null); jumpToSemester(semId) }}
            onOpenRequirement={label => { setCheckAnchor(null); setSidebarCollapsed(false); openRequirement(label) }}
            onClose={() => setCheckAnchor(null)}
          />
        )}

        {conflict && prereqIssues.get(`${conflict.semId}:${conflict.course.id}`) && (
          <ConflictDetailModal
            course={conflict.course}
            semesterLabel={semesters.find(s => s.id === conflict.semId)?.term ?? ''}
            missing={prereqIssues.get(`${conflict.semId}:${conflict.course.id}`)}
            locate={code => {
              const sem = semesters.find(s => s.courses.some(c => c.code === code))
              return sem ? { label: sem.term } : null
            }}
            onJump={jumpToCourse}
            onClose={() => setConflict(null)}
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

        {showScheduleExport && (
          <ScheduleBuilderExportModal
            semesters={[...semesters].sort((a, b) => a._year - b._year || TERM_SEQUENCE[a._term] - TERM_SEQUENCE[b._term])}
            onClose={() => setShowScheduleExport(false)}
          />
        )}

        {showGenerate && (
          <GeneratePlanModal
            planName={plan?.name ?? 'Degree Plan'}
            hasProgram={planProgramIds.length > 0}
            onGenerate={body => generatePlans(plan.id, body)}
            onSave={saveGeneratedPlan}
            onClose={() => setShowGenerate(false)}
          />
        )}

        {tourRunning && !loading && !error && (
          <TutorialCoach
            key={tourRun}
            ctx={{ hasProgram: planProgramIds.length > 0 }}
            dimmed={!!draggedCourse}
            onStep={prepareTourStep}
            onFinish={finishTour}
          />
        )}
      </div>
    </AnnotationContext.Provider>
    </PlanContext.Provider>
  )
}

// ── An open cell in the semester grid: click to create that semester ────────
function EmptySlot({ label, faint, onClick }) {
  const [hovered, setHovered] = useState(false)
  const [pending, setPending] = useState(false)
  const add = async () => {
    if (pending) return
    setPending(true)
    try {
      await onClick()
    } catch (err) {
      console.error('Failed to add semester:', err)
      setPending(false)
    }
  }
  return (
    <button
      data-tour="empty-slot"
      onClick={add}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        ...mono,
        width: '100%', minHeight: faint ? '96px' : '180px',
        display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
        border: `1px dashed ${hovered ? '#7f1d1d' : faint ? 'rgba(196,184,172,0.55)' : '#998b7e'}`,
        borderRadius: '8px',
        backgroundColor: hovered ? 'rgba(127,29,29,0.04)' : 'transparent',
        color: hovered ? '#7f1d1d' : faint ? 'rgba(168,158,148,0.6)' : '#b3a79c',
        fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.14em',
        cursor: pending ? 'progress' : 'pointer',
        opacity: pending ? 0.6 : 1,
        transition: 'border-color 0.15s, color 0.15s, background-color 0.15s, min-height 0.2s',
      }}
    >
      <span style={{ fontSize: '14px', lineHeight: 1 }}>+</span>
      {pending ? 'Adding…' : label}
    </button>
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
