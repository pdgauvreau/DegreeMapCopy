import { useState } from 'react'
import { STATUS } from '../constants/planEditorData'
import { mono } from '../constants/theme'
import CourseInfoModal from './CourseInfoModal'
import WarningChip from './WarningChip'
import { ABROAD } from '../constants/semesterKinds'
import { usePlan } from '../lib/planContext'
import WorkloadMeter from './WorkloadMeter'
import NotesButton from './NotesButton'

const ABROAD_TITLE = 'Taken abroad: counts once the study abroad office approves the equivalency. Click when it is.'
const APPROVED_TITLE = 'Approved by the study abroad office. Click to mark it pending again.'

export default function CourseCard({ course, highlighted, compact = false, abroad = false, abroadApproved = false, onToggleApproved, prereqMissing, termsOffered, onRemove, onToggleComplete, onDragStart, onDragEnd, onShowConflict }) {
  const [showInfo, setShowInfo] = useState(false)
  const [dragging, setDragging] = useState(false)
  const workload = usePlan()?.workloadFor?.(course.id)
  const s = STATUS[course.status]
  const isComplete = course.status === 'completed'
  // The info popup loads the rest (prerequisites, offering) from the catalog
  const courseInfo = course
  // Some catalog entries have no real name and repeat the code -- skip that line
  const showName = course.name && course.name.trim() !== course.code
  // Already-completed courses were taken, so an unmet prereq no longer matters
  const prereqWarning = !isComplete && prereqMissing?.length > 0
  const prereqTitle = prereqWarning ? `Prerequisites not met: ${prereqMissing.join(', ')}` : undefined
  // termsOffered is set only when this semester isn't one the course is usually offered in
  const termWarning = !isComplete && Boolean(termsOffered)
  const termTitle = termWarning ? `Usually offered ${termsOffered} only` : undefined
  const prereqRing = prereqWarning ? '0 0 0 2px #dc2626' : termWarning ? '0 0 0 2px #c98a12' : 'none'

  // Status reads from the card's colour; the edge carries it at full strength
  const cardStyle = {
    backgroundColor: s.bg,
    borderLeft: `4px solid ${s.edge}`,
    outline: highlighted ? '2px solid #7f1d1d' : 'none',
    outlineOffset: '2px',
    boxShadow: prereqRing,
    transition: 'outline-color 0.15s, opacity 0.15s',
    // The card stays put while dragged; fade it so the moving copy stands out
    opacity: dragging ? 0.4 : 1,
    cursor: onDragStart ? 'grab' : undefined,
  }

  // Planned cards drag to another semester (a move, not a copy)
  const dragProps = onDragStart ? {
    draggable: true,
    onDragStart: e => { e.dataTransfer.effectAllowed = 'move'; setDragging(true); onDragStart(course) },
    onDragEnd: () => { setDragging(false); onDragEnd?.() },
  } : {}

  const iconButton = {
    background: 'none', border: 'none', cursor: 'pointer', padding: 0,
    color: s.text, opacity: 0.55, lineHeight: 1, transition: 'opacity 0.15s',
  }
  const brighten = e => { e.currentTarget.style.opacity = '1' }
  const dim      = e => { e.currentTarget.style.opacity = '0.55' }

  const completeToggle = (size) => onToggleComplete && (
    <button
      onClick={e => { e.stopPropagation(); onToggleComplete(course.id) }}
      title={isComplete ? 'Mark as planned' : 'Mark as completed'}
      aria-label={isComplete ? 'Mark as planned' : 'Mark as completed'}
      style={{ ...iconButton, color: s.edge, opacity: 1, flexShrink: 0 }}
    >
      <svg width={size} height={size} viewBox="0 0 14 14" fill="none">
        <circle cx="7" cy="7" r="6" stroke="currentColor" strokeWidth="1.3" fill={isComplete ? 'currentColor' : 'none'} />
        {isComplete && (
          <path d="M4 7l2 2 4-4.5" stroke="#fff" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
        )}
      </svg>
    </button>
  )

  const infoButton = (size) => (
    <button
      onClick={e => { e.stopPropagation(); setShowInfo(true) }}
      title="Course info"
      aria-label="Course info"
      style={iconButton}
      onMouseEnter={brighten}
      onMouseLeave={dim}
    >
      <svg width={size} height={size} viewBox="0 0 13 13" fill="none">
        <circle cx="6.5" cy="6.5" r="5.75" stroke="currentColor" strokeWidth="1.2" />
        <line x1="6.5" y1="5.5" x2="6.5" y2="9.5" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
        <circle cx="6.5" cy="3.8" r="0.7" fill="currentColor" />
      </svg>
    </button>
  )

  const removeButton = (size) => onRemove && (
    <button
      onClick={e => { e.stopPropagation(); onRemove(course.id) }}
      title="Remove course"
      aria-label="Remove course"
      style={iconButton}
      onMouseEnter={brighten}
      onMouseLeave={dim}
    >
      <svg width={size} height={size} viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
        <line x1="1" y1="1" x2="9" y2="9" />
        <line x1="9" y1="1" x2="1" y2="9" />
      </svg>
    </button>
  )

  if (compact) {
    return (
      <>
        <div
          {...dragProps}
          className="course-card"
          data-tour="course-card"
          data-course-id={course.id}
          title={[showName && course.name, prereqTitle, termTitle, abroad && (abroadApproved ? 'Abroad: approved' : 'Abroad: pending approval')].filter(Boolean).join(' — ') || undefined}
          style={{
            ...cardStyle,
            padding: '5px 7px',
            borderRadius: '4px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '4px',
          }}
        >
          <span
            className="text-xs font-bold uppercase tracking-[0.06em]"
            style={{ ...mono, color: s.text, fontSize: '10px', lineHeight: '1.4', flex: 1, minWidth: 0 }}
          >
            {course.code}
          </span>
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
            {abroad && !isComplete && (
              // Filled once approved, hollow while pending
              <span aria-label={abroadApproved ? 'Abroad, approved' : 'Abroad, pending approval'} style={{
                width: '6px', height: '6px', borderRadius: '50%', flexShrink: 0,
                border: `1.5px solid ${ABROAD.color}`, backgroundColor: abroadApproved ? ABROAD.color : 'transparent',
              }} />
            )}
            <NotesButton courseId={course.id} tone="onCard" />
            {!isComplete && <WorkloadMeter workload={workload} height={8} />}
            <span style={{ ...mono, fontSize: '9px', color: s.text, opacity: 0.75 }}>
              {course.credits}cr
            </span>
            <div className="course-card-actions" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              {completeToggle(10)}
              {infoButton(10)}
              {removeButton(9)}
            </div>
          </div>
        </div>
        {showInfo && <CourseInfoModal course={courseInfo} onClose={() => setShowInfo(false)} />}
      </>
    )
  }

  return (
    <>
      <div
        {...dragProps}
        className="plan-rise course-card"
        data-tour="course-card"
        data-course-id={course.id}
        style={{
          ...cardStyle,
          padding: '9px 12px',
          borderRadius: '5px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <p className="text-xs font-bold uppercase tracking-[0.08em]"
              style={{ ...mono, color: s.text, lineHeight: '1.8' }}>
              {course.code}
            </p>
            {showName && (
              <p className="text-xs" style={{ color: s.text, opacity: 0.85, lineHeight: '1.5' }}>
                {course.name}
              </p>
            )}
          </div>
          {/* Controls sit beside the credits, not under them, so a card
              with no name line is a single row tall */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
            <div className="course-card-actions" style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
              {completeToggle(13)}
              {infoButton(13)}
              {removeButton(11)}
            </div>
            <NotesButton courseId={course.id} tone="onCard" />
            {!isComplete && <WorkloadMeter workload={workload} />}
            <span className="text-xs font-bold" style={{ ...mono, color: s.text, opacity: 0.8, lineHeight: '1.8' }}>
              {course.credits}cr
            </span>
          </div>
        </div>
        {/* Full card width, so the warning doesn't wrap around the controls */}
        {prereqWarning && (
          // Click for which prerequisites are missing, and where they are
          <button
            data-tour="prereq-chip"
            onClick={e => { e.stopPropagation(); onShowConflict?.() }}
            title={`${prereqTitle} — click for details`}
            style={{ display: 'block', background: 'none', border: 'none', padding: 0, cursor: 'pointer', textAlign: 'left' }}
          >
            <WarningChip title={prereqTitle} style={{ marginTop: '6px' }}>
              {/* nbsp inside each code so "CS 1420" never splits across lines */}
              Needs {prereqMissing.join(', ').replace(/ (?=\d)/g, '\u00a0')}
            </WarningChip>
          </button>
        )}
        {termWarning && (
          <WarningChip tone="caution" title={termTitle} style={{ marginTop: '6px' }}>
            Usually {termsOffered} only
          </WarningChip>
        )}
        {abroad && !isComplete && (
          // Click once the study abroad office approves it (and again to undo)
          <button
            onClick={e => { e.stopPropagation(); onToggleApproved?.() }}
            aria-pressed={abroadApproved}
            title={abroadApproved ? APPROVED_TITLE : ABROAD_TITLE}
            style={{
              ...mono, display: 'inline-block', marginTop: '6px', padding: '2px 6px', borderRadius: '3px',
              fontSize: '9px', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase', cursor: 'pointer',
              color: abroadApproved ? '#f2ebe3' : ABROAD.color,
              backgroundColor: abroadApproved ? ABROAD.color : ABROAD.tint,
              border: `1px ${abroadApproved ? 'solid' : 'dashed'} ${abroadApproved ? ABROAD.color : ABROAD.border}`,
            }}
          >
            {abroadApproved ? '✓ Abroad · approved' : 'Abroad · pending approval'}
          </button>
        )}
      </div>

      {showInfo && (
        <CourseInfoModal course={courseInfo} onClose={() => setShowInfo(false)} />
      )}
    </>
  )
}
