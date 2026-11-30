import { useState } from 'react'
import { mono } from '../../constants/theme'
import CourseCard from './ROCourseCard'
import WarningChip from '../WarningChip'
import { FULL_TIME_MIN } from '../../constants/planEditorData'
import NotesButton from '../NotesButton'

export default function SemesterColumn({
  semester,
  draggingOver,
  setDraggingOver,
  isDragging,
  onDrop,
  highlightedCode,
  errorFlash,
  prereqIssues,
  compact = false,
}) {
  const [addHovered,     setAddHovered]     = useState(false)
  const isFullTime = semester.is_full_time !== false

  const credits = semester.courses.reduce((s, c) => s + c.credits, 0)
  const isOver = draggingOver === semester.id

  // A full-time semester must carry FULL_TIME_MIN credits. Empty semesters
  // aren't flagged -- they're just not planned yet.
  const creditsShort = isFullTime && credits > 0 ? Math.max(0, FULL_TIME_MIN - credits) : 0
  const fullTimeTitle = creditsShort > 0
    ? `Full time needs ${FULL_TIME_MIN}+ credits. Add ${creditsShort} more, or click to switch to part time.`
    : 'Click to toggle full time / part time'

  // No visible title: the canvas's term column and year row already say
  // which semester this is. The name stays available to screen readers.
  return (
    <div
      role="group"
      aria-label={semester.term}
      onDragOver={e => { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; setDraggingOver(semester.id) }}
      onDragLeave={e => { if (!e.currentTarget.contains(e.relatedTarget)) setDraggingOver(null) }}
      onDrop={e => { e.preventDefault(); onDrop(semester.id) }}
      className={errorFlash ? 'prereq-error-flash' : undefined}
      style={{
        border: isOver ? '2px dashed #7f1d1d' : isDragging ? '2px dashed #998b7e' : '1px solid #998b7e',
        // Same red ring as a course with unmet prerequisites
        boxShadow: creditsShort > 0 && !isOver ? '0 0 0 2px #dc2626' : 'none',
        borderRadius: '8px',
        overflow: 'hidden',
        backgroundColor: isOver ? 'rgba(127,29,29,0.06)' : 'rgba(242,235,227,0.5)',
        transition: 'border-color 0.15s, background-color 0.15s',
      }}
    >
      <div className="semester-header" style={{
        padding: '10px 14px',
        borderBottom: `1px solid ${isOver ? 'rgba(127,29,29,0.2)' : '#998b7e'}`,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        gap: '8px',
        backgroundColor: isOver ? 'rgba(127,29,29,0.08)' : 'rgba(196,184,172,0.18)',
        transition: 'background-color 0.15s',
        minHeight: '38px',
      }}>
        <>
  <span
    className="text-xs"
    style={{
      ...mono,
      color: isOver ? '#7f1d1d' : creditsShort > 0 ? '#b91c1c' : '#4a2216',
      fontWeight: 700,
      flex: 1,
      minWidth: 0,
    }}
  >
    {credits}{' '}
    <span
      style={{
        fontWeight: 400,
        color: creditsShort > 0 ? '#b91c1c' : '#756859',
      }}
    >
      cr
    </span>
  </span>
  <NotesButton semesterId={semester.id} />
</>
      </div>

      <div style={{ padding: '10px', display: 'flex', flexDirection: 'column', gap: '7px' }}>
        {creditsShort > 0 && (
          <WarningChip title={fullTimeTitle} style={{ alignSelf: 'flex-start' }}>
            Not full time: {creditsShort}{' '}cr short of {FULL_TIME_MIN}
          </WarningChip>
        )}
        {isOver && (
          <div style={{
            padding: '10px', border: '2px dashed #7f1d1d', borderRadius: '5px',
            textAlign: 'center', color: '#7f1d1d', fontSize: '10px',
            fontFamily: "'Space Mono', monospace", textTransform: 'uppercase',
            letterSpacing: '0.12em', backgroundColor: 'rgba(127,29,29,0.04)',
          }}>
            Drop here
          </div>
        )}
        {semester.courses.map(course => (
          <CourseCard
            key={course.id}
            course={course}
            compact={compact}
            highlighted={highlightedCode === course.code}
            prereqMissing={prereqIssues?.get(`${semester.id}:${course.id}`)}
          />
        ))}
      </div>
    </div>
  )
}
