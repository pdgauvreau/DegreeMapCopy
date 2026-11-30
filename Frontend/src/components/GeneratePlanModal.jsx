import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

const TERMS = [['fall', 'Fall'], ['spring', 'Spring']]
const termLabel = t => (t === 'fall' ? 'Fall' : t === 'spring' ? 'Spring' : t.charAt(0).toUpperCase() + t.slice(1))

// The next fall or spring to start from: before June it's this fall, else next spring
function nextTerm(now = new Date()) {
  return now.getMonth() < 5 ? { term: 'fall', year: now.getFullYear() } : { term: 'spring', year: now.getFullYear() + 1 }
}
// `count` fall/spring semesters after a start, e.g. 7 after Spring 2027 is Fall 2030
function semestersAfter({ term, year }, count) {
  let t = term, y = year
  for (let i = 0; i < count; i++) {
    if (t === 'fall') { t = 'spring'; y += 1 } else t = 'fall'
  }
  return { term: t, year: y }
}

/* "Generate plan": suggests complete degree plans for this plan's majors and
   minors, the student's completed courses and a graduation timeline, and saves
   the one they pick as a new plan (this one isn't changed).
   onGenerate(body) and onSave(variant, prior, name) return promises. */
export default function GeneratePlanModal({ planName, hasProgram, onGenerate, onSave, onClose }) {
  const start0 = nextTerm()
  const [start, setStart]     = useState(start0)
  const [end, setEnd]         = useState(semestersAfter(start0, 7))
  const [maxCredits, setMax]  = useState(16)
  const [result, setResult]   = useState(null)   // { prior, variants }
  const [picked, setPicked]   = useState(0)
  const [busy, setBusy]       = useState(false)
  const [error, setError]     = useState(null)

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const generate = async () => {
    setBusy(true)
    setError(null)
    try {
      const res = await onGenerate({
        start_term: start.term, start_year: start.year, end_term: end.term, end_year: end.year, max_credits: maxCredits,
      })
      setResult(res)
      setPicked(0)
    } catch (err) {
      setError(err.message ?? "Couldn't generate plans.")
    } finally {
      setBusy(false)
    }
  }

  const save = async () => {
    const variant = result.variants[picked]
    setBusy(true)
    setError(null)
    try {
      await onSave(variant, result.prior, `${planName} – ${variant.label}`)
    } catch (err) {
      setError(err.message ?? "Couldn't save the plan.")
      setBusy(false)
    }
  }

  const field = {
    ...mono, padding: '7px 8px', fontSize: '12px', color: '#4a2216',
    backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '5px', outline: 'none',
  }
  const labelStyle = {
    ...mono, fontSize: '10px', fontWeight: 700, textTransform: 'uppercase',
    letterSpacing: '0.16em', color: '#756859', display: 'block', marginBottom: '6px',
  }
  const termPicker = (value, onChange, id) => (
    <div style={{ display: 'flex', gap: '6px' }}>
      <select id={id} value={value.term} onChange={e => onChange({ ...value, term: e.target.value })} style={field}>
        {TERMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
      <input type="number" min="2000" max="2100" value={value.year} aria-label="Year"
        onChange={e => onChange({ ...value, year: Number(e.target.value) })} style={{ ...field, width: '84px' }} />
    </div>
  )

  const variant = result?.variants[picked]

  return createPortal(
    <div onClick={onClose} style={{
      position: 'fixed', inset: 0, backgroundColor: 'rgba(58, 34, 21, 0.45)', zIndex: 1100,
      display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px',
    }}>
      <div role="dialog" aria-labelledby="generate-title" onClick={e => e.stopPropagation()} style={{
        backgroundColor: '#f2ebe3', borderRadius: '6px', width: '100%', maxWidth: result ? '860px' : '460px',
        maxHeight: 'calc(100vh - 48px)', display: 'flex', flexDirection: 'column',
        boxShadow: '0 16px 48px rgba(58,34,21,0.22)', overflow: 'hidden',
      }}>
        <div style={{ padding: '20px 24px 14px', borderBottom: '1px solid #e0d6cc', flexShrink: 0 }}>
          <p style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.2em', color: '#756859', marginBottom: '4px' }}>
            {planName}
          </p>
          <h2 id="generate-title" style={{ fontSize: '16px', fontWeight: 700, color: '#4a2216' }}>Generate a complete plan</h2>
        </div>

        <div style={{ padding: '18px 24px 22px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {!hasProgram && (
            <p role="alert" style={{ ...mono, fontSize: '11px', color: '#7f1d1d', lineHeight: 1.5 }}>
              Add a major first (Programs, in the sidebar): plans are built from its requirements.
            </p>
          )}
          <p className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.55 }}>
            Builds plans that cover your requirements and gen eds, counting courses you've completed,
            with prerequisites in order and courses in the terms they're usually offered. Semesters
            before the start stay as they are. You pick one and it's saved as a new plan.
          </p>

          <div style={{ display: 'flex', gap: '18px', flexWrap: 'wrap', alignItems: 'flex-end' }}>
            <div>
              <label style={labelStyle} htmlFor="gen-start">Start</label>
              {termPicker(start, setStart, 'gen-start')}
            </div>
            <div>
              <label style={labelStyle} htmlFor="gen-end">Graduate</label>
              {termPicker(end, setEnd, 'gen-end')}
            </div>
            <div>
              <label style={labelStyle} htmlFor="gen-max">Max credits / semester</label>
              <input id="gen-max" type="number" min="6" max="21" value={maxCredits}
                onChange={e => setMax(Number(e.target.value))} style={{ ...field, width: '70px' }} />
            </div>
            <Button3D variant="primary" onClick={generate} disabled={busy || !hasProgram}
              style={{ padding: '8px 18px', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.14em' }}>
              {busy && !result ? 'Generating…' : result ? 'Regenerate' : 'Generate'}
            </Button3D>
          </div>

          {error && <p role="alert" style={{ ...mono, fontSize: '11px', color: '#7f1d1d', lineHeight: 1.5 }}>{error}</p>}

          {variant && (
            <>
              {/* One tab per variant */}
              <div role="tablist" style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                {result.variants.map((v, i) => (
                  <button key={v.strategy} type="button" role="tab" aria-selected={i === picked} onClick={() => setPicked(i)}
                    style={{
                      ...mono, padding: '8px 12px', borderRadius: '5px', cursor: 'pointer', textAlign: 'left',
                      border: `1px solid ${i === picked ? '#7f1d1d' : '#bfb2a5'}`,
                      backgroundColor: i === picked ? '#7f1d1d' : 'transparent',
                      color: i === picked ? '#f2ebe3' : '#4a2216',
                    }}>
                    <span style={{ display: 'block', fontSize: '10px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em' }}>{v.label}</span>
                    <span style={{ display: 'block', fontSize: '10px', opacity: 0.8, marginTop: '2px' }}>
                      {v.total_credits} cr · max {v.heaviest_semester}/sem
                    </span>
                  </button>
                ))}
              </div>
              <p className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.5 }}>{variant.description}</p>

              {variant.unmet.length > 0 && (
                <p style={{ ...mono, fontSize: '11px', color: '#92400e', lineHeight: 1.5 }}>
                  Not enough courses in DegreeMap to fill: {variant.unmet.join(', ')}. Check these with your advisor.
                </p>
              )}
              {variant.unscheduled.length > 0 && (
                <p style={{ ...mono, fontSize: '11px', color: '#b91c1c', lineHeight: 1.5 }}>
                  Doesn't fit by {termLabel(end.term)} {end.year}: {variant.unscheduled.map(c => c.code).join(', ')}.
                  Try a later graduation or more credits per semester.
                </p>
              )}

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: '10px' }}>
                {[...result.prior, ...variant.semesters].map((sem, i) => (
                  <div key={`${sem.term}-${sem.year}-${i}`} style={{
                    border: '1px solid #bfb2a5', borderRadius: '6px', padding: '8px 10px',
                    backgroundColor: i < result.prior.length ? 'rgba(196,184,172,0.25)' : 'rgba(255,255,255,0.4)',
                  }}>
                    <div className="flex justify-between" style={{ ...mono, fontSize: '10px', fontWeight: 700, color: '#4a2216', marginBottom: '4px' }}>
                      <span className="uppercase" style={{ letterSpacing: '0.08em' }}>{sem.title ?? `${termLabel(sem.term)} ${sem.year}`}</span>
                      <span style={{ color: '#756859' }}>{sem.credits} cr</span>
                    </div>
                    {sem.courses.map(c => (
                      <p key={c.id} title={c.name} style={{ ...mono, fontSize: '10px', color: '#4a2216', lineHeight: 1.6, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {c.code} <span style={{ color: '#998b7e' }}>{c.credits}</span>
                      </p>
                    ))}
                    {sem.elective_slots > 0 && (
                      <p style={{ ...mono, fontSize: '10px', color: '#2f7fd6', lineHeight: 1.6 }}>
                        + {sem.elective_slots} free elective{sem.elective_slots > 1 ? 's' : ''}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '4px' }}>
            <Button3D type="button" onClick={onClose}>Cancel</Button3D>
            {variant && (
              <Button3D variant="primary" onClick={save} disabled={busy}
                style={{ padding: '8px 18px', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.14em' }}>
                {busy ? 'Saving…' : 'Save as new plan'}
              </Button3D>
            )}
          </div>
        </div>
      </div>
    </div>,
    document.body,
  )
}
