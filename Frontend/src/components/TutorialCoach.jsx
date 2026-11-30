import { useState, useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import { tutorialEvents } from '../lib/tutorial'
import Button3D from './Button3D'

/* The onboarding tour of the plan editor. Each step rings a real element on
   the page (marked with data-tour) and puts a callout beside it -- there is no
   backdrop, so the page stays usable and the student does each step for real.
   Doing it (adding a major, a course, ...) moves the tour on; Next skips ahead.

   Elements inside [inert] (other years, a hidden sidebar) don't count, so the
   ring always lands on something the student can reach. */

const GAP    = 14    // px between the target and the callout
const MARGIN = 12    // px the callout keeps from the window edges
const WIDTH  = 300
const ADVANCE_DELAY = 450   // ms, so the student sees what their action did first

const STEPS = [
  {
    id: 'program',
    title: 'Pick your major',
    targets: ['[data-tour="programs"]'],
    prefer: 'right',
    advanceOn: ['program-added'],
    body: ({ ctx }) => ctx.hasProgram
      ? 'Your majors and minors live here. Add another anytime, and its requirements appear in the list below.'
      : 'Choose your major from this dropdown. Its requirements fill the sidebar, with a progress bar for each.',
  },
  {
    id: 'add',
    title: 'Add a course',
    targets: ['[data-tour="add-course"]', '[data-tour="empty-slot"]'],
    prefer: 'right',
    advanceOn: ['course-added'],
    body: ({ matched }) => matched === 1
      ? 'No semesters here yet. Click an empty term to create it, then use + Add Course to search the catalog.'
      : 'Click + Add Course to search the catalog. You can also open a requirement in the sidebar and drag a course into a semester.',
  },
  {
    id: 'move',
    title: 'Move it to another semester',
    targets: ({ courseId }) => [
      ...(courseId != null ? [`[data-tour="course-card"][data-course-id="${courseId}"]`] : []),
      '[data-tour="course-card"]',
    ],
    prefer: 'right',
    advanceOn: ['course-moved'],
    body: ({ matched }) => matched === -1
      ? 'Once a semester has courses, drag a course card to another semester to move it.'
      : 'Drag this card into another semester. Hold it over the next year to carry it further down the plan.',
  },
  {
    id: 'conflict',
    title: 'Read a prerequisite conflict',
    targets: ['[data-tour="prereq-chip"]', '[data-tour="plan-check"]'],
    prefer: 'bottom',
    advanceOn: ['conflict-opened', 'plan-check-opened'],
    body: ({ matched }) => matched === 0
      ? "A red ring and a “Needs…” chip mean this course's prerequisites aren't planned in an earlier semester. Click the chip to see what's missing and where it is."
      : "No conflicts right now. When a course's prerequisites aren't planned before it, its card gets a red “Needs…” chip and Plan check turns red. Click Plan check for everything to fix.",
  },
  {
    id: 'done',
    title: "You're set",
    targets: ['[data-tour="help"]'],
    prefer: 'bottom',
    advanceOn: [],
    body: () => 'That’s the core of planning. Replay this tour anytime from Help.',
  },
]
// The last step is the send-off, not a step to count
const COUNTED = STEPS.length - 1

// The first matching element the student can see and reach
function findTarget(selectors) {
  for (let i = 0; i < selectors.length; i++) {
    for (const el of document.querySelectorAll(selectors[i])) {
      if (el.closest('[inert]')) continue
      const r = el.getBoundingClientRect()
      if (r.width === 0 || r.height === 0) continue
      if (r.bottom < 0 || r.top > window.innerHeight || r.right < 0 || r.left > window.innerWidth) continue
      return { el, rect: r, matched: i }
    }
  }
  return null
}

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))

