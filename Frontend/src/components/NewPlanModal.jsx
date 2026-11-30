import { useState, useEffect } from 'react'
import { mono } from '../constants/theme'
import { getPlanTemplates } from '../api/index'

// Goal degree timelines, as a count of fall/spring semesters
const TIMELINES = [
  { semesters: 6,  label: '3 years' },
  { semesters: 7,  label: '3.5 years' },
  { semesters: 8,  label: '4 years' },
  { semesters: 9,  label: '4.5 years' },
  { semesters: 10, label: '5 years' },
]

// The form widens rather than lengthens: each step opens a column to the right.
const COLUMN_WIDTH = { plan: 400, timeline: 300, track: 380 }

const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)'
const GROW_MS  = 460

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

const chevron = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' stroke='%23756859' stroke-width='1.5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E")`

/* A column that opens by growing its width while its contents slide in from
   the right. Collapsed columns stay mounted (at zero width) so closing can
   animate too; `inert` keeps them out of the tab order meanwhile.          */
function Column({ open, width, divider, still, children }) {
  return (
    <div
      inert={!open}
      aria-hidden={!open}
      style={{
        width: open ? width : 0,
        flexShrink: 0,
        overflow: 'hidden',
        transition: still ? 'none' : `width ${GROW_MS}ms ${EASE_OUT}`,
      }}
    >
      <div style={{
        width,
        boxSizing: 'border-box',
        height: '100%',
        padding: '24px 28px',
        borderLeft: divider ? '1px solid #d3c8bd' : 'none',
        display: 'flex', flexDirection: 'column', gap: '20px',
        opacity: open ? 1 : 0,
        transform: open ? 'translateX(0)' : 'translateX(24px)',
        transition: still ? 'none' : open
          ? `opacity 320ms ease ${GROW_MS * 0.35}ms, transform ${GROW_MS}ms ${EASE_OUT} ${GROW_MS * 0.2}ms`
          : 'opacity 160ms ease, transform 200ms ease',
      }}>
        {children}
      </div>
    </div>
  )
}

/* Collapses to nothing vertically -- for a row that comes and goes inside an
   already-open column (the pre-made toggle when the timeline changes).     */
function Collapse({ open, still, children }) {
  return (
    <div
      inert={!open}
      aria-hidden={!open}
      style={{
        display: 'grid',
        gridTemplateRows: open ? '1fr' : '0fr',
        opacity: open ? 1 : 0,
        marginTop: open ? 0 : '-20px',   // cancels the column gap while closed
        transition: still ? 'none' : `grid-template-rows 320ms ${EASE_OUT}, opacity 240ms ease, margin-top 320ms ${EASE_OUT}`,
      }}
    >
      <div style={{ overflow: 'hidden', minHeight: 0 }}>{children}</div>
    </div>
  )
}

