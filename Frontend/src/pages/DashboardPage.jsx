import { useState, useEffect, useRef } from 'react'
import { mono } from '../constants/theme'
import { TOTAL_REQUIRED } from '../constants/planEditorData'
import {
  getPlans, createPlan, deletePlan, duplicatePlan, renamePlan,getPrograms, getPlanPrograms, addProgramToPlan,
  getSemesters, getProgramRequirements, getCourse, getCompletedCourses, getUnseenAnnotationCounts,
} from '../api/index'
import AnimatedGrid from '../components/AnimatedGrid'
import PlanCard from '../components/PlanCard'
import NewPlanCard from '../components/NewPlanCard'
import NewPlanModal from '../components/NewPlanModal'
import Button3D from '../components/Button3D'
import { useUserEmail } from '../lib/useUserEmail'

// Plan card enter/exit choreography (ms) — see index.css .plan-card-enter/exit
const CARD_ENTER_MS = 500
const CARD_EXIT_MS  = 400

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

const EMPTY_CREDITS = { completed: 0, planned: 0, total: TOTAL_REQUIRED }

// Degree progress for each plan, matching the plan editor's Overall
// Progress: credits of every course placed in the plan's semesters, split
// into completed vs. still planned, out of TOTAL_REQUIRED.
async function loadPlanCredits(plans, planProgramIds) {
  const [semesterLists, completedCourses] = await Promise.all([
    Promise.all(plans.map(p => getSemesters(p.id).catch(() => []))),
    getCompletedCourses().catch(() => []),
  ])
  const completedIds = new Set(completedCourses.map(c => c.id))

  // Requirement lists carry credits for most courses in one request per
  // program; anything outside them (e.g. custom classes) is fetched singly.
  const creditsById = new Map()
  const programIds = [...new Set(planProgramIds.flat())]
  const categoryLists = await Promise.all(
    programIds.map(pid => getProgramRequirements(pid).catch(() => []))
  )
  categoryLists.flat().forEach(cat => cat.courses.forEach(c => creditsById.set(c.id, c.credits)))

  const courseIdsByPlan = semesterLists.map(sems => sems.flatMap(s => s.courses ?? []))
  const missingIds = [...new Set(courseIdsByPlan.flat())].filter(id => !creditsById.has(id))
  const fetched = await Promise.all(missingIds.map(id => getCourse(id).catch(() => null)))
  fetched.forEach(c => { if (c) creditsById.set(c.id, c.credits) })

  return courseIdsByPlan.map((ids, i) => {
    const credits = { ...EMPTY_CREDITS }
    ids.forEach(id => {
      const cr = creditsById.get(id) ?? 0
      if (completedIds.has(id)) credits.completed += cr
      else credits.planned += cr
    })
    // Study abroad placeholder credits count as planned, as in the editor
    semesterLists[i].forEach(s => (s.slots ?? []).forEach(x => { if (x.is_placeholder) credits.planned += x.credits }))
    return credits
  })
}

