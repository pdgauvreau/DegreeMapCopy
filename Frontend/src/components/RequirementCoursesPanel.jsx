import { useState, useEffect, useRef } from 'react'
import { mono } from '../constants/theme'
import CatalogCourseCard from './CatalogCourseCard'
import ProgressBar from './ProgressBar'

/**
 * Sidebar view listing one requirement's courses (or, with `onSearch`, the
 * whole catalog). Slides in over the requirements list; courses drag
 * straight into semester columns. In search mode, `courses` (with
 * `browseHint` explaining them) are shown until the user types a query.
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
  browseHint,
  note,
  transferCodes,
  onSetTransfer,
}) {
  const [search, setSearch] = useState('')
  const [searchFocused, setSearchFocused] = useState(false)
  const [backHovered, setBackHovered] = useState(false)
  const [showPlanned, setShowPlanned] = useState(false)
  const inputRef = useRef(null)

  // Fresh search box each time a different requirement opens
  const [lastRequirement, setLastRequirement] = useState(requirement)
  if (requirement !== lastRequirement) {
    setLastRequirement(requirement)
    setSearch('')
    setShowPlanned(false)
  }

  // Remote mode: when `onSearch` is given, results come from the server
  // (the whole catalog) instead of filtering the `courses` prop locally.
  const remote = !!onSearch
  const [remoteResults, setRemoteResults] = useState({ query: '', courses: [] })
  const [searching, setSearching] = useState(false)
  const query = search.trim()

  useEffect(() => {
    if (!remote || !query) return
    let stale = false
    const t = setTimeout(async () => {
      setSearching(true)
      try {
        const results = await onSearch(query)
        if (!stale) setRemoteResults({ query, courses: results })
      } catch (err) {
        console.error('Course search failed:', err)
        if (!stale) setRemoteResults({ query, courses: [] })
      } finally {
        if (!stale) setSearching(false)
      }
    }, 250)
    return () => { stale = true; clearTimeout(t) }
  }, [remote, query, onSearch])

  // Catalog search is useless without a query — put the cursor there
  useEffect(() => {
    if (active && remote) inputRef.current?.focus({ preventScroll: true })
  }, [active, remote])

  const q = query.toLowerCase()
  // Search mode with no query yet: browse the suggestions, if any
  const browsing = remote && !query && (courses?.length ?? 0) > 0
  const filtered = remote
    ? (query ? (remoteResults.query === query ? remoteResults.courses : []) : (courses ?? []))
    : query
      ? (courses ?? []).filter(c =>
          c.code.toLowerCase().includes(q) ||
          c.name?.toLowerCase().includes(q) ||
          c.desc?.toLowerCase().includes(q)
        )
      : (courses ?? [])

  // Courses with transfer credit stay in the list where they are, shown dark
  const planned   = filtered.filter(c => plannedCodes?.has(c.code) && !transferCodes?.has(c.code))
  const available = filtered.filter(c => !plannedCodes?.has(c.code) || transferCodes?.has(c.code))

  const emptyMessage = remote
    ? !query ? 'Search the full catalog by code, name, or keyword.'
      : searching || remoteResults.query !== query ? 'Searching...'
      : planned.length > 0 ? 'All matching courses are already in your plan.'
      : `No courses match "${query}".`
    : query ? `No courses match "${query}".`
    : 'All courses are already in your plan.'

  const countLabel = browsing
    ? `${available.length} suggestions`
    : remote
    ? (query && !searching && remoteResults.query === query ? `${filtered.length} result${filtered.length === 1 ? '' : 's'}` : '')
    : `${available.length} available`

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


        {/* Search */}
        <div style={{ position: 'relative' }}>
          <svg
            style={{ position: 'absolute', left: '9px', top: '50%', transform: 'translateY(-50%)', pointerEvents: 'none' }}
            width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"
          >
            <circle cx="5" cy="5" r="3.5" stroke="#756859" strokeWidth="1.2" />
            <line x1="7.8" y1="7.8" x2="10.5" y2="10.5" stroke="#756859" strokeWidth="1.2" strokeLinecap="round" />
          </svg>
          <input
            ref={inputRef}
            type="text"
            placeholder={remote ? 'Code, name, or keyword...' : 'Filter courses...'}
            value={search}
            onChange={e => setSearch(e.target.value)}
            onFocus={() => setSearchFocused(true)}
            onBlur={() => setSearchFocused(false)}
            style={{
              ...mono,
              width: '100%', height: '30px',
              paddingLeft: '28px', paddingRight: '10px',
              fontSize: '11px', color: '#4a2216',
              backgroundColor: searchFocused ? '#f6f2ed' : 'rgba(242,235,227,0.5)',
              border: `1px solid ${searchFocused ? '#7f1d1d' : '#998b7e'}`,
              borderRadius: '4px',
              outline: 'none',
              transition: 'border-color 0.15s, background-color 0.15s',
            }}
          />
        </div>

        <div className="flex items-center justify-between" style={{ marginTop: '8px' }}>
          <span className="text-xs" style={{ ...mono, color: '#998b7e', fontSize: '10px' }}>{countLabel}</span>
          <span className="text-xs" style={{ ...mono, color: '#998b7e', fontSize: '10px' }}>drag onto a semester</span>
        </div>
        {(note || (browsing && browseHint)) && (
          <p className="text-xs" style={{ ...mono, color: '#756859', fontSize: '10px', lineHeight: '1.5', marginTop: '6px' }}>
            {note ?? browseHint}
          </p>
        )}
      </div>

      {/* Course list */}
      <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', paddingBottom: '32px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {available.length === 0 ? (
          <p className="text-xs" style={{ ...mono, color: '#756859', lineHeight: '1.6', padding: '4px 0' }}>
            {emptyMessage}
          </p>
        ) : available.map(course => (
          <CatalogCourseCard
            key={course.code}
            course={course}
            isPlanned={false}
            isTransfer={transferCodes?.has(course.code)}
            onDragStart={onDragStart}
            onDragEnd={onDragEnd}
            onHighlight={onHighlight}
            onSetTransfer={onSetTransfer && (on => onSetTransfer(course, on))}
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
                  <CatalogCourseCard
                    key={course.code}
                    course={course}
                    isPlanned={true}
                    onDragStart={onDragStart}
                    onDragEnd={onDragEnd}
                    onHighlight={onHighlight}
                    onSetTransfer={onSetTransfer && (on => onSetTransfer(course, on))}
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
