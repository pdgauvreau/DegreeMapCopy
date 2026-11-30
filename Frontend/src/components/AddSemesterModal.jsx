import { useState, useEffect } from 'react'
import { mono } from '../constants/theme'
import { kindInfo } from '../constants/semesterKinds'
import SemesterKindPicker from './SemesterKindPicker'

const TERMS = [
  { value: 'fall',   label: 'Fall'   },
  { value: 'spring', label: 'Spring' },
  { value: 'summer', label: 'Summer' },
]

const CURRENT_YEAR = new Date().getFullYear()
const YEARS = Array.from({ length: 10 }, (_, i) => CURRENT_YEAR - 1 + i)

export default function AddSemesterModal({ onConfirm, onClose }) {
  const [term,       setTerm]       = useState('fall')
  const [year,       setYear]       = useState(String(CURRENT_YEAR))
  const [kind,       setKind]       = useState('regular')
  const [note,       setNote]       = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error,      setError]      = useState(null)

  // Close on Escape
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const handleSubmit = async () => {
    setError(null)
    setSubmitting(true)
    try {
      await onConfirm(term, Number(year), kind, note.trim())
      onClose()
    } catch (err) {
      setError(err.message ?? 'Failed to add semester.')
    } finally {
      setSubmitting(false)
    }
  }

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
    cursor: 'pointer',
    appearance: 'none',
    backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6' viewBox='0 0 10 6'%3E%3Cpath d='M1 1l4 4 4-4' stroke='%23756859' stroke-width='1.5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E")`,
    backgroundRepeat: 'no-repeat',
    backgroundPosition: 'right 12px center',
    paddingRight: '32px',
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

  const previewLabel = `${TERMS.find(t => t.value === term)?.label ?? ''} ${year}` +
    (kind === 'regular' ? '' : ` · ${kindInfo(kind).label}`)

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
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3',
          borderRadius: '8px',
          width: '400px',
          maxWidth: '92vw',
          boxShadow: '0 24px 64px rgba(40,20,10,0.22)',
          overflow: 'hidden',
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
              Plan Editor
            </p>
            <h2 style={{ fontSize: '17px', fontWeight: 700, color: '#4a2216', letterSpacing: '0.02em' }}>
              Add Semester
            </h2>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#998b7e', padding: '4px', lineHeight: 1, transition: 'color 0.15s' }}
            onMouseEnter={e => e.currentTarget.style.color = '#7f1d1d'}
            onMouseLeave={e => e.currentTarget.style.color = '#998b7e'}
          >
            <svg width="14" height="14" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <line x1="1" y1="1" x2="9" y2="9" /><line x1="9" y1="1" x2="1" y2="9" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div style={{ padding: '24px 28px', display: 'flex', flexDirection: 'column', gap: '18px' }}>

          {/* Term + Year side by side */}
          <div style={{ display: 'flex', gap: '12px' }}>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Term</label>
              <select
                value={term}
                onChange={e => setTerm(e.target.value)}
                style={inputStyle}
                onFocus={e => e.target.style.borderColor = '#7f1d1d'}
                onBlur={e => e.target.style.borderColor = '#bfb2a5'}
              >
                {TERMS.map(t => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>
            <div style={{ flex: 1 }}>
              <label style={labelStyle}>Year</label>
              <select
                value={year}
                onChange={e => setYear(e.target.value)}
                style={inputStyle}
                onFocus={e => e.target.style.borderColor = '#7f1d1d'}
                onBlur={e => e.target.style.borderColor = '#bfb2a5'}
              >
                {YEARS.map(y => (
                  <option key={y} value={y}>{y}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Regular, study abroad or a gap */}
          <div>
            <label style={labelStyle}>Type</label>
            <SemesterKindPicker kind={kind} note={note} onKindChange={setKind} onNoteChange={setNote} />
          </div>

          {/* Preview */}
          <div style={{
            padding: '10px 14px',
            backgroundColor: 'rgba(127,29,29,0.05)',
            border: '1px solid rgba(127,29,29,0.12)',
            borderRadius: '5px',
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          }}>
            <span style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.14em', color: '#756859' }}>
              Semester Label
            </span>
            <span style={{ ...mono, fontSize: '12px', fontWeight: 700, color: '#4a2216', letterSpacing: '0.08em' }}>
              {previewLabel}
            </span>
          </div>

          {/* Error */}
          {error && (
            <p style={{ ...mono, fontSize: '11px', color: '#7f1d1d' }}>{error}</p>
          )}
        </div>

        {/* Footer */}
        <div style={{ padding: '8px 28px 24px', display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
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
            {submitting ? 'Adding…' : 'Add Semester →'}
          </button>
        </div>
      </div>
    </div>
  )
}