// Where the callout goes: the preferred side if it fits, else the first that does
function placeCallout(r, w, h, prefer) {
  const vw = window.innerWidth, vh = window.innerHeight
  const fits = {
    right:  r.right + GAP + w <= vw - MARGIN,
    left:   r.left - GAP - w >= MARGIN,
    bottom: r.bottom + GAP + h <= vh - MARGIN,
    top:    r.top - GAP - h >= MARGIN,
  }
  const side = [prefer, 'right', 'bottom', 'left', 'top'].find(s => fits[s]) ?? 'bottom'
  let x, y
  if (side === 'right' || side === 'left') {
    x = side === 'right' ? r.right + GAP : r.left - GAP - w
    y = clamp(r.top + r.height / 2 - h / 2, MARGIN, vh - MARGIN - h)
  } else {
    y = side === 'bottom' ? r.bottom + GAP : r.top - GAP - h
    x = clamp(r.left + r.width / 2 - w / 2, MARGIN, vw - MARGIN - w)
  }
  // The arrow points at the target's middle, as far as the callout's edge allows
  const arrow = side === 'right' || side === 'left'
    ? clamp(r.top + r.height / 2 - y, 16, h - 16)
    : clamp(r.left + r.width / 2 - x, 16, w - 16)
  return { side, x, y, arrow }
}

// The arrow is a rotated square showing two of its borders, the pair that
// meets at the corner facing the target
const ARROW_EDGES = {
  right:  { left: -6, borders: ['Left', 'Bottom'] },   // callout right of target: arrow points left
  left:   { right: -6, borders: ['Top', 'Right'] },
  bottom: { top: -6, borders: ['Top', 'Left'] },
  top:    { bottom: -6, borders: ['Bottom', 'Right'] },
}

