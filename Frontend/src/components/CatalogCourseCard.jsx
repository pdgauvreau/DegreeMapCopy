import { useState } from 'react'
import { mono } from '../constants/theme'
import CourseInfoModal from './CourseInfoModal'

// Clicking the card opens the course's info, where transfer credit can be
// recorded (onSetTransfer) or undone
export default function CatalogCourseCard({ course, isPlanned, onDragStart, onDragEnd, onHighlight, isTransfer = false, onSetTransfer }) {
  const [hovered, setHovered] = useState(false)
  const [showInfo, setShowInfo] = useState(false)
  const [expanded, setExpanded] = useState(false)

  if (isPlanned) {
    return (
      <>
        {/* Already planned: dragging it onto a semester offers to move it there */}
        <div
          draggable
          onDragStart={e => { e.dataTransfer.effectAllowed = 'move'; onDragStart(course) }}
          onDragEnd={onDragEnd}
          onClick={() => setShowInfo(true)}
          onMouseEnter={() => { setHovered(true); onHighlight(course.code) }}
          onMouseLeave={() => { setHovered(false); onHighlight(null) }}
          title={`${course.name} — in your plan. Drag to a semester to move it there.`}
          style={{
            backgroundColor: hovered ? 'rgba(196,184,172,0.30)' : 'rgba(196,184,172,0.18)',
            border: `1px solid ${hovered ? '#b0a49a' : '#998b7e'}`,
            borderRadius: '5px',
            padding: '6px 9px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '6px',
            cursor: 'grab',
            transition: 'background-color 0.15s, border-color 0.15s',
            userSelect: 'none',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', minWidth: 0 }}>
            {/* Lock icon */}
            <svg width="9" height="11" viewBox="0 0 11 13" fill="none" style={{ flexShrink: 0, opacity: 0.45 }}>
              <rect x="1" y="5.5" width="9" height="7" rx="1.5" stroke="#756859" strokeWidth="1.2" />
              <path d="M3 5.5V3.5a2.5 2.5 0 0 1 5 0v2" stroke="#756859" strokeWidth="1.2" strokeLinecap="round" />
              <circle cx="5.5" cy="9" r="1" fill="#756859" />
            </svg>
            <span
              className="text-xs font-bold uppercase tracking-[0.06em]"
              style={{ ...mono, color: '#756859', fontSize: '10px', whiteSpace: 'nowrap' }}
            >
              {course.code}
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flexShrink: 0 }}>
            <span style={{ ...mono, fontSize: '9px', color: '#b8aca2' }}>{course.credits}cr</span>
            <button
              onClick={e => { e.stopPropagation(); setShowInfo(true) }}
              title="Course info"
              style={{
                background: 'none', border: 'none', cursor: 'pointer', padding: 0,
                color: '#756859', opacity: hovered ? 0.8 : 0.4, lineHeight: 1,
                transition: 'opacity 0.15s',
              }}
              onMouseEnter={e => e.currentTarget.style.opacity = '1'}
              onMouseLeave={e => e.currentTarget.style.opacity = hovered ? '0.8' : '0.4'}
            >
              <svg width="10" height="10" viewBox="0 0 13 13" fill="none">
                <circle cx="6.5" cy="6.5" r="5.75" stroke="currentColor" strokeWidth="1.2" />
                <line x1="6.5" y1="5.5" x2="6.5" y2="9.5" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
                <circle cx="6.5" cy="3.8" r="0.7" fill="currentColor" />
              </svg>
            </button>
          </div>
        </div>
        {showInfo && <CourseInfoModal course={course} onClose={() => setShowInfo(false)} transfer={isTransfer} onSetTransfer={onSetTransfer} />}
      </>
    )
  }

  // Catalog names are often just the code again ("CS 4400") — skip the
  // duplicate line so the compact card stays one row where possible.
  const showName = course.name && course.name.trim().toUpperCase() !== course.code.toUpperCase()
  // Transfer credit: already met, so the card goes dark and can't be dragged
  // into a semester. Clicking it opens the info popup, which offers Undo.
  const t = isTransfer
  const light = 'rgba(242,235,227,0.75)'

  return (
    <>
      <div
        draggable={!t}
        onDragStart={t ? undefined : e => { e.dataTransfer.effectAllowed = 'copy'; onDragStart(course) }}
        onDragEnd={t ? undefined : onDragEnd}
        onClick={() => setShowInfo(true)}
        onMouseEnter={() => setHovered(true)}
        onMouseLeave={() => setHovered(false)}
        title={t ? 'Transfer credit: click to undo' : undefined}
        style={{
          backgroundColor: t ? (hovered ? '#5c2c1c' : '#4a2216') : hovered ? '#f6f2ed' : 'rgba(242,235,227,0.5)',
          border: `1px solid ${t ? '#4a2216' : hovered || expanded ? '#7f1d1d' : '#998b7e'}`,
          borderRadius: '5px',
          padding: '7px 10px',
          display: 'flex',
          flexDirection: 'column',
          gap: '2px',
          cursor: t ? 'pointer' : 'grab',
          transition: 'background-color 0.15s, border-color 0.15s',
          userSelect: 'none',
          minWidth: 0,
        }}
      >
        <div className="flex items-center" style={{ gap: '8px' }}>
          <span className="text-xs font-bold uppercase tracking-[0.08em]"
            style={{ ...mono, color: t ? '#f2ebe3' : '#7f1d1d', whiteSpace: 'nowrap' }}>
            {course.code}
          </span>
          <span style={{ ...mono, fontSize: '10px', color: t ? light : '#756859', whiteSpace: 'nowrap' }}>{course.credits}cr</span>
          {/* Just a check, so it fits in a narrow sidebar */}
          {t && (
            <span title="Transfer credit" aria-label="Transfer credit" style={{
              ...mono, fontSize: '10px', fontWeight: 700, lineHeight: 1, flexShrink: 0,
              color: '#4a2216', backgroundColor: '#bbf7d0', borderRadius: '3px', padding: '2px 4px',
            }}>
              ✓
            </span>
          )}

          <div className="flex items-center" style={{ gap: '7px', marginLeft: 'auto', flexShrink: 0 }}>
            <button
              onClick={e => { e.stopPropagation(); setExpanded(x => !x) }}
              title={expanded ? 'Hide description' : 'Show description'}
              aria-expanded={expanded}
              style={{
                background: 'none', border: 'none', cursor: 'pointer', padding: 0,
                color: t ? light : expanded ? '#7f1d1d' : '#756859', lineHeight: 1,
                opacity: expanded ? 1 : hovered ? 0.9 : 0.5,
                transition: 'opacity 0.15s, color 0.15s',
              }}
            >
              <svg width="11" height="11" viewBox="0 0 12 12" fill="none"
                style={{ display: 'block', transform: expanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }}>
                <path d="M2.5 4.5 6 8l3.5-3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>

            <button
              onClick={e => { e.stopPropagation(); setShowInfo(true) }}
              title="Course info"
              style={{
                background: 'none', border: 'none', cursor: 'pointer', padding: 0,
                color: t ? light : '#756859', lineHeight: 1, flexShrink: 0,
                opacity: hovered ? 0.9 : 0.5,
                transition: 'opacity 0.15s',
              }}
              onMouseEnter={e => e.currentTarget.style.opacity = '1'}
              onMouseLeave={e => e.currentTarget.style.opacity = hovered ? '0.9' : '0.5'}
            >
              <svg width="12" height="12" viewBox="0 0 13 13" fill="none" style={{ display: 'block' }}>
                <circle cx="6.5" cy="6.5" r="5.75" stroke="currentColor" strokeWidth="1.2" />
                <line x1="6.5" y1="5.5" x2="6.5" y2="9.5" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
                <circle cx="6.5" cy="3.8" r="0.7" fill="currentColor" />
              </svg>
            </button>

            {!t && <span style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '2px',
              opacity: hovered ? 0.6 : 0.3,
              transition: 'opacity 0.15s',
              flexShrink: 0,
            }}>
              {[...Array(6)].map((_, i) => (
                <span key={i} style={{ width: '3px', height: '3px', borderRadius: '50%', backgroundColor: '#7f1d1d', display: 'block' }} />
              ))}
            </span>}
          </div>
        </div>

        {showName && (
          <p className="text-xs font-medium truncate" title={course.name}
            style={{ color: t ? '#f2ebe3' : '#4a2216', lineHeight: '1.4' }}>
            {course.name}
          </p>
        )}

        {expanded && (
          <p className="text-xs" style={{ color: t ? light : '#7a6a5e', lineHeight: '1.55', marginTop: '4px', maxWidth: '72ch', cursor: 'auto', userSelect: 'text' }}>
            {course.desc || 'No description available.'}
          </p>
        )}
      </div>
      {showInfo && <CourseInfoModal course={course} onClose={() => setShowInfo(false)} transfer={isTransfer} onSetTransfer={onSetTransfer} />}
    </>
  )
}
