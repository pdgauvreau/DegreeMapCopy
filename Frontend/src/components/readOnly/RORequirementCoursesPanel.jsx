import { useState } from 'react'
import { mono } from '../../constants/theme'
import ROCatalogCourseCard from './ROCatalogCourseCard'
import ProgressBar from '../ProgressBar'

/**
 * Read only sidebar view listing one requirement's courses (or, with `onSearch`, the
 * whole catalog). Slides in over the requirements list; courses drag
 * straight into semester columns.
 */
export default function RequirementCoursesPanel({
  requirement,
  requirementData,
  courses,
  plannedCodes,
  active,
  onBack,
  onDragStart,
  onDragEnd,
  onHighlight,
  onSearch,
}) {
  const [backHovered, setBackHovered] = useState(false)
  const [showPlanned, setShowPlanned] = useState(false)

  const filtered =  courses ?? []

  const planned   = filtered.filter(c => plannedCodes?.has(c.code))
  const available = filtered.filter(c => !plannedCodes?.has(c.code))

  const emptyMessage = 'All courses are already in your plan.'
  const countLabel = `${available.length} available`

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      {/* Header */}
      <div style={{ flexShrink: 0, paddingBottom: '12px' }}>
        <button
          onClick={onBack}
          onMouseEnter={() => setBackHovered(true)}
          onMouseLeave={() => setBackHovered(false)}
          style={{
            ...mono,
            display: 'inline-flex', alignItems: 'center', gap: '6px',
            background: 'none', border: 'none', padding: '2px 0', cursor: 'pointer',
            fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.2em',
            color: backHovered ? '#7f1d1d' : '#756859',
            transition: 'color 0.15s',
            marginBottom: '10px',
          }}
        >
          <svg width="10" height="10" viewBox="0 0 12 12" fill="none" aria-hidden="true"
            style={{ transform: backHovered ? 'translateX(-2px)' : 'none', transition: 'transform 0.15s' }}>
            <path d="M7.5 2.5 4 6l3.5 3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Requirements
        </button>

        <h2 className="font-bold uppercase tracking-[0.08em]"
          style={{ color: '#4a2216', fontSize: '14px', lineHeight: '1.35', marginBottom: '8px' }}>
          {requirement}
        </h2>

        {requirementData && (
          <div className="flex items-center gap-2" style={{ marginBottom: '12px' }}>
            <div style={{ flex: 1 }}>
              <ProgressBar
                completed={requirementData.completedCredits}
                planned={requirementData.plannedCredits}
                total={requirementData.total}
                height="5px"
              />
            </div>
            <span className="text-xs" style={{ ...mono, color: '#756859', whiteSpace: 'nowrap' }}>
              {requirementData.completedCredits + requirementData.plannedCredits}/{requirementData.total} cr
            </span>
          </div>
        )}

        <div className="flex items-center justify-between" style={{ marginTop: '8px' }}>
          <span className="text-xs" style={{ ...mono, color: '#998b7e', fontSize: '10px' }}>{countLabel}</span>
        </div>
      </div>

      {/* Course list */}
      <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', paddingBottom: '32px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {available.length === 0 ? (
          <p className="text-xs" style={{ ...mono, color: '#756859', lineHeight: '1.6', padding: '4px 0' }}>
            {emptyMessage}
          </p>
        ) : available.map(course => (
          <ROCatalogCourseCard
            key={course.code}
            course={course}
            isPlanned={false}
            onDragStart={onDragStart}
            onDragEnd={onDragEnd}
            onHighlight={onHighlight}
          />
        ))}

        {/* Already-planned courses, tucked away so they don't crowd the list */}
        {planned.length > 0 && (
          <div style={{ marginTop: '10px', borderTop: '1px solid rgba(196,184,172,0.35)', paddingTop: '10px' }}>
            <button
              onClick={() => setShowPlanned(x => !x)}
              aria-expanded={showPlanned}
              style={{
                ...mono,
                display: 'flex', alignItems: 'center', gap: '6px', width: '100%',
                background: 'none', border: 'none', padding: 0, cursor: 'pointer',
                fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.16em',
                color: '#756859', marginBottom: showPlanned ? '6px' : 0,
              }}
            >
              <svg width="9" height="9" viewBox="0 0 12 12" fill="none" aria-hidden="true"
                style={{ transform: showPlanned ? 'rotate(90deg)' : 'none', transition: 'transform 0.15s' }}>
                <path d="M4.5 2.5 8 6l-3.5 3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              In plan ({planned.length})
            </button>
            {showPlanned && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {planned.map(course => (
                  <ROCatalogCourseCard
                    key={course.code}
                    course={course}
                    isPlanned={true}
                    onDragStart={onDragStart}
                    onDragEnd={onDragEnd}
                    onHighlight={onHighlight}
                  />
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