export default function TutorialCoach({ ctx, dimmed = false, onStep, onFinish }) {
  const [index, setIndex] = useState(0)
  const [courseId, setCourseId] = useState(null)   // the course the student just added, for the move step
  const [layout, setLayout] = useState(null)       // { rect, matched, side, x, y, arrow }
  const calloutRef = useRef(null)
  const step = STEPS[index]
  const isLast = index === STEPS.length - 1

  // Let the page get the step's target on screen (open the sidebar, switch years)
  const onStepRef = useRef(onStep)
  useEffect(() => { onStepRef.current = onStep })
  useEffect(() => { onStepRef.current?.(STEPS[index].id) }, [index])

  // Doing the step's action moves the tour on
  useEffect(() => {
    let timer
    const handlers = STEPS[index].advanceOn.map(type => {
      const handler = e => {
        if (type === 'course-added') setCourseId(e.detail?.courseId ?? null)
        clearTimeout(timer)
        timer = setTimeout(() => setIndex(i => (i === index ? i + 1 : i)), ADVANCE_DELAY)
      }
      tutorialEvents.addEventListener(type, handler)
      return [type, handler]
    })
    return () => {
      clearTimeout(timer)
      handlers.forEach(([type, handler]) => tutorialEvents.removeEventListener(type, handler))
    }
  }, [index])

  // Follow the target every frame: the sidebar slides, years scroll, cards
  // appear and disappear. State only changes when the position does.
  useEffect(() => {
    let frame
    let last = ''
    const selectors = typeof step.targets === 'function' ? step.targets({ courseId }) : step.targets
    const tick = () => {
      const found = findTarget(selectors)
      const box = calloutRef.current
      const w = box?.offsetWidth ?? WIDTH, h = box?.offsetHeight ?? 160
      const next = found
        ? { rect: found.rect, matched: found.matched, ...placeCallout(found.rect, w, h, step.prefer) }
        : { rect: null, matched: -1, side: null, x: window.innerWidth - w - 24, y: window.innerHeight - h - 24, arrow: 0 }
      const key = [next.matched, next.side, next.x, next.y, next.arrow,
        next.rect && [next.rect.left, next.rect.top, next.rect.width, next.rect.height]].join()
      if (key !== last) { last = key; setLayout(next) }
      frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [step, courseId])

  const matched = layout?.matched ?? -1
  const waiting = step.advanceOn.length > 0
  const arrowEdge = layout?.side && ARROW_EDGES[layout.side]
  const ring = layout?.rect

  return createPortal(
    <div style={{
      position: 'fixed', inset: 0, zIndex: 150, pointerEvents: 'none',
      // Mid-drag, the callout gets out of the way of the drop targets
      opacity: dimmed ? 0.2 : 1, transition: 'opacity 0.2s',
    }}>
      {ring && (
        <div className="tutorial-ring" style={{
          position: 'fixed', left: ring.left - 5, top: ring.top - 5, width: ring.width + 10, height: ring.height + 10,
          borderRadius: '9px', border: '2px solid #7f1d1d', pointerEvents: 'none',
        }} />
      )}
      <div
        ref={calloutRef}
        key={step.id}
        role="dialog"
        aria-label={`Tutorial: ${step.title}`}
        className="tutorial-callout"
        style={{
          position: 'fixed', left: layout?.x ?? -9999, top: layout?.y ?? -9999, width: `${WIDTH}px`,
          pointerEvents: dimmed ? 'none' : 'auto',
          backgroundColor: '#fbf8f4', border: '1px solid #7f1d1d', borderRadius: '6px',
          boxShadow: '0 10px 28px rgba(74,34,22,0.22)', padding: '14px 16px 12px',
        }}
      >
        {arrowEdge && (
          <span aria-hidden="true" style={{
            position: 'absolute', width: '11px', height: '11px', backgroundColor: '#fbf8f4',
            transform: 'rotate(45deg)',
            ...(layout.side === 'right' || layout.side === 'left'
              ? { top: layout.arrow - 6 } : { left: layout.arrow - 6 }),
            ...Object.fromEntries(Object.entries(arrowEdge).filter(([k]) => k !== 'borders')),
            ...Object.fromEntries(arrowEdge.borders.map(b => [`border${b}`, '1px solid #7f1d1d'])),
          }} />
        )}

        <div className="flex items-baseline justify-between" style={{ gap: '10px', marginBottom: '6px' }}>
          <p className="uppercase" style={{ ...mono, fontSize: '11px', fontWeight: 700, letterSpacing: '0.12em', color: '#7f1d1d' }}>
            {step.title}
          </p>
          {!isLast && (
            <span style={{ ...mono, fontSize: '9px', letterSpacing: '0.1em', color: '#998b7e', whiteSpace: 'nowrap' }}>
              {index + 1} / {COUNTED}
            </span>
          )}
        </div>

        <p style={{ fontSize: '13px', lineHeight: 1.55, color: '#4a2216' }}>
          {step.body({ ctx, matched })}
        </p>

        {waiting && (
          <p style={{ ...mono, fontSize: '9px', letterSpacing: '0.08em', color: '#998b7e', marginTop: '8px', textTransform: 'uppercase' }}>
            Try it now, or click Next
          </p>
        )}

        <div className="flex items-center" style={{ gap: '8px', marginTop: '12px' }}>
          {!isLast && (
            <button
              type="button"
              onClick={onFinish}
              style={{ ...mono, background: 'none', border: 'none', padding: 0, cursor: 'pointer', fontSize: '10px', letterSpacing: '0.08em', textTransform: 'uppercase', color: '#756859', marginRight: 'auto' }}
            >
              Skip tour
            </button>
          )}
          {isLast && <span style={{ marginRight: 'auto' }} />}
          {index > 0 && !isLast && (
            <Button3D onClick={() => setIndex(i => i - 1)} style={{ fontSize: '10px', padding: '5px 10px' }}>
              Back
            </Button3D>
          )}
          <Button3D
            variant="primary"
            onClick={() => (isLast ? onFinish() : setIndex(i => i + 1))}
            style={{ fontSize: '10px', padding: '6px 14px', textTransform: 'uppercase', letterSpacing: '0.12em' }}
          >
            {isLast ? 'Done' : 'Next'}
          </Button3D>
        </div>
      </div>
    </div>,
    document.body,
  )
}
