import { useState, useEffect, useRef } from 'react'
import { mono } from '../constants/theme'

/* "+ Add course" inside a semester. Two ways in, picked like the new-plan
   form's "Build my own / Use pre-made" choice:

     Offered courses   search the catalog and pick one (click, then Add --
                       or double-click / Enter to add it straight away)
     Custom class      describe a class the catalog doesn't have          */

const SEARCH_DELAY = 250   // ms after the last keystroke before searching
const MIN_QUERY    = 2

const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)'

export default function AddCourseModal({ semesterLabel, onSearch, plannedCodes, onAddExisting, onAddCustom, onClose }) {
  const [mode, setMode] = useState('offered')   // 'offered' | 'custom'
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  // ── Offered courses ──────────────────────────────────────────
  const [query, setQuery]       = useState('')
  const [results, setResults]   = useState([])
  const [searching, setSearching] = useState(false)
  const [selectedId, setSelectedId] = useState(null)
  const requestRef = useRef(0)
  const listRef = useRef(null)
  // Read at search time only: the page hands over a fresh Set every render,
  // which mustn't re-run the search
  const plannedRef = useRef(plannedCodes)
  useEffect(() => { plannedRef.current = plannedCodes }, [plannedCodes])

  const trimmed = query.trim()
  useEffect(() => {
    if (trimmed.length < MIN_QUERY) return
    const requestId = ++requestRef.current
    const timer = setTimeout(async () => {
      setSearching(true)
      try {
        const found = await onSearch(trimmed)
        if (requestId !== requestRef.current) return
        setResults(found)
        setSelectedId(found.find(c => !plannedRef.current.has(c.code))?.id ?? null)
      } catch (err) {
        if (requestId === requestRef.current) setError(err.message ?? 'Search failed.')
      } finally {
        if (requestId === requestRef.current) setSearching(false)
      }
    }, SEARCH_DELAY)
    return () => clearTimeout(timer)
  }, [trimmed, onSearch])

  const shown = trimmed.length >= MIN_QUERY ? results : []
  const selected = shown.find(c => c.id === selectedId) ?? null
  // Courses already in the plan can be chosen too: adding one offers to move it here
  const selectable = shown

  // Keep the keyboard selection in view
  useEffect(() => {
    listRef.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' })
  }, [selectedId])

  const moveSelection = step => {
    if (!selectable.length) return
    const at = selectable.findIndex(c => c.id === selectedId)
    const next = selectable[(at + step + selectable.length) % selectable.length]
    setSelectedId(next.id)
  }

  // ── Custom class ─────────────────────────────────────────────
  const [custom, setCustom] = useState({ department: '', courseNumber: '', name: '', credits: '', description: '' })
  const setField = field => e => setCustom(c => ({ ...c, [field]: e.target.value }))

  // Close on Escape
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const addExisting = async course => {
    if (!course || submitting) return
    setError(null)
    setSubmitting(true)
    try {
      await onAddExisting(course)
      onClose()
    } catch (err) {
      setError(err.message ?? 'Failed to add class.')
      setSubmitting(false)
    }
  }

  const addCustom = async () => {
    const dept = custom.department.trim().toUpperCase()
    const num  = Number(custom.courseNumber)
    const cr   = Number(custom.credits)
    if (!dept)                            { setError('Please enter a department code.'); return }
    if (!custom.courseNumber || num <= 0) { setError('Please enter a valid course number.'); return }
    if (!custom.name.trim())              { setError('Please enter a course name.'); return }
    if (!custom.credits || cr <= 0)       { setError('Please enter a valid credit count.'); return }

    setError(null)
    setSubmitting(true)
    try {
      await onAddCustom({
        department:    dept,
        course_number: num,
        name:          custom.name.trim(),
        credits:       cr,
        description:   custom.description.trim(),
      })
      onClose()
    } catch (err) {
      setError(err.message ?? 'Failed to create class.')
      setSubmitting(false)
    }
  }

  const switchMode = next => { setMode(next); setError(null) }
  const submit = mode === 'offered' ? () => addExisting(selected) : addCustom
  const canSubmit = !submitting && (mode === 'custom' || !!selected)

  // ── shared styles ────────────────────────────────────────────
  const inputStyle = {
    ...mono,
    width: '100%',
    padding: '10px 12px',
    fontSize: '12px',
    color: '#4a2216',
    backgroundColor: '#f8f4f0',
    border: '1px solid #bfb2a5',
    borderRadius: '5px',
    outline: 'none',
    boxSizing: 'border-box',
    transition: 'border-color 0.15s',
  }

  const labelStyle = {
    ...mono,
    fontSize: '10px',
    fontWeight: 700,
    textTransform: 'uppercase',
    letterSpacing: '0.16em',
    color: '#756859',
    display: 'block',
    marginBottom: '7px',
  }

  const hintStyle = { ...mono, fontSize: '10px', color: '#756859', lineHeight: 1.5 }

  const focusHandlers = {
    onFocus: e => { e.target.style.borderColor = '#7f1d1d' },
    onBlur:  e => { e.target.style.borderColor = '#bfb2a5' },
  }

  // Two-way segmented choice, same as the new-plan form's pre-made toggle
  const segment = active => ({
    ...mono, flex: 1, padding: '9px 8px', fontSize: '10px',
    textTransform: 'uppercase', letterSpacing: '0.1em',
    border: `1px solid ${active ? '#7f1d1d' : '#bfb2a5'}`,
    borderRadius: '5px',
    backgroundColor: active ? '#7f1d1d' : '#f8f4f0',
    color: active ? '#f2ebe3' : '#4a2216',
    cursor: 'pointer',
    transition: 'background-color 0.2s, border-color 0.2s, color 0.2s',
  })

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0,
        backgroundColor: 'rgba(60,35,25,0.45)',
        zIndex: 200,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Add a class to ${semesterLabel}`}
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3',
          borderRadius: '8px',
          width: '500px',
          maxWidth: '92vw',
          height: 'min(620px, 90vh)',
          boxShadow: '0 24px 64px rgba(40,20,10,0.22)',
          overflow: 'hidden',
          display: 'flex', flexDirection: 'column',
        }}
      >
        {/* Header */}
        <div style={{
          padding: '24px 28px 20px',
          borderBottom: '1px solid #d3c8bd',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          flexShrink: 0,
        }}>
          <div>
            <p style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.2em', color: '#756859', marginBottom: '4px' }}>
              {semesterLabel}
            </p>
            <h2 style={{ fontSize: '17px', fontWeight: 700, color: '#4a2216', letterSpacing: '0.02em' }}>
              Add a Class
            </h2>
          </div>
          <button
            onClick={onClose}
            aria-label="Close"
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#998b7e', padding: '4px', lineHeight: 1, transition: 'color 0.15s' }}
            onMouseEnter={e => e.currentTarget.style.color = '#7f1d1d'}
            onMouseLeave={e => e.currentTarget.style.color = '#998b7e'}
          >
            <svg width="14" height="14" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <line x1="1" y1="1" x2="9" y2="9" /><line x1="9" y1="1" x2="1" y2="9" />
            </svg>
          </button>
        </div>

        {/* Offered course or custom class */}
        <div style={{ padding: '20px 28px 0', flexShrink: 0 }}>
          <div role="tablist" style={{ display: 'flex', gap: '8px' }}>
            <button type="button" role="tab" aria-selected={mode === 'offered'} onClick={() => switchMode('offered')} style={segment(mode === 'offered')}>
              Offered courses
            </button>
            <button type="button" role="tab" aria-selected={mode === 'custom'} onClick={() => switchMode('custom')} style={segment(mode === 'custom')}>
              Custom class
            </button>
          </div>
        </div>

        {/* Body -- the two modes swap in place */}
        <div key={mode} className="add-course-body" style={{
          flex: 1, minHeight: 0, padding: '20px 28px',
          display: 'flex', flexDirection: 'column', gap: '14px',
          animation: `addCourseBodyIn 0.32s ${EASE_OUT} both`,
        }}>
          {mode === 'offered' ? <>
            <div style={{ position: 'relative', flexShrink: 0 }}>
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"
                style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: '#998b7e' }}>
                <circle cx="5" cy="5" r="3.5" stroke="currentColor" strokeWidth="1.2" />
                <line x1="7.8" y1="7.8" x2="10.5" y2="10.5" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" />
              </svg>
              <input
                type="search"
                aria-label="Search courses"
                placeholder="Search by code or name, e.g. CS 3500 or algorithms"
                value={query}
                onChange={e => setQuery(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'ArrowDown') { e.preventDefault(); moveSelection(1) }
                  if (e.key === 'ArrowUp')   { e.preventDefault(); moveSelection(-1) }
                  if (e.key === 'Enter')     { e.preventDefault(); addExisting(selected) }
                }}
                style={{ ...inputStyle, paddingLeft: '32px' }}
                {...focusHandlers}
                autoFocus
              />
            </div>

            <div ref={listRef} role="listbox" aria-label="Matching courses" style={{
              flex: 1, minHeight: 0, overflowY: 'auto',
              display: 'flex', flexDirection: 'column', gap: '8px',
              margin: '0 -6px', padding: '2px 6px',
            }}>
              {trimmed.length < MIN_QUERY ? (
                <p style={hintStyle}>Type at least {MIN_QUERY} characters to search the course catalog.</p>
              ) : searching && !shown.length ? (
                <p style={hintStyle}>Searching…</p>
              ) : !shown.length ? (
                <p style={hintStyle}>
                  No courses match “{trimmed}”.{' '}
                  <button type="button" onClick={() => switchMode('custom')}
                    style={{ ...hintStyle, color: '#7f1d1d', textDecoration: 'underline', background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}>
                    Add it as a custom class
                  </button>
                </p>
              ) : shown.map((c, i) => (
                <ResultCard
                  key={c.id}
                  course={c}
                  index={i}
                  active={c.id === selectedId}
                  inPlan={plannedCodes.has(c.code)}
                  onSelect={() => setSelectedId(c.id)}
                  onAdd={() => addExisting(c)}
                />
              ))}
            </div>
          </> : <>
            {/* Department + Number side by side */}
            <div style={{ display: 'flex', gap: '12px' }}>
              <div style={{ flex: '0 0 110px' }}>
                <label style={labelStyle}>Dept.</label>
                <input type="text" placeholder="e.g. CS" value={custom.department} maxLength={10}
                  onChange={setField('department')} style={{ ...inputStyle, textTransform: 'uppercase' }} {...focusHandlers} autoFocus />
              </div>
              <div style={{ flex: 1 }}>
                <label style={labelStyle}>Course Number</label>
                <input type="number" placeholder="e.g. 4991" value={custom.courseNumber}
                  onChange={setField('courseNumber')} style={inputStyle} {...focusHandlers} />
              </div>
            </div>

            <div>
              <label style={labelStyle}>Class Name</label>
              <input type="text" placeholder="e.g. Independent Study" value={custom.name}
                onChange={setField('name')} style={inputStyle} {...focusHandlers} />
            </div>

            <div style={{ width: '140px' }}>
              <label style={labelStyle}>Credits</label>
              <input type="number" step="0.5" placeholder="e.g. 3" value={custom.credits}
                onChange={setField('credits')} style={inputStyle} {...focusHandlers} />
            </div>

            <div>
              <label style={labelStyle}>
                Description <span style={{ ...mono, fontSize: '9px', color: '#998b7e', fontWeight: 400, textTransform: 'none', letterSpacing: 0 }}>(optional)</span>
              </label>
              <textarea placeholder="What's this class about?" value={custom.description}
                onChange={setField('description')} rows={3} style={{ ...inputStyle, resize: 'vertical' }} {...focusHandlers} />
            </div>
          </>}
        </div>

        {/* Footer */}
        <div style={{
          padding: '16px 28px 24px',
          borderTop: '1px solid #d3c8bd',
          display: 'flex', gap: '10px', alignItems: 'center', justifyContent: 'flex-end',
          flexShrink: 0,
        }}>
          {error && (
            <p style={{ ...mono, fontSize: '11px', color: '#7f1d1d', marginRight: 'auto' }}>{error}</p>
          )}
          <button
            onClick={onClose}
            disabled={submitting}
            style={{
              ...mono, padding: '10px 20px', fontSize: '11px',
              textTransform: 'uppercase', letterSpacing: '0.14em',
              backgroundColor: 'transparent',
              border: '1px solid #bfb2a5', borderRadius: '5px',
              color: '#756859', cursor: 'pointer',
              transition: 'border-color 0.15s, color 0.15s',
            }}
            onMouseEnter={e => { e.currentTarget.style.borderColor = '#756859'; e.currentTarget.style.color = '#4a2216' }}
            onMouseLeave={e => { e.currentTarget.style.borderColor = '#bfb2a5'; e.currentTarget.style.color = '#756859' }}
          >
            Cancel
          </button>
          <button
            onClick={submit}
            disabled={!canSubmit}
            style={{
              ...mono, padding: '10px 24px', fontSize: '11px',
              textTransform: 'uppercase', letterSpacing: '0.14em',
              backgroundColor: canSubmit ? '#7f1d1d' : '#998b7e',
              border: 'none', borderRadius: '5px',
              color: '#f2ebe3', cursor: canSubmit ? 'pointer' : 'not-allowed',
              transition: 'background-color 0.15s',
              whiteSpace: 'nowrap',
            }}
            onMouseEnter={e => { if (canSubmit) e.currentTarget.style.backgroundColor = '#4a2216' }}
            onMouseLeave={e => { e.currentTarget.style.backgroundColor = canSubmit ? '#7f1d1d' : '#998b7e' }}
          >
            {submitting ? 'Adding…'
              : mode === 'custom' ? 'Add Class →'
              : selected ? `Add ${selected.code} →`
              : 'Choose a course'}
          </button>
        </div>
      </div>
    </div>
  )
}

// ── One search result, styled like the new-plan form's track cards ──────────
function ResultCard({ course, index, active, inPlan, onSelect, onAdd }) {
  const [hovered, setHovered] = useState(false)
  return (
    <button
      type="button"
      role="option"
      aria-selected={active}
      onClick={onSelect}
      onDoubleClick={onAdd}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      title={inPlan ? 'In your plan — add to move it here' : 'Double-click to add'}
      style={{
        textAlign: 'left', padding: '11px 13px', flexShrink: 0,
        cursor: 'pointer',
        backgroundColor: active ? '#fbf3ee' : '#f8f4f0',
        border: `1px solid ${active ? '#7f1d1d' : hovered ? '#998b7e' : '#bfb2a5'}`,
        borderRadius: '5px',
        boxShadow: active ? 'inset 3px 0 0 #7f1d1d' : 'inset 0 0 0 #7f1d1d',
        opacity: inPlan ? 0.55 : 1,
        animation: `addCourseResultIn 0.3s ${EASE_OUT} ${Math.min(index, 8) * 35}ms both`,
        transition: 'border-color 0.2s, background-color 0.2s, box-shadow 0.2s',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'baseline', gap: '10px', marginBottom: '3px' }}>
        <span style={{ ...mono, fontSize: '12px', fontWeight: 700, color: '#7f1d1d', whiteSpace: 'nowrap' }}>{course.code}</span>
        {/* Many catalog entries use the code as their name -- don't say it twice */}
        <span style={{ fontSize: '13px', fontWeight: 700, color: '#4a2216', flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {course.name !== course.code && course.name}
        </span>
        <span style={{ ...mono, fontSize: '10px', color: '#756859', whiteSpace: 'nowrap' }}>{course.credits} cr</span>
      </div>
      {course.desc && (
        <p style={{
          fontSize: '11px', color: '#7a6a5e', lineHeight: 1.45, marginBottom: '5px',
          display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden',
        }}>
          {course.desc}
        </p>
      )}
      <p style={{ ...mono, fontSize: '9px', textTransform: 'uppercase', letterSpacing: '0.1em', color: inPlan ? '#7f1d1d' : '#756859' }}>
        {inPlan ? 'In your plan — adding moves it here'
          : course.satisfies?.length ? `Counts toward ${course.satisfies.join(' · ')}`
          : 'Not part of a listed requirement'}
      </p>
    </button>
  )
}
