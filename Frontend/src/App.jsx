import { useState, useCallback, useRef, useEffect } from 'react'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import PlanEditorPage from './pages/PlanEditorPage'
import ReadOnlyPlanPage from './pages/ReadOnlyPlanPage'
import PlanPdfPage from './pages/PlanPdfPage'
import ResetPasswordPage from './pages/ResetPasswordPage'
import PageWipe from './components/PageWipe'
import { supabase, openedFromPasswordReset } from './lib/supabaseClient'


// Wipe choreography (ms) — see index.css .page-wipe keyframes
const WIPE_COVER_MS    = 440
const WIPE_MIN_HOLD_MS = 300   // fully-covered pause, even once data is ready — avoids a flash
const WIPE_MAX_HOLD_MS = 4000  // fallback so a slow load can't leave the curtain hanging forever
const WIPE_REVEAL_MS   = 460

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

function getShareTokenFromUrl() {
  const parts = window.location.pathname.split('/')

  if (parts[1] === 'share' && parts[2]) {
    return decodeURIComponent(parts[2])
  }

  return null
}

// An advisor link: /advise/<token>. Like a share link, but notes can be left on the plan.
function getAdvisorTokenFromUrl() {
  const parts = window.location.pathname.split('/')
  return parts[1] === 'advise' && parts[2] ? decodeURIComponent(parts[2]) : null
}

export default function App() {
  const advisorToken = getAdvisorTokenFromUrl()
  const shareToken = getShareTokenFromUrl() ?? advisorToken
  // From a password-reset email, choose a new password before anything else
  const [page, setPage] = useState(shareToken ? 'shared' : openedFromPasswordReset ? 'reset' : 'login')
  const [activePlan, setActivePlan] = useState(null)
  const [wipe, setWipe] = useState('idle') // 'idle' | 'cover' | 'reveal'
  const [wipeDirection, setWipeDirection] = useState('forward') // 'forward' | 'reverse'
  const [checkingSession, setCheckingSession] = useState(true)

  // On load, pick up an existing Supabase session (e.g. a page refresh
  // after logging in) so the user isn't sent back to the login screen.
  useEffect(() => {
  // A shared link is public, so do not redirect its visitor to login.
  if (shareToken) {
    setCheckingSession(false)
    return
  }
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session) setPage(current => (current === 'reset' ? current : 'dashboard'))
      setCheckingSession(false)
    })

    const { data: subscription } = supabase.auth.onAuthStateChange((event, session) => {
      if (event === 'PASSWORD_RECOVERY') setPage('reset')
      else if (!session) setPage('login')
    })
    return () => subscription.subscription.unsubscribe()
  }, [shareToken])

  // Tracks whether the destination page has reported itself ready, and
  // whether the minimum hold has elapsed, so the curtain only lifts once
  // both are true (or the max-hold fallback fires).
  const revealState  = useRef({ dataReady: false, minHoldElapsed: false, revealed: false })
  const revealTimers = useRef({ min: null, max: null })

  const doReveal = useCallback(() => {
    if (revealState.current.revealed) return
    revealState.current.revealed = true
    window.clearTimeout(revealTimers.current.min)
    window.clearTimeout(revealTimers.current.max)
    setWipe('reveal')
    window.setTimeout(() => setWipe('idle'), WIPE_REVEAL_MS + 20)
  }, [])

  const maybeReveal = useCallback(() => {
    const s = revealState.current
    if (s.dataReady && s.minHoldElapsed) doReveal()
  }, [doReveal])

  // Called by the destination page once its data has loaded.
  const handlePageReady = useCallback(() => {
    revealState.current.dataReady = true
    maybeReveal()
  }, [maybeReveal])

  // `immediateReady` is for destinations with nothing to load (e.g. the
  // login page) — skip waiting for an onReady call and only hold for the
  // minimum time.
  const startCover = useCallback((direction, mountNextPage, { immediateReady = false } = {}) => {
    revealState.current = { dataReady: immediateReady, minHoldElapsed: false, revealed: false }
    setWipeDirection(direction)
    setWipe('cover')
    window.setTimeout(() => {
      mountNextPage()
      revealTimers.current.min = window.setTimeout(() => {
        revealState.current.minHoldElapsed = true
        maybeReveal()
      }, WIPE_MIN_HOLD_MS)
      revealTimers.current.max = window.setTimeout(doReveal, WIPE_MAX_HOLD_MS)
    }, WIPE_COVER_MS)
  }, [doReveal, maybeReveal])

  // Login → dashboard: same curtain as dashboard → plan editor, sweeping up
  // to cover and off the top once the dashboard's data has loaded.
  const login = useCallback(() => {
    if (wipe !== 'idle') return

    if (prefersReducedMotion()) {
      setPage('dashboard')
      return
    }

    startCover('forward', () => setPage('dashboard'))
  }, [wipe, startCover])

  // Dashboard → plan editor: maroon curtain sweeps up to cover, the page
  // swaps underneath while hidden, then — once the plan's data has loaded
  // (or the min hold elapses, or the max hold fallback fires) — the curtain
  // sweeps off the top.
  const openPlan = useCallback((plan) => {
    if (wipe !== 'idle') return

    if (prefersReducedMotion()) {
      setActivePlan(plan)
      setPage('plan')
      return
    }

    startCover('forward', () => {
      setActivePlan(plan)
      setPage('plan')
    })
  }, [wipe, startCover])

  // Plan editor → dashboard: mirror image of openPlan — the curtain sweeps
  // down to cover, the page swaps underneath while hidden, then sweeps off
  // the bottom once the dashboard's data has loaded.
  const closePlan = useCallback(() => {
    if (wipe !== 'idle') return

    if (prefersReducedMotion()) {
      setPage('dashboard')
      return
    }

    startCover('reverse', () => setPage('dashboard'))
  }, [wipe, startCover])

  // Dashboard/plan editor → login: same reverse curtain as closePlan, but
  // the login page has nothing to load, so the curtain only waits out the
  // minimum hold instead of an onReady call.
  const logout = useCallback(() => {
    if (wipe !== 'idle') return
    supabase.auth.signOut()

    if (prefersReducedMotion()) {
      setPage('login')
      return
    }

    startCover('reverse', () => setPage('login'), { immediateReady: true })
  }, [wipe, startCover])

  if (checkingSession) return null

  return (
    <>
      {page === 'login' && (
        <LoginPage onLogin={login} />
      )}
      {page === 'reset' && (
        <ResetPasswordPage onDone={() => setPage('dashboard')} />
      )}
      {page === 'dashboard' && (
        <DashboardPage
          onLogout={logout}
          onOpenPlan={openPlan}
          onReady={wipe === 'cover' ? handlePageReady : undefined}
        />
      )}
      {page === 'shared' && (
        <ReadOnlyPlanPage
           shareToken={shareToken}
           advisorMode={!!advisorToken}
           onBack={() => window.location.assign('/')}
           onReady={wipe === 'cover' ? handlePageReady : undefined}
        />
      )}
      {page === 'plan' && (
        <PlanEditorPage
            key={activePlan?.id}
            plan={activePlan}
            onOpenPlan={openPlan}
            onBack={closePlan}
            onLogout={logout}
            onReady={wipe === 'cover' ? handlePageReady : undefined}
            onExportPdf={() => setPage('pdf')}
        />
      )}

      {page === 'pdf' && (
        <PlanPdfPage
            plan={activePlan}
            onBack={() => setPage('plan')}
        />
      )}
      <PageWipe phase={wipe} direction={wipeDirection} />
    </>
  )
}
