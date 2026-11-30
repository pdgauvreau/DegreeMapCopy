import { useEffect } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

/* Why a planned course is flagged: each unmet prerequisite (an OR group, e.g.
   "CS 2420 or CS 2020"), and for each course in it whether it's in the plan
   too late or not in the plan at all. "Jump to" moves the plan to a course
   that's planned too late.

   locate(code) -> { label } of the semester the course is planned in, or null. */
export default function ConflictDetailModal({ course, semesterLabel, missing, locate, onJump, onClose }) {
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const groups = missing.map(group => group.split(' or ').map(code => ({ code, at: locate(code) })))

  return createPortal(
    <div onClick={onClose} style={{
      position: 'fixed', inset: 0, backgroundColor: 'rgba(58, 34, 21, 0.45)', zIndex: 1100,
      display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px',
    }}>
      <div role="dialog" aria-labelledby="conflict-title" onClick={e => e.stopPropagation()} style={{
        backgroundColor: '#f2ebe3', borderRadius: '6px', width: '100%', maxWidth: '440px',
        boxShadow: '0 16px 48px rgba(58,34,21,0.22)', border: '1px solid rgba(220,38,38,0.35)', overflow: 'hidden',
      }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid #e0d6cc' }}>
          <h2 id="conflict-title" className="font-bold" style={{ color: '#3d2215', fontSize: '15px', lineHeight: '1.3' }}>
            Missing prerequisites
          </h2>
          <p className="text-xs" style={{ ...mono, color: '#756859', marginTop: '2px' }}>
            {course.code} · {semesterLabel}
          </p>
        </div>

        <div style={{ padding: '18px 24px 22px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {groups.map((options, i) => (
            <div key={i} style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {options.length > 1 && (
                <p className="text-xs uppercase" style={{ ...mono, color: '#998b7e', letterSpacing: '0.12em' }}>Any one of</p>
              )}
              {options.map(({ code, at }) => (
                <div key={code} style={{ display: 'flex', alignItems: 'baseline', gap: '10px', flexWrap: 'wrap' }}>
                  <span className="uppercase" style={{
                    ...mono, fontSize: '11px', fontWeight: 700, color: '#dc2626', letterSpacing: '0.06em',
                    backgroundColor: 'rgba(220,38,38,0.08)', border: '1px solid rgba(220,38,38,0.28)',
                    borderRadius: '3px', padding: '2px 8px',
                  }}>
                    {code}
                  </span>
                  <span className="text-xs" style={{ ...mono, color: '#5a3a2a' }}>
                    {at
                      ? `Planned in ${at.label} — needs to come before ${semesterLabel}`
                      : 'Not in your plan'}
                  </span>
                  {at && (
                    <button onClick={() => onJump(code)} style={{
                      ...mono, background: 'none', border: 'none', padding: 0, cursor: 'pointer',
                      fontSize: '11px', color: '#7f1d1d', textDecoration: 'underline',
                    }}>
                      Jump to
                    </button>
                  )}
                </div>
              ))}
            </div>
          ))}
          <p className="text-xs" style={{ ...mono, color: '#756859', lineHeight: '1.6', marginTop: '4px' }}>
            Move or add {groups.length > 1 ? 'these' : 'it'} to an earlier semester, or move {course.code} later.
          </p>
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <Button3D onClick={onClose} style={{ fontSize: '10px', letterSpacing: '0.14em' }}>Close</Button3D>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  )
}
