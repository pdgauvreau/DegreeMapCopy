import { useEffect, useState } from 'react'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

const MIN_QUERY = 2

/* Choose a course for an open slot ("Gen Ed (DV)", "CS Elective"). Lists the
   courses that qualify, filtered as you type. When the slot has no list (a free
   elective, or an elective list not in DegreeMap yet), typing searches the
   whole catalog instead. */
export default function SlotPickerModal({ slot, semesterLabel, loadOptions, onSearch, onPick, onClose }) {
  const [options, setOptions] = useState(null)       // { description, courses } once loaded
  const [loadError, setLoadError] = useState(null)
  const [query, setQuery] = useState('')
  const [searchResults, setSearchResults] = useState({ query: '', courses: [] })

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  useEffect(() => {
    let live = true
    loadOptions(slot.id)
      .then(result => { if (live) setOptions(result) })
      .catch(err => { if (live) setLoadError(err.message ?? 'Could not load courses for this slot.') })
    return () => { live = false }
  }, [slot.id, loadOptions])

  const hasList = options?.courses.length > 0
  const trimmed = query.trim()

  // No list: search the catalog as the student types
  useEffect(() => {
    if (!options || hasList || trimmed.length < MIN_QUERY) return
    const timer = setTimeout(() => {
      onSearch(trimmed)
        .then(courses => setSearchResults({ query: trimmed, courses }))
        .catch(() => setSearchResults({ query: trimmed, courses: [] }))
    }, 250)
    return () => clearTimeout(timer)
  }, [options, hasList, trimmed, onSearch])

  const needle = trimmed.toLowerCase()
  const shown = !options ? []
    : hasList
      ? options.courses.filter(c => !needle || c.code.toLowerCase().includes(needle) || c.name?.toLowerCase().includes(needle))
      : trimmed.length >= MIN_QUERY && searchResults.query === trimmed ? searchResults.courses : []

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0, backgroundColor: 'rgba(58, 34, 21, 0.45)', zIndex: 1050,
        display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px',
      }}
    >
      <div
        role="dialog"
        aria-labelledby="slot-picker-title"
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3', borderRadius: '6px', width: '100%', maxWidth: '480px',
          maxHeight: 'min(640px, 100%)', display: 'flex', flexDirection: 'column',
          boxShadow: '0 16px 48px rgba(58,34,21,0.22)', overflow: 'hidden',
        }}
      >
        <div style={{ padding: '20px 24px 14px', borderBottom: '1px solid #e0d6cc' }}>
          <p className="uppercase" style={{ ...mono, fontSize: '10px', letterSpacing: '0.16em', color: '#998b7e' }}>
            {semesterLabel} · {slot.credits} cr
          </p>
          <h2 id="slot-picker-title" className="font-bold" style={{ color: '#3d2215', fontSize: '16px', lineHeight: '1.35', marginTop: '2px' }}>
            {slot.label}
          </h2>
          <p className="text-xs" style={{ ...mono, color: '#756859', lineHeight: '1.6', marginTop: '6px' }}>
            {loadError ?? options?.description ?? 'Loading courses...'}
          </p>
          <input
            type="text"
            autoFocus
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder={hasList ? 'Filter these courses...' : 'Search the catalog: code, name, or keyword...'}
            style={{
              ...mono, width: '100%', height: '32px', marginTop: '12px', padding: '0 10px',
              fontSize: '11px', color: '#4a2216', backgroundColor: '#f6f2ed',
              border: '1px solid #998b7e', borderRadius: '4px', outline: 'none',
            }}
          />
        </div>

        <div style={{ flex: 1, minHeight: 0, overflowY: 'auto', padding: '12px 24px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
          {options && shown.length === 0 && (
            <p className="text-xs" style={{ ...mono, color: '#998b7e', lineHeight: '1.6' }}>
              {hasList ? 'No matching courses.'
                : trimmed.length < MIN_QUERY ? 'Type at least two characters to search.'
                : searchResults.query === trimmed ? 'No courses found.' : 'Searching...'}
            </p>
          )}
          {shown.map(course => (
            <button
              key={course.id}
              onClick={() => onPick(course)}
              style={{
                textAlign: 'left', padding: '9px 12px', cursor: 'pointer',
                backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '5px',
                display: 'flex', justifyContent: 'space-between', gap: '10px', alignItems: 'baseline',
              }}
              onMouseEnter={e => { e.currentTarget.style.borderColor = '#7f1d1d' }}
              onMouseLeave={e => { e.currentTarget.style.borderColor = '#bfb2a5' }}
            >
              <span style={{ minWidth: 0 }}>
                <span className="uppercase" style={{ ...mono, fontSize: '11px', fontWeight: 700, color: '#4a2216', letterSpacing: '0.06em' }}>
                  {course.code}
                </span>
                {course.name && course.name !== course.code && (
                  <span className="text-xs" style={{ display: 'block', color: '#5a3a2a', lineHeight: '1.4' }}>{course.name}</span>
                )}
              </span>
              <span style={{ ...mono, fontSize: '10px', color: '#756859', flexShrink: 0 }}>{course.credits}cr</span>
            </button>
          ))}
        </div>

        <div style={{ padding: '12px 24px 18px', borderTop: '1px solid #e0d6cc', display: 'flex', justifyContent: 'flex-end' }}>
          <Button3D onClick={onClose} style={{ fontSize: '10px', letterSpacing: '0.14em' }}>Cancel</Button3D>
        </div>
      </div>
    </div>
  )
}