export default function DashboardPage({ onLogout, onOpenPlan, onReady }) {
  const userEmail = useUserEmail()
  const [plans,          setPlans]          = useState([])
  const [allPrograms,    setAllPrograms]    = useState([])
  const [loading,        setLoading]        = useState(true)
  const [error,          setError]          = useState(null)
  const [showModal,      setShowModal]      = useState(false)
  const [enteringId,     setEnteringId]     = useState(null)
  const [deletingIds,    setDeletingIds]    = useState(() => new Set())
  const [deleteFailedId, setDeleteFailedId] = useState(null) // the plan whose delete just failed
  const [newNotes,       setNewNotes]       = useState(() => new Map()) // planId → advisor notes not seen yet

  // Kept in a ref so the load effect can call the latest onReady without
  // needing it in its dependency array.
  const onReadyRef = useRef(onReady)
  useEffect(() => { onReadyRef.current = onReady }, [onReady])

  // Fill in plans' progress once it's computed. Cards render at 0 first,
  // so the bars animate up to the real values.
  const applyCredits = (planIds, creditsList) => {
    const byId = new Map(planIds.map((id, i) => [id, creditsList[i]]))
    setPlans(prev => prev.map(p => (byId.has(p.id) ? { ...p, credits: byId.get(p.id) } : p)))
  }

  // Advisor notes left since the student last opened each plan
  useEffect(() => {
    getUnseenAnnotationCounts()
      .then(rows => setNewNotes(new Map(rows.map(r => [r.plan_id, r.count]))))
      .catch(err => console.error('Failed to load advisor notes:', err))
  }, [])

  // ── Load plans + available programs ───────────────────────────
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    Promise.all([
      getPlans(),
      getPrograms(),
    ])
      .then(async ([rawPlans, programs]) => {
        setAllPrograms(programs)

        // Fetch program IDs for each plan in parallel, then resolve to names
        const programMap = Object.fromEntries(programs.map(p => [p.id, p.name]))
        const planProgramIds = await Promise.all(
          rawPlans.map(plan => getPlanPrograms(plan.id).catch(() => []))
        )

        const enriched = rawPlans.map((plan, i) => ({
          id:         plan.id,
          name:       plan.name,
          programs:   planProgramIds[i].map(id => programMap[id]).filter(Boolean),
          credits:    EMPTY_CREDITS,
          lastEdited: new Date(plan.created_at).toLocaleDateString(),
        }))
        setPlans(enriched)

        // Not awaited: the page is ready once the cards can show, and
        // progress fills in behind them.
        loadPlanCredits(rawPlans, planProgramIds)
          .then(credits => { if (!cancelled) applyCredits(rawPlans.map(p => p.id), credits) })
          .catch(err => console.error('Failed to load plan progress:', err))
      })
      .catch(err => setError(err.message))
      .finally(() => {
        setLoading(false)
        onReadyRef.current?.()
      })
    return () => { cancelled = true }
  }, [])

  // ── Create plan with programs ──────────────────────────────────
  const handleCreatePlan = async (title, programIds, timeline) => {
    const newPlan = await createPlan(title, timeline)
    // Link each selected program to the new plan
    await Promise.all(programIds.map(pid => addProgramToPlan(newPlan.id, pid)))

    const programMap = Object.fromEntries(allPrograms.map(p => [p.id, p.name]))
    setPlans(prev => [...prev, {
      id:         newPlan.id,
      name:       newPlan.name,
      programs:   programIds.map(id => programMap[id]).filter(Boolean),
      credits:    EMPTY_CREDITS,
      lastEdited: new Date(newPlan.created_at).toLocaleDateString(),
    }])

    // A plan built from a template starts with courses already placed
    loadPlanCredits([newPlan], [programIds])
      .then(credits => applyCredits([newPlan.id], credits))
      .catch(err => console.error('Failed to load plan progress:', err))

    if (!prefersReducedMotion()) {
      setEnteringId(newPlan.id)
      window.setTimeout(() => setEnteringId(null), CARD_ENTER_MS)
    }
  }

  // ── Duplicate plan (what-if) ───────────────────────────────────
  // The copy has the same courses and programs, so it starts with the
  // original's progress; it appears right after the original.
  const handleDuplicatePlan = async (plan) => {
    try {
      const copy = await duplicatePlan(plan.id)
      setPlans(prev => {
        const at = prev.findIndex(p => p.id === plan.id) + 1
        const card = { ...plan, id: copy.id, name: copy.name, lastEdited: new Date(copy.created_at).toLocaleDateString() }
        return [...prev.slice(0, at), card, ...prev.slice(at)]
      })
      if (!prefersReducedMotion()) {
        setEnteringId(copy.id)
        window.setTimeout(() => setEnteringId(null), CARD_ENTER_MS)
      }
    } catch (err) {
      console.error('Failed to duplicate plan:', err)
    }
  }

  // ── Rename plan ────────────────────────────────────────────────
  // Optimistic: the card shows the new name at once, and goes back if the
  // save fails.
  const handleRenamePlan = async (plan, name) => {
    const setName = n => setPlans(prev => prev.map(p => (p.id === plan.id ? { ...p, name: n } : p)))
    setName(name)
    try {
      await renamePlan(plan.id, name)
    } catch (err) {
      console.error('Failed to rename plan:', err)
      setName(plan.name)
    }
  }

  // ── Delete plan ────────────────────────────────────────────────
  // The card leaves only once the server has deleted the plan; animating
  // first made a failed delete look like a flicker (out, then back). A
  // failure says so on the card.
  const handleDeletePlan = async (planId) => {
    setDeleteFailedId(null)
    try {
      await deletePlan(planId)
    } catch (err) {
      console.error('Failed to delete plan:', err)
      setDeleteFailedId(planId)
      return
    }

    if (prefersReducedMotion()) {
      setPlans(prev => prev.filter(p => p.id !== planId))
      return
    }
    setDeletingIds(prev => new Set(prev).add(planId))
    window.setTimeout(() => {
      setPlans(prev => prev.filter(p => p.id !== planId))
      setDeletingIds(prev => {
        const next = new Set(prev)
        next.delete(planId)
        return next
      })
    }, CARD_EXIT_MS)
  }

  return (
    <div style={{ backgroundColor: '#f1eeeb', minHeight: '100vh' }}>
      <AnimatedGrid />

      {/* Nav */}
      <nav className="relative z-10" style={{ backgroundColor: 'transparent' }}>
        <div
          className="flex items-center justify-between"
          style={{ maxWidth: '1100px', margin: '0 auto', padding: '0 40px', height: '56px' }}
        >
          <span className="text-sm font-bold uppercase tracking-[0.2em]" style={{ ...mono, color: '#4a2216' }}>
            Degree<span style={{ color: '#7f1d1d' }}>Map</span>
          </span>
          <div className="flex items-center gap-8">
            <span className="text-xs" style={{ ...mono, color: '#756859' }}>{userEmail}</span>
            <Button3D onClick={onLogout} tone="danger" style={{ fontSize: '10px', letterSpacing: '0.14em' }}>
              Sign Out
            </Button3D>
          </div>
        </div>
      </nav>

      {/* Body */}
      <div className="relative z-10" style={{ maxWidth: '1100px', margin: '0 auto', padding: '16px 40px 80px' }}>
        <div className="mb-8" style={{ display: 'flex', alignItems: 'center', gap: '24px', flexWrap: 'wrap' }}>
          <h1 className="text-[42px] font-bold uppercase leading-none tracking-tight" style={{ color: '#4a2216' }}>
            My Degree Plans
          </h1>
          <div style={{ width: '1px', alignSelf: 'stretch', minHeight: '40px', backgroundColor: '#7f1d1d' }} />
          <div>
            <p className="text-xs uppercase tracking-[0.22em] mb-1" style={{ ...mono, color: '#756859', lineHeight: '1.6' }}>
              Welcome Back
            </p>
            <p className="text-sm" style={{ color: '#756859', lineHeight: '1.6', maxWidth: '300px' }}>
              Plan your path, track your progress, graduate on time.
            </p>
          </div>
        </div>

        {/* Loading / error states */}
        {loading && (
          <p className="text-xs uppercase tracking-[0.15em]" style={{ ...mono, color: '#998b7e' }}>
            Loading plans...
          </p>
        )}
        {error && (
          <p className="text-xs" style={{ ...mono, color: '#7f1d1d' }}>
            Could not load plans: {error}
          </p>
        )}

        {!loading && !error && (
          <>
            <p className="text-xs uppercase tracking-[0.15em] mb-5" style={{ ...mono, color: '#998b7e', lineHeight: '2' }}>
              {plans.length} plan{plans.length !== 1 ? 's' : ''}
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {plans.map(plan => (
                <div
                  key={plan.id}
                  className={
                    deletingIds.has(plan.id) ? 'plan-card-exit' :
                    enteringId === plan.id   ? 'plan-card-enter' : ''
                  }
                  style={{ width: '100%' }}
                >
                  <PlanCard
                    plan={plan}
                    onOpenPlan={onOpenPlan}
                    onDelete={() => handleDeletePlan(plan.id)}
                    deleteFailed={deleteFailedId === plan.id}
                    newNotes={newNotes.get(plan.id) ?? 0}
                    onDuplicate={() => handleDuplicatePlan(plan)}
                    onRename={name => handleRenamePlan(plan, name)}
                  />
                </div>
              ))}
              <div style={{ width: '100%' }}>
                <NewPlanCard onClick={() => setShowModal(true)} />
              </div>
            </div>
          </>
        )}
      </div>

      {/* New Plan Modal */}
      {showModal && (
        <NewPlanModal
          programs={allPrograms}
          onConfirm={handleCreatePlan}
          onClose={() => setShowModal(false)}
        />
      )}
    </div>
  )
}
