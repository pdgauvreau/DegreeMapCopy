import { useState } from 'react'
import { mono } from '../constants/theme'
import CourseCard from './CourseCard'
import SlotCard from './SlotCard'
import WarningChip from './WarningChip'
import { FULL_TIME_MIN, HEAVY_LOAD } from '../constants/planEditorData'
import { ABROAD, semesterCredits } from '../constants/semesterKinds'
import { usePlan } from '../lib/planContext'
import { semesterEffort } from '../lib/workload'
import NotesButton from './NotesButton'

// Small globe for study abroad semesters
const Globe = ({ size = 11 }) => (
  <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.3" aria-hidden="true" style={{ flexShrink: 0 }}>
    <circle cx="8" cy="8" r="6.5" /><path d="M1.5 8h13M8 1.5c2 2 2.8 4.2 2.8 6.5S10 12.5 8 14.5M8 1.5C6 3.5 5.2 5.7 5.2 8S6 12.5 8 14.5" />
  </svg>
)

export default function SemesterColumn({
  semester,
  draggingOver,
  setDraggingOver,
  isDragging,
  onDrop,
  isDragSource = false,
  onCourseDragStart,
  onCourseDragEnd,
  highlightedCode,
  onRemoveCourse,
  onDeleteSemester,
  onToggleComplete,
  onAddCourse,
  onSetFullTime,
  errorFlash,
  prereqIssues,
  termWarnings,
  onShowConflict,
  onOpenSlot,
  onDismissSlot,
  onEditKind,
  onAddPlaceholder,
  onSetApproval,
  compact = false,
}) {
  const [addHovered,     setAddHovered]     = useState(false)
  const [confirmDelete,  setConfirmDelete]  = useState(false)
  const [ftHovered,      setFtHovered]      = useState(false)
  const isFullTime = semester.is_full_time !== false

  // Study abroad, or a gap (no classes: internship, co-op, time off)
  const gap    = semester.kind === 'gap'
  const abroad = semester.kind === 'abroad'
  // Courses plus any study abroad placeholder credits
  const credits = semesterCredits(semester)
  // Credits weighted by how demanding students found each course
  const effort = semesterEffort(semester.courses, usePlan()?.workloadFor)
  const effortHeavy = effort != null && effort > HEAVY_LOAD && credits <= HEAVY_LOAD
  const effortTitle = effort != null
    ? `Effort score ${effort}: credits weighted by course difficulty (student ratings, or estimated from course level). A typical course counts at face value.`
    : undefined
  // A course dragged out of this semester has nowhere to go in it
  const isOver = draggingOver === semester.id && !isDragSource

  // A full-time semester must carry FULL_TIME_MIN credits. Empty semesters
  // aren't flagged -- they're just not planned yet.
  const creditsShort = !gap && isFullTime && credits > 0 ? Math.max(0, FULL_TIME_MIN - credits) : 0
  const fullTimeTitle = creditsShort > 0
    ? `Full time needs ${FULL_TIME_MIN}+ credits. Add ${creditsShort} more, or click to switch to part time.`
    : 'Click to toggle full time / part time'

  // No visible title: the canvas's term column and year row already say
  // which semester this is. The name stays available to screen readers.
  return (
    <div
      role="group"
      aria-label={semester.term}
      onDragOver={e => {
        e.preventDefault()
        // Catalog courses are copied in; planned courses move between
        // semesters. A gap semester takes neither.
        e.dataTransfer.dropEffect = gap ? 'none' : e.dataTransfer.effectAllowed === 'move' ? 'move' : 'copy'
        setDraggingOver(semester.id)
      }}
      onDragLeave={e => { if (!e.currentTarget.contains(e.relatedTarget)) setDraggingOver(null) }}
      onDrop={e => { e.preventDefault(); onDrop(semester.id) }}
      // Clicking the semester itself (not a course or a button) opens its settings
      // (Popups opened from a course, like its info, are portaled elsewhere in
      // the page but still bubble here, so only clicks inside the card count.)
      onClick={e => {
        if (!onEditKind || confirmDelete || !e.currentTarget.contains(e.target)) return
        if (e.target.closest('button, a, input, select, [role="button"], .course-card')) return
        onEditKind(semester.id)
      }}
      className={errorFlash ? 'prereq-error-flash' : undefined}
      style={{
        border: isOver && !gap ? '2px dashed #7f1d1d'
          : isDragging ? '2px dashed #998b7e'
          : gap ? '1px dashed #998b7e'
          : abroad ? `1px solid ${ABROAD.border}`
          : '1px solid #998b7e',
        // Same red ring as a course with unmet prerequisites
        boxShadow: creditsShort > 0 && !isOver ? '0 0 0 2px #dc2626' : 'none',
        borderRadius: '8px',
        overflow: 'hidden',
        cursor: onEditKind ? 'pointer' : undefined,
        // A gap is striped: time passes, no classes
        background: gap
          ? 'repeating-linear-gradient(135deg, rgba(196,184,172,0.16) 0 8px, rgba(242,235,227,0.4) 8px 16px)'
          : isOver ? 'rgba(127,29,29,0.06)'
          : abroad ? ABROAD.tint
          : 'rgba(242,235,227,0.5)',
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
        backgroundColor: isOver && !gap ? 'rgba(127,29,29,0.08)' : abroad ? 'rgba(29,79,127,0.08)' : 'rgba(196,184,172,0.18)',
        transition: 'background-color 0.15s',
        minHeight: '38px',
      }}>
        {confirmDelete ? (
          /* ── Delete confirmation ── */
          <>
            <span className="text-xs" style={{ ...mono, color: '#7f1d1d', flex: 1, fontWeight: 700 }}
              title={semester.courses.length ? 'Its courses move to Unscheduled, below the plan' : undefined}>
              {semester.courses.length ? 'Remove? Courses go to Unscheduled' : 'Remove semester?'}
            </span>
            <button
              onClick={() => onDeleteSemester?.(semester.id)}
              style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.1em', color: '#7f1d1d', fontWeight: 700, background: 'none', border: 'none', cursor: 'pointer', flexShrink: 0 }}
            >
              Yes
            </button>
            <button
              onClick={() => setConfirmDelete(false)}
              style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.1em', color: '#756859', background: 'none', border: 'none', cursor: 'pointer', flexShrink: 0 }}
            >
              No
            </button>
          </>
        ) : (
          /* ── Normal header: credits (or Gap), study abroad, enrollment, type, remove ── */
          <>
            {gap ? (
              <button onClick={() => onEditKind?.(semester.id)} title="A gap semester: no classes. Click to change."
                className="text-xs uppercase"
                style={{ ...mono, flex: 1, minWidth: 0, textAlign: 'left', fontWeight: 700, letterSpacing: '0.12em', color: '#756859', background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}>
                Gap
              </button>
            ) : (
              <span className="text-xs" style={{ ...mono, color: isOver ? '#7f1d1d' : creditsShort > 0 ? '#b91c1c' : '#4a2216', fontWeight: 700, flex: 1, minWidth: 0, display: 'flex', alignItems: 'baseline', gap: '8px' }}>
                <span style={{ whiteSpace: 'nowrap' }}>{credits} <span style={{ fontWeight: 400, color: creditsShort > 0 ? '#b91c1c' : '#756859' }}>cr</span></span>
                {effort != null && semester.courses.length > 0 && (
                  <span title={effortTitle} style={{ whiteSpace: 'nowrap', fontWeight: 400, fontSize: '10px', color: effortHeavy ? '#92400e' : '#998b7e' }}>
                    ≈{effort} effort
                  </span>
                )}
                {abroad && (
                  <button onClick={() => onEditKind?.(semester.id)}
                    title={`Study abroad${semester.note ? `: ${semester.note}` : ''}. Click to change.`}
                    style={{ ...mono, display: 'inline-flex', alignItems: 'center', gap: '4px', minWidth: 0, alignSelf: 'center',
                      fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em',
                      color: ABROAD.color, background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}>
                    <Globe />
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {semester.note || 'Abroad'}
                    </span>
                  </button>
                )}
              </span>
            )}
            {/* Full time is the norm, so once a semester meets it the badge
                only shows on hover. It always shows on an empty semester
                (so the student can pick before adding classes), when the
                semester falls short (switching to part time is one fix),
                and for part time. */}
            <NotesButton semesterId={semester.id} />
            {/* Semester settings: type, enrollment, note (clicking the card does the same) */}
            {onEditKind && (
              <button
                className="semester-hover-only"
                onClick={() => onEditKind(semester.id)}
                title="Edit this semester: regular, study abroad or gap; full or part time"
                style={{
                  ...mono, flexShrink: 0, cursor: 'pointer', background: 'none', border: 'none', padding: '2px',
                  fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: '#998b7e',
                }}
                onMouseEnter={e => e.currentTarget.style.color = '#7f1d1d'}
                onMouseLeave={e => e.currentTarget.style.color = '#998b7e'}
              >
                Edit
              </button>
            )}
            {onSetFullTime && !gap && (
              // Shows what a click does: hovering "Full Time" reads "Make part time"
              <button
                className={isFullTime && credits > 0 && creditsShort === 0 ? 'semester-hover-only' : undefined}
                onClick={() => onSetFullTime(semester.id, !isFullTime)}
                onMouseEnter={() => setFtHovered(true)}
                onMouseLeave={() => setFtHovered(false)}
                title={fullTimeTitle}
                style={{
                  ...mono, flexShrink: 0, cursor: 'pointer',
                  display: 'inline-flex', alignItems: 'center', gap: '4px',
                  fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em',
                  padding: '2px 6px', borderRadius: '3px',
                  border: `1px solid ${isFullTime ? 'rgba(127,29,29,0.3)' : '#998b7e'}`,
                  color: isFullTime ? '#7f1d1d' : '#756859',
                  backgroundColor: isFullTime ? 'rgba(127,29,29,0.06)' : 'transparent',
                  transition: 'border-color 0.15s, color 0.15s, background-color 0.15s',
                }}
              >
                <svg width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M2 4h7.5M7.5 2 9.5 4 7.5 6M10 8H2.5M4.5 6 2.5 8l2 2" />
                </svg>
                {ftHovered ? (isFullTime ? 'Make part time' : 'Make full time') : (isFullTime ? 'Full Time' : 'Part Time')}
              </button>
            )}
            {onDeleteSemester && (
              <button
                className="semester-hover-only"
                onClick={() => setConfirmDelete(true)}
                title="Remove semester"
                style={{
                  background: 'none', border: 'none', cursor: 'pointer', padding: '2px',
                  color: '#998b7e', lineHeight: 1, flexShrink: 0, transition: 'color 0.15s',
                }}
                onMouseEnter={e => e.currentTarget.style.color = '#7f1d1d'}
                onMouseLeave={e => e.currentTarget.style.color = '#998b7e'}
              >
                <svg width="9" height="9" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                  <line x1="1" y1="1" x2="9" y2="9" /><line x1="9" y1="1" x2="1" y2="9" />
                </svg>
              </button>
            )}
          </>
        )}
      </div>

      <div style={{ padding: '10px', display: 'flex', flexDirection: 'column', gap: '7px' }}>
        {creditsShort > 0 && (
          <WarningChip title={fullTimeTitle} style={{ alignSelf: 'flex-start' }}>
            Not full time: {creditsShort}{' '}cr short of {FULL_TIME_MIN}
          </WarningChip>
        )}
        {gap && (
          <p className="text-xs" style={{ ...mono, color: '#756859', lineHeight: 1.6, padding: '4px 2px' }}>
            {isOver ? 'No classes in a gap semester' : semester.note || 'No classes this semester'}
          </p>
        )}
        {!gap && effortHeavy && (
          <WarningChip tone="caution" style={{ alignSelf: 'flex-start' }} title={effortTitle}>
            Demanding mix: feels like ~{effort} cr
          </WarningChip>
        )}
        {!gap && credits > HEAVY_LOAD && (
          <WarningChip tone="caution" style={{ alignSelf: 'flex-start' }}
            title={`${credits} credits is more than the usual ${HEAVY_LOAD}. Consider moving a course to a lighter semester.`}>
            Heavy load: {credits} cr (over {HEAVY_LOAD})
          </WarningChip>
        )}
        {isOver && !gap && (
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
            abroad={abroad}
            abroadApproved={!!course.abroadApproved}
            onToggleApproved={() => onSetApproval?.(semester.id, course.id, !course.abroadApproved)}
            prereqMissing={prereqIssues?.get(`${semester.id}:${course.id}`)}
            termsOffered={termWarnings?.get(`${semester.id}:${course.id}`)}
            onRemove={courseId => onRemoveCourse(semester.id, courseId)}
            onToggleComplete={onToggleComplete}
            onShowConflict={() => onShowConflict?.(semester.id, course)}
            onDragStart={onCourseDragStart}
            onDragEnd={onCourseDragEnd}
          />
        ))}
        {/* Open slots from a premade track, still to be filled */}
        {(semester.slots ?? []).map(slot => (
          <SlotCard
            key={`slot-${slot.id}`}
            slot={slot}
            compact={compact}
            onOpen={s => onOpenSlot?.(semester.id, s)}
            onDismiss={s => onDismissSlot?.(semester.id, s)}
          />
        ))}
        {abroad && !isOver && onAddPlaceholder && (
          <button
            onClick={() => onAddPlaceholder(semester.id)}
            title="Credits you'll earn abroad that aren't matched to a U course yet"
            style={{
              ...mono, marginTop: '3px', padding: '7px',
              border: `1px dashed ${ABROAD.border}`, borderRadius: '5px', backgroundColor: 'transparent',
              color: ABROAD.color, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.12em',
              cursor: 'pointer', width: '100%',
            }}
          >
            + Placeholder credits
          </button>
        )}
        {!isOver && !gap && (
          <button
            data-tour="add-course"
            onClick={() => onAddCourse?.(semester.id)}
            onMouseEnter={() => setAddHovered(true)}
            onMouseLeave={() => setAddHovered(false)}
            style={{
              ...mono, marginTop: '3px', padding: '9px',
              border: `1px dashed ${addHovered ? '#7f1d1d' : '#998b7e'}`,
              borderRadius: '5px',
              backgroundColor: 'transparent',
              color: addHovered ? '#7f1d1d' : '#998b7e',
              fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.12em',
              cursor: 'pointer', width: '100%',
              transition: 'border-color 0.15s, color 0.15s',
            }}
          >
            + Add Course
          </button>
        )}
      </div>
    </div>
  )
}
