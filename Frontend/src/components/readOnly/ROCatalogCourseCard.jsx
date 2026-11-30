import { useState } from 'react'
import { STATUS } from '../../constants/planEditorData'
import { mono } from '../../constants/theme'
import CourseInfoModal from '../CourseInfoModal'
import WarningChip from '../WarningChip'

export default function CourseCard({ course, highlighted, compact = false, prereqMissing, onRemove, onToggleComplete }) {
  const [showInfo, setShowInfo] = useState(false)
  const s = STATUS[course.status]
  const isComplete = course.status === 'completed'
  const courseInfo = {
    code: course.code,
    name: course.name,
    credits: course.credits,
    description: course.description ?? '',
  }
// Some catalog entries have no real name and repeat the code -- skip that line
  const showName = course.name && course.name.trim() !== course.code
  // Already-completed courses were taken, so an unmet prereq no longer matters
  const prereqWarning = !isComplete && prereqMissing?.length > 0
  const prereqTitle = prereqWarning ? `Prerequisites not met: ${prereqMissing.join(', ')}` : undefined
  const prereqRing = prereqWarning ? '0 0 0 2px #dc2626' : 'none'

  // Status reads from the card's colour; the edge carries it at full strength
  const cardStyle = {
    backgroundColor: s.bg,
    borderLeft: `4px solid ${s.edge}`,
    outline: highlighted ? '2px solid #7f1d1d' : 'none',
    outlineOffset: '2px',
    boxShadow: prereqRing,
    transition: 'outline-color 0.15s',
  }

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
    </button>
  )

  if (compact) {
    return (
      <>
        <div
          className="course-card"
          title={[showName && course.name, prereqTitle].filter(Boolean).join(' — ') || undefined}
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
        className="plan-rise course-card"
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
            <span className="text-xs font-bold" style={{ ...mono, color: s.text, opacity: 0.8, lineHeight: '1.8' }}>
              {course.credits}cr
            </span>
          </div>
        </div>
        {/* Full card width, so the warning doesn't wrap around the controls */}
        {prereqWarning && (
          <WarningChip title={prereqTitle} style={{ marginTop: '6px' }}>
            {/* nbsp inside each code so "CS 1420" never splits across lines */}
            Needs {prereqMissing.join(', ').replace(/ (?=\d)/g, '\u00a0')}
          </WarningChip>
        )}
      </div>

      {showInfo && (
        <CourseInfoModal course={courseInfo} onClose={() => setShowInfo(false)} />
      )}
    </>
  )
}