export default function NewPlanModal({ programs, onConfirm, onClose }) {
  const [title,    setTitle]    = useState('')
  const [majorId,  setMajorId]  = useState('')
  const [minorId,  setMinorId]  = useState('')
  const [semesterCount, setSemesterCount] = useState('')   // '' = decide later
  const [startTerm,     setStartTerm]     = useState('fall')
  const [startYear,     setStartYear]     = useState(() => new Date().getFullYear())
  const [usePremade,    setUsePremade]    = useState(false)
  const [templateId,    setTemplateId]    = useState(null)
  const [templates,     setTemplates]     = useState([])
  const [submitting, setSubmitting] = useState(false)
  const [error,    setError]    = useState(null)
  const [still] = useState(prefersReducedMotion)

  const majors = programs.filter(p => p.type === 'major')
  const minors = programs.filter(p => p.type === 'minor')

  useEffect(() => {
    getPlanTemplates().then(setTemplates).catch(() => setTemplates([]))
  }, [])

  // Pre-made plans that fit the chosen major, by timeline
  const major = majors.find(p => String(p.id) === majorId)
  const tracksFor = semesters => templates.filter(t =>
    major && t.program === major.name &&
    t.semester_count === semesters
  )
  const tracks = tracksFor(Number(semesterCount))
  const premadeOn = usePremade && tracks.length > 0
  const selectedTrack = premadeOn ? tracks.find(t => t.id === templateId) : null

  const timelineOpen = Boolean(semesterCount)
  const trackOpen    = timelineOpen && premadeOn

  // Close on Escape
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const handleSubmit = async () => {
    if (!title.trim())  { setError('Please enter a plan title.'); return }
    if (!majorId)        { setError('Please select a major.'); return }
    const year = Number(startYear)
    if (semesterCount && !(year >= 2000 && year <= 2100)) { setError('Please enter a valid starting year.'); return }
    if (premadeOn && !selectedTrack) { setError('Please choose a track.'); return }
    setError(null)
    setSubmitting(true)
    const selectedPrograms = [Number(majorId), ...(minorId ? [Number(minorId)] : [])]
    const timeline = semesterCount ? {
      semesterCount: Number(semesterCount),
      startTerm,
      startYear: year,
      templateId: selectedTrack?.id,
    } : {}
    try {
      await onConfirm(title.trim(), selectedPrograms, timeline)
      onClose()
    } catch (err) {
      setError(err.message ?? 'Failed to create plan.')
    } finally {
      setSubmitting(false)
    }
  }

  // ── shared input style ───────────────────────────────────────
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

  const selectStyle = {
    ...inputStyle, cursor: 'pointer', appearance: 'none',
    backgroundImage: chevron,
    backgroundRepeat: 'no-repeat', backgroundPosition: 'right 12px center',
    paddingRight: '32px',
  }

  const focusOn  = e => e.target.style.borderColor = '#7f1d1d'
  const focusOff = e => e.target.style.borderColor = '#bfb2a5'

  const optionalTag = (
    <span style={{ ...mono, fontSize: '9px', color: '#998b7e', fontWeight: 400, textTransform: 'none', letterSpacing: 0 }}>(optional)</span>
  )

  const sectionTitle = {
    ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.2em',
    color: '#7f1d1d', fontWeight: 700,
  }

  const hintStyle = { ...mono, fontSize: '10px', color: '#756859', lineHeight: 1.5, marginTop: '7px' }

  // Two-way segmented choice: build my own / use a pre-made plan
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
    /* Backdrop */
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0,
        backgroundColor: 'rgba(60,35,25,0.45)',
        zIndex: 200,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
      }}
    >
      {/* Panel -- sized by its columns, so it widens as they open */}
      <div
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3',
          borderRadius: '8px',
          maxWidth: '96vw',
          maxHeight: '92vh',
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
        }}>
          <div>
            <p style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.2em', color: '#756859', marginBottom: '4px' }}>
              New Degree Plan
            </p>
            <h2 style={{ fontSize: '17px', fontWeight: 700, color: '#4a2216', letterSpacing: '0.02em' }}>
              Create a Plan
            </h2>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'none', border: 'none', cursor: 'pointer',
              color: '#998b7e', padding: '4px', lineHeight: 1,
              transition: 'color 0.15s',
            }}
            onMouseEnter={e => e.currentTarget.style.color = '#7f1d1d'}
            onMouseLeave={e => e.currentTarget.style.color = '#998b7e'}
          >
            <svg width="14" height="14" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <line x1="1" y1="1" x2="9" y2="9" /><line x1="9" y1="1" x2="1" y2="9" />
            </svg>
          </button>
        </div>

        {/* Body -- one column per step */}
        <div style={{ display: 'flex', alignItems: 'stretch', overflow: 'auto' }}>

          {/* ── Step 1: the plan ───────────────────────────────── */}
          <Column open width={COLUMN_WIDTH.plan} still={still}>
            {/* Plan Title */}
            <div>
              <label style={labelStyle}>Plan Title</label>
              <input
                type="text"
                placeholder="e.g. 4-Year CS Plan"
                value={title}
                onChange={e => setTitle(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter') handleSubmit() }}
                style={inputStyle}
                onFocus={focusOn}
                onBlur={focusOff}
                autoFocus
              />
            </div>

            {/* Major */}
            <div>
              <label style={labelStyle}>Major <span style={{ color: '#7f1d1d' }}>*</span></label>
              <select
                value={majorId}
                onChange={e => setMajorId(e.target.value)}
                style={selectStyle}
                onFocus={focusOn}
                onBlur={focusOff}
              >
                <option value="">— Select a major —</option>
                {majors.map(p => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </div>

            {/* Minor (optional) */}
            {minors.length > 0 && (
              <div>
                <label style={labelStyle}>Minor {optionalTag}</label>
                <select
                  value={minorId}
                  onChange={e => setMinorId(e.target.value)}
                  style={selectStyle}
                  onFocus={focusOn}
                  onBlur={focusOff}
                >
                  <option value="">— None —</option>
                  {minors.map(p => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
            )}

            {/* Goal timeline -- opens the next column */}
            <div>
              <label style={labelStyle}>Goal Timeline {optionalTag}</label>
              <select
                value={semesterCount}
                onChange={e => setSemesterCount(e.target.value)}
                style={selectStyle}
                onFocus={focusOn}
                onBlur={focusOff}
              >
                <option value="">— Decide later (empty plan) —</option>
                {TIMELINES.map(t => (
                  <option key={t.semesters} value={t.semesters}>
                    {t.label} · {t.semesters} semesters{tracksFor(t.semesters).length > 0 ? ' · pre-made' : ''}
                  </option>
                ))}
              </select>
            </div>
          </Column>

          {/* ── Step 2: the timeline ───────────────────────────── */}
          <Column open={timelineOpen} width={COLUMN_WIDTH.timeline} divider still={still}>
            <p style={sectionTitle}>Degree Timeline</p>

            {/* Starting semester */}
            <div>
              <label style={labelStyle}>Starting Semester</label>
              <div style={{ display: 'flex', gap: '10px' }}>
                <select
                  value={startTerm}
                  onChange={e => setStartTerm(e.target.value)}
                  style={{ ...selectStyle, flex: 1 }}
                  onFocus={focusOn}
                  onBlur={focusOff}
                >
                  <option value="fall">Fall</option>
                  <option value="spring">Spring</option>
                </select>
                <input
                  type="number"
                  value={startYear}
                  onChange={e => setStartYear(e.target.value)}
                  style={{ ...inputStyle, flex: 1 }}
                  onFocus={focusOn}
                  onBlur={focusOff}
                />
              </div>
            </div>

            {/* Pre-made plan -- only offered when this timeline has one */}
            <Collapse open={tracks.length > 0} still={still}>
              <label style={labelStyle}>Pre-made Plan</label>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button type="button" onClick={() => setUsePremade(false)} style={segment(!premadeOn)}>
                  Build my own
                </button>
                <button type="button" onClick={() => setUsePremade(true)} style={segment(premadeOn)}>
                  Use pre-made
                </button>
              </div>
            </Collapse>

            {semesterCount && !premadeOn && (
              <p style={{ ...hintStyle, marginTop: 0 }}>
                You'll start with {semesterCount} empty semesters to fill in.
              </p>
            )}
          </Column>

          {/* ── Step 3: the track ──────────────────────────────── */}
          <Column open={trackOpen} width={COLUMN_WIDTH.track} divider still={still}>
            <div>
              <label style={labelStyle}>Which track? <span style={{ color: '#7f1d1d' }}>*</span></label>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {tracks.map((t, i) => {
                  const active = t.id === templateId
                  return (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => setTemplateId(t.id)}
                      style={{
                        textAlign: 'left', padding: '11px 13px', cursor: 'pointer',
                        backgroundColor: active ? '#fbf3ee' : '#f8f4f0',
                        border: `1px solid ${active ? '#7f1d1d' : '#bfb2a5'}`,
                        borderRadius: '5px',
                        boxShadow: active ? 'inset 3px 0 0 #7f1d1d' : 'inset 0 0 0 #7f1d1d',
                        opacity: trackOpen ? 1 : 0,
                        transform: trackOpen ? 'translateY(0)' : 'translateY(8px)',
                        transition: still ? 'none' :
                          `border-color 0.2s, background-color 0.2s, box-shadow 0.2s, ` +
                          `opacity 300ms ease ${trackOpen ? GROW_MS * 0.4 + i * 70 : 0}ms, ` +
                          `transform ${GROW_MS}ms ${EASE_OUT} ${trackOpen ? GROW_MS * 0.3 + i * 70 : 0}ms`,
                      }}
                    >
                      <p style={{ fontSize: '13px', fontWeight: 700, color: '#4a2216', marginBottom: '3px' }}>{t.name}</p>
                      <p style={{ fontSize: '11px', color: '#7a6a5e', lineHeight: 1.45, marginBottom: '5px' }}>{t.description}</p>
                      <p style={{ ...mono, fontSize: '9px', textTransform: 'uppercase', letterSpacing: '0.1em', color: '#756859' }}>
                        {t.course_count} courses placed · {t.open_slot_count} open slots{t.total_credits ? ` · ${t.total_credits} cr` : ''}
                      </p>
                    </button>
                  )
                })}
              </div>
              <p style={hintStyle}>
                Where the plan offers a choice, the first option is placed — swap it anytime. Electives and gen-ed slots are left for you to fill.
                {selectedTrack && ` From ${selectedTrack.source}.`}
              </p>
            </div>
          </Column>
        </div>

        {/* Footer */}
        <div style={{
          padding: '16px 28px 24px',
          borderTop: '1px solid #d3c8bd',
          display: 'flex', gap: '10px', alignItems: 'center', justifyContent: 'flex-end',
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
            onClick={handleSubmit}
            disabled={submitting}
            style={{
              ...mono, padding: '10px 24px', fontSize: '11px',
              textTransform: 'uppercase', letterSpacing: '0.14em',
              backgroundColor: submitting ? '#756859' : '#7f1d1d',
              border: 'none', borderRadius: '5px',
              color: '#f2ebe3', cursor: submitting ? 'not-allowed' : 'pointer',
              transition: 'background-color 0.15s',
            }}
            onMouseEnter={e => { if (!submitting) e.currentTarget.style.backgroundColor = '#4a2216' }}
            onMouseLeave={e => { if (!submitting) e.currentTarget.style.backgroundColor = '#7f1d1d' }}
          >
            {submitting ? 'Creating…' : 'Create Plan →'}
          </button>
        </div>
      </div>
    </div>
  )
}
