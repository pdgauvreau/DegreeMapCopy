import { useEffect } from 'react'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

// Backend message looks like:
//   "Prerequisites not satisfied: CS 1400, CS 2100 or CS 2500"
// Groups (AND) are comma-separated; alternatives within a group (OR) are
// joined with " or ". Split it back apart so it can render as a checklist
// instead of one dense sentence.
function parseMissingGroups(message) {
  const prefix = 'Prerequisites not satisfied: '
  if (!message?.startsWith(prefix)) return null
  return message
    .slice(prefix.length)
    .split(', ')
    .map(group => group.split(' or ').map(s => s.trim()))
    .filter(group => group.length > 0)
}

export default function PrereqErrorModal({ course, message, onClose, onOverride }) {
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  if (!message) return null

  const groups = parseMissingGroups(message)

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0,
        backgroundColor: 'rgba(58, 34, 21, 0.45)',
        zIndex: 1100,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: '24px',
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          backgroundColor: '#f2ebe3',
          borderRadius: '6px',
          width: '100%',
          maxWidth: '420px',
          boxShadow: '0 16px 48px rgba(58,34,21,0.22)',
          border: '1px solid rgba(220,38,38,0.35)',
          overflow: 'hidden',
        }}
      >
        {/* Header */}
        <div style={{
          padding: '20px 24px', borderBottom: '1px solid #e0d6cc',
          display: 'flex', alignItems: 'center', gap: '12px',
        }}>
          <div style={{
            flexShrink: 0, width: '30px', height: '30px', borderRadius: '50%',
            backgroundColor: 'rgba(220,38,38,0.12)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
              <path d="M8 1.5l7 12.5H1L8 1.5z" stroke="#dc2626" strokeWidth="1.4" strokeLinejoin="round" />
              <line x1="8" y1="6.5" x2="8" y2="9.5" stroke="#dc2626" strokeWidth="1.4" strokeLinecap="round" />
              <circle cx="8" cy="11.6" r="0.9" fill="#dc2626" />
            </svg>
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <h2 className="font-bold" style={{ color: '#3d2215', fontSize: '15px', lineHeight: '1.3' }}>
              Prerequisite Not Met
            </h2>
            {course && (
              <p className="text-xs" style={{ ...mono, color: '#756859', marginTop: '2px' }}>
                {course.code}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            style={{
              flexShrink: 0,
              width: '26px', height: '26px',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: 'none', border: '1px solid #bfb2a5',
              borderRadius: '4px', cursor: 'pointer', color: '#756859',
              transition: 'border-color 0.15s, color 0.15s',
            }}
            onMouseEnter={e => { e.currentTarget.style.borderColor = '#7f1d1d'; e.currentTarget.style.color = '#7f1d1d' }}
            onMouseLeave={e => { e.currentTarget.style.borderColor = '#bfb2a5'; e.currentTarget.style.color = '#756859' }}
          >
            <svg width="9" height="9" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <line x1="1" y1="1" x2="9" y2="9" />
              <line x1="9" y1="1" x2="1" y2="9" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div style={{ padding: '20px 24px 24px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <p className="text-sm" style={{ color: '#5a3a2a', lineHeight: '1.6' }}>
            This course can't be placed here yet — it isn't planned after all of its
            required prerequisites.
          </p>

          {groups ? (
            <div>
              <p className="text-xs uppercase tracking-[0.16em] mb-2"
                style={{ ...mono, color: '#756859' }}>
                Add {groups.length > 1 ? 'these first' : 'this first'}
              </p>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {groups.map((alts, i) => (
                  <div key={i} style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px' }}>
                    {alts.map((code, j) => (
                      <span key={code}>
                        {j > 0 && (
                          <span className="text-xs" style={{ ...mono, color: '#756859', marginRight: '6px' }}>or</span>
                        )}
                        <span
                          style={{
                            ...mono,
                            fontSize: '11px', fontWeight: 700,
                            color: '#dc2626',
                            backgroundColor: 'rgba(220,38,38,0.08)',
                            border: '1px solid rgba(220,38,38,0.28)',
                            borderRadius: '3px',
                            padding: '3px 8px',
                            letterSpacing: '0.06em',
                            textTransform: 'uppercase',
                          }}>
                          {code}
                        </span>
                      </span>
                    ))}
                  </div>
                ))}
              </div>
              <p className="text-xs" style={{ ...mono, color: '#756859', marginTop: '10px', lineHeight: '1.6' }}>
                Place {groups.length > 1 ? 'each of these' : 'it'} in an earlier semester
                (or the same semester, if it's a co-requisite) before scheduling this course.
              </p>
            </div>
          ) : (
            <p className="text-xs" style={{ ...mono, color: '#7f1d1d', lineHeight: '1.6' }}>{message}</p>
          )}

          {/* Manual override — only offered for prerequisite failures, not
              other add errors (e.g. duplicate course) */}
          {groups && onOverride ? (
            <div style={{ borderTop: '1px solid #e0d6cc', paddingTop: '14px', marginTop: '2px' }}>
              <p className="text-xs" style={{ ...mono, color: '#756859', lineHeight: '1.6', marginBottom: '12px' }}>
                If you have already met this requirement through other coursework, transfer
                credit, a placement exam, or an advisor confirmation, confirm here so it won't
                be flagged. Later courses that need the same prerequisites can then follow
                (if you remove this course, the confirmation will go with it).
              </p>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                {/* Cancel keeps focus so Enter can't confirm by accident */}
                <Button3D onClick={onClose} autoFocus style={{ fontSize: '10px', letterSpacing: '0.14em' }}>
                  Cancel
                </Button3D>
                <Button3D variant="primary" onClick={onOverride}
                  style={{ padding: '6px 16px', fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.14em' }}>
                  I meet this course's prerequisites
                </Button3D>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}
