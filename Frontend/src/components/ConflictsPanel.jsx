import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import { ABROAD } from '../constants/semesterKinds'

/* Everything in the plan that needs attention, in one list: courses whose
   prerequisites aren't met, courses in a term they usually aren't offered,
   semesters with too few or too many credits, and requirement groups not yet
   covered. Each row jumps to the problem. Opened from the readiness label.

   anchor: the element it drops down from (the readiness label).
   issues: { prereqs, terms, loads, groups, pending }, built by the plan editor.
   pending (study abroad courses awaiting approval) are reminders, not
   problems, so they aren't counted. */
export default function ConflictsPanel({ anchor, issues, onShowConflict, onJumpCourse, onJumpSemester, onOpenRequirement, onClose }) {
  const panelRef = useRef(null)

  // Escape, or a click outside the panel (other than on the label, which
  // toggles it itself), closes it
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    const onDown = e => {
      if (panelRef.current?.contains(e.target) || anchor?.contains(e.target)) return
      onClose()
    }
    window.addEventListener('keydown', onKey)
    window.addEventListener('mousedown', onDown)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('mousedown', onDown)
    }
  }, [anchor, onClose])

  const rect = anchor?.getBoundingClientRect()
  const { prereqs, terms, loads, groups, pending = [] } = issues
  const total = prereqs.length + terms.length + loads.length + groups.length

  // Portal to <body> so it sits above the plan rather than under it
  return createPortal(
    <div
      ref={panelRef}
      role="dialog"
      aria-label="Plan check"
      style={{
        position: 'fixed',
        top: (rect?.bottom ?? 48) + 8,
        left: Math.max(16, Math.min(rect?.left ?? 40, window.innerWidth - 436)),
        width: 'min(420px, calc(100vw - 32px))',
        maxHeight: 'min(70vh, 560px)',
        display: 'flex', flexDirection: 'column',
        backgroundColor: '#f2ebe3', border: '1px solid #c4b8ac', borderRadius: '6px',
        boxShadow: '0 16px 48px rgba(58,34,21,0.22)',
        zIndex: 1050, overflow: 'hidden',
      }}
    >
      <div style={{ padding: '14px 18px 12px', borderBottom: '1px solid #e0d6cc', display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: '12px', flexShrink: 0 }}>
        <span className="text-xs uppercase tracking-[0.16em]" style={{ ...mono, color: '#4a2216', fontWeight: 700 }}>
          Plan check
        </span>
        <span className="text-xs" style={{ ...mono, color: total ? '#7f1d1d' : '#15803d' }}>
          {total ? `${total} to look at` : '✓ Nothing to fix'}
        </span>
      </div>

      <div style={{ overflowY: 'auto', overscrollBehavior: 'contain', padding: '6px 0 10px' }}>
        {total === 0 && (
          <p className="text-sm" style={{ padding: '14px 18px 6px', color: '#5a3a2a', lineHeight: 1.6 }}>
            No prerequisite conflicts, every course is in a term it's offered,
            every semester's credit load is fine, and every requirement group is covered.
          </p>
        )}

        <Section title="Prerequisites not met" tone="alert" items={prereqs} render={p => (
          <Row
            key={`p-${p.semId}-${p.course.id}`}
            tone="alert"
            main={<><Code>{p.course.code}</Code> in {p.semLabel}</>}
            sub={`Needs ${p.missing.join('; ')}`}
            actions={[
              ['Details', () => onShowConflict(p.semId, p.course)],
              ['Jump to', () => onJumpCourse(p.course.code)],
            ]}
          />
        )} />

        <Section title="Not usually offered then" tone="caution" items={terms} render={t => (
          <Row
            key={`t-${t.semId}-${t.course.id}`}
            tone="caution"
            main={<><Code>{t.course.code}</Code> in {t.semLabel}</>}
            sub={`Usually offered ${t.offered} only`}
            actions={[['Jump to', () => onJumpCourse(t.course.code)]]}
          />
        )} />

        <Section title="Credit load" tone="caution" items={loads} render={l => (
          <Row
            key={`l-${l.semId}`}
            tone={l.kind === 'short' ? 'alert' : 'caution'}
            main={<>{l.semLabel}: {l.credits} cr</>}
            sub={l.kind === 'short'
              ? `Full time needs ${l.limit}+ credits`
              : `More than the usual ${l.limit}`}
            actions={[['Jump to', () => onJumpSemester(l.semId)]]}
          />
        )} />

        <Section title="Requirements not yet covered" tone="caution" items={groups} render={g => (
          <Row
            key={`g-${g.label}`}
            tone="caution"
            main={g.label}
            sub={`${g.short} more credit${g.short === 1 ? '' : 's'} needed`}
            actions={[['Show courses', () => onOpenRequirement(g.label)]]}
          />
        )} />

        <Section title="Study abroad: get these approved" tone="info" items={pending} render={(p, i) => (
          <Row
            key={`a-${p.semId}-${i}`}
            tone="info"
            main={<>{p.code ? <Code>{p.code}</Code> : p.label} in {p.semLabel}</>}
            sub="Counts once the study abroad office approves it"
            actions={[['Jump to', () => (p.code ? onJumpCourse(p.code) : onJumpSemester(p.semId))]]}
          />
        )} />
      </div>
    </div>,
    document.body,
  )
}

const TONES = {
  alert:   '#b91c1c',
  caution: '#92400e',
  info:    ABROAD.color,
}

function Section({ title, tone, items, render }) {
  if (items.length === 0) return null
  return (
    <div style={{ padding: '8px 0 2px' }}>
      <p className="text-xs uppercase tracking-[0.14em]" style={{ ...mono, color: TONES[tone], padding: '0 18px 4px', fontSize: '10px' }}>
        {title} · {items.length}
      </p>
      {items.map(render)}
    </div>
  )
}

function Row({ tone, main, sub, actions }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: '10px',
      padding: '7px 18px', borderLeft: `3px solid ${TONES[tone]}`, marginLeft: '12px',
    }}>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p className="text-sm" style={{ color: '#3d2215', lineHeight: 1.4 }}>{main}</p>
        <p className="text-xs" style={{ color: '#756859', lineHeight: 1.4, overflowWrap: 'anywhere' }}>{sub}</p>
      </div>
      <div style={{ display: 'flex', gap: '10px', flexShrink: 0 }}>
        {actions.map(([label, onClick]) => (
          <button
            key={label}
            onClick={onClick}
            style={{
              ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.1em',
              background: 'none', border: 'none', padding: 0, cursor: 'pointer',
              color: '#7f1d1d', textDecoration: 'underline', textUnderlineOffset: '3px',
            }}
          >
            {label}
          </button>
        ))}
      </div>
    </div>
  )
}

function Code({ children }) {
  return <span style={{ ...mono, fontWeight: 700, color: '#7f1d1d', fontSize: '12px' }}>{children}</span>
}
