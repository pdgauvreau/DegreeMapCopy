import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import Button3D from './Button3D'
import SemesterKindPicker from './SemesterKindPicker'

/* Two small popups for a semester:
   - mode "kind": semester settings: regular, study abroad or a gap, with a
     note, and full or part time
   - mode "placeholder": add study abroad placeholder credits
   onConfirm returns a promise; its error (e.g. "Move Fall 2026's courses
   first") is shown here. */
export default function SemesterKindModal({ mode = 'kind', semester, onConfirm, onClose }) {
  const [kind,    setKind]    = useState(semester.kind ?? 'regular')
  const [note,    setNote]    = useState(semester.note ?? '')
  const [fullTime, setFullTime] = useState(semester.is_full_time !== false)
  const [label,   setLabel]   = useState('Abroad elective')
  const [credits, setCredits] = useState('3')
  const [saving,  setSaving]  = useState(false)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const placeholder = mode === 'placeholder'
  const creditsValue = Number(credits)
  const valid = placeholder ? label.trim() && creditsValue > 0 && creditsValue <= 30 : true

  const save = async () => {
    if (!valid || saving) return
    setSaving(true)
    setError(null)
    try {
      await (placeholder ? onConfirm(label.trim(), creditsValue) : onConfirm(kind, note.trim(), fullTime))
      onClose()
    } catch (err) {
      setError(err.message ?? "Couldn't save.")
      setSaving(false)
    }
  }

  const field = {
    ...mono, width: '100%', padding: '9px 12px', fontSize: '12px', color: '#4a2216',
    backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '5px',
    outline: 'none', boxSizing: 'border-box',
  }
  const labelStyle = {
    ...mono, fontSize: '10px', fontWeight: 700, textTransform: 'uppercase',
    letterSpacing: '0.16em', color: '#756859', display: 'block', marginBottom: '6px',
  }

  return createPortal(
    <div onClick={onClose} style={{
      position: 'fixed', inset: 0, backgroundColor: 'rgba(58, 34, 21, 0.45)', zIndex: 1100,
      display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px',
    }}>
      <div role="dialog" aria-labelledby="kind-title" onClick={e => e.stopPropagation()} style={{
        backgroundColor: '#f2ebe3', borderRadius: '6px', width: '100%', maxWidth: '420px',
        boxShadow: '0 16px 48px rgba(58,34,21,0.22)', overflow: 'hidden',
      }}>
        <div style={{ padding: '20px 24px 14px', borderBottom: '1px solid #e0d6cc' }}>
          <p style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.2em', color: '#756859', marginBottom: '4px' }}>
            {semester.term}
          </p>
          <h2 id="kind-title" style={{ fontSize: '16px', fontWeight: 700, color: '#4a2216' }}>
            {placeholder ? 'Add placeholder credits' : 'Semester settings'}
          </h2>
        </div>

        <form
          onSubmit={e => { e.preventDefault(); save() }}
          style={{ padding: '18px 24px 22px', display: 'flex', flexDirection: 'column', gap: '14px' }}
        >
          {placeholder ? (
            <>
              <p className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.5 }}>
                For courses you'll take abroad that aren't matched to a U course yet.
                They count toward your credits, and you can swap in the U course later.
              </p>
              <div style={{ display: 'flex', gap: '10px' }}>
                <div style={{ flex: 3 }}>
                  <label style={labelStyle} htmlFor="ph-label">Name</label>
                  <input id="ph-label" autoFocus value={label} maxLength={80}
                    onChange={e => setLabel(e.target.value)} style={field} />
                </div>
                <div style={{ flex: 1 }}>
                  <label style={labelStyle} htmlFor="ph-credits">Credits</label>
                  <input id="ph-credits" type="number" min="0.5" max="30" step="0.5" value={credits}
                    onChange={e => setCredits(e.target.value)} style={field} />
                </div>
              </div>
            </>
          ) : (
            <>
              <div>
                <span style={labelStyle}>Type</span>
                <SemesterKindPicker kind={kind} note={note} onKindChange={setKind} onNoteChange={setNote} />
              </div>
              {/* A gap has no classes, so no enrollment */}
              {kind !== 'gap' && (
                <div>
                  <span style={labelStyle}>Enrollment</span>
                  <div role="radiogroup" aria-label="Enrollment" style={{ display: 'flex', gap: '6px' }}>
                    {[[true, 'Full time', '12+ credits'], [false, 'Part time', 'Under 12 is fine']].map(([value, text, hint]) => (
                      <button key={text} type="button" role="radio" aria-checked={fullTime === value}
                        onClick={() => setFullTime(value)}
                        style={{
                          ...mono, flex: 1, padding: '7px 6px', borderRadius: '5px', cursor: 'pointer',
                          fontSize: '10px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em',
                          border: `1px solid ${fullTime === value ? '#7f1d1d' : '#bfb2a5'}`,
                          color: fullTime === value ? '#f2ebe3' : '#756859',
                          backgroundColor: fullTime === value ? '#7f1d1d' : 'transparent',
                        }}>
                        {text}
                        <span style={{ display: 'block', fontWeight: 400, fontSize: '9px', letterSpacing: '0.04em', textTransform: 'none', opacity: 0.8, marginTop: '2px' }}>{hint}</span>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {error && <p role="alert" style={{ ...mono, fontSize: '11px', color: '#7f1d1d', lineHeight: 1.5 }}>{error}</p>}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '4px' }}>
            <Button3D type="button" onClick={onClose}>Cancel</Button3D>
            <Button3D type="submit" variant="primary" disabled={!valid || saving}
              style={{ padding: '8px 18px', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.14em' }}>
              {saving ? 'Saving…' : placeholder ? 'Add' : 'Save'}
            </Button3D>
          </div>
        </form>
      </div>
    </div>,
    document.body,
  )
}
