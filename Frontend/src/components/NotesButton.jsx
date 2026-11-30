import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import { notesFor, useAnnotations } from '../lib/annotations'

const ADVISOR_NAME_KEY = 'degreemap.advisorName'
const POPOVER_WIDTH = 300

const readName = () => { try { return localStorage.getItem(ADVISOR_NAME_KEY) ?? '' } catch { return '' } }
const saveName = name => { try { localStorage.setItem(ADVISOR_NAME_KEY, name) } catch { /* private window: just don't remember */ } }

const SpeechIcon = ({ size = 11 }) => (
  <svg width={size} height={size} viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" aria-hidden="true">
    <path d="M2 2.5h10v7H6.5L3.5 12V9.5H2z" />
  </svg>
)

/* A note button for a course, a semester, or (with neither id) the whole plan.
   Shows how many notes there are; click for them, and in the advisor's view, to
   add one. Renders nothing when the page has no notes context, or when there's
   nothing to show and nothing to add.
   label: text beside the icon, for the plan-wide button in the header. */
export default function NotesButton({ semesterId = null, courseId = null, label, tone = 'default' }) {
  const ctx = useAnnotations()
  const [open, setOpen] = useState(false)
  const [anchor, setAnchor] = useState(null)
  const buttonRef = useRef(null)

  if (!ctx) return null
  const notes = notesFor(ctx.notes, { semesterId, courseId })
  const open_ = notes.filter(n => !n.resolved)
  const fresh = notes.some(n => ctx.newIds?.has(n.id))
  if (notes.length === 0 && !ctx.canWrite) return null

  const toggle = e => {
    e.stopPropagation()
    setAnchor(buttonRef.current?.getBoundingClientRect() ?? null)
    setOpen(o => !o)
  }

  const color = fresh ? '#7f1d1d' : open_.length > 0 ? '#1d4f7f' : tone === 'onCard' ? 'currentColor' : '#998b7e'
  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        onClick={toggle}
        aria-expanded={open}
        title={notes.length ? `${notes.length} advisor note${notes.length === 1 ? '' : 's'}${fresh ? ' (new)' : ''}` : 'Add an advisor note'}
        style={{
          ...mono, display: 'inline-flex', alignItems: 'center', gap: '3px', flexShrink: 0,
          background: label ? (fresh ? 'rgba(127,29,29,0.08)' : 'transparent') : 'none',
          border: label ? `1px solid ${fresh ? 'rgba(127,29,29,0.35)' : '#bfb2a5'}` : 'none',
          borderRadius: '3px', padding: label ? '3px 8px' : 0, cursor: 'pointer',
          fontSize: '10px', fontWeight: 700, letterSpacing: label ? '0.12em' : 0, textTransform: label ? 'uppercase' : 'none',
          color, opacity: notes.length || label ? 1 : 0.6, lineHeight: 1,
        }}
      >
        <SpeechIcon />
        {label ?? (notes.length > 0 ? open_.length || notes.length : '+')}
        {label && notes.length > 0 && ` · ${open_.length}`}
      </button>
      {open && (
        <NotesPopover
          ctx={ctx}
          notes={notes}
          target={{ semesterId, courseId }}
          anchor={anchor}
          showTargets={semesterId == null && courseId == null}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  )
}

function NotesPopover({ ctx, notes, target, anchor, showTargets, onClose }) {
  const ref = useRef(null)
  const [name, setName] = useState(readName)
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    const onDown = e => { if (!ref.current?.contains(e.target)) onClose() }
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('mousedown', onDown)
    window.addEventListener('keydown', onKey)
    return () => { window.removeEventListener('mousedown', onDown); window.removeEventListener('keydown', onKey) }
  }, [onClose])

  const add = async e => {
    e.preventDefault()
    if (!name.trim() || !body.trim()) return
    setBusy(true)
    setError(null)
    try {
      saveName(name.trim())
      await ctx.add(target, name.trim(), body.trim())
      setBody('')
    } catch (err) {
      setError(err.message ?? "Couldn't save the note.")
    } finally {
      setBusy(false)
    }
  }

  // Below the button, kept inside the window
  const left = Math.max(12, Math.min((anchor?.left ?? 0) - 8, window.innerWidth - POPOVER_WIDTH - 12))
  const top = Math.min((anchor?.bottom ?? 0) + 6, window.innerHeight - 120)

  const field = {
    ...mono, width: '100%', padding: '6px 8px', fontSize: '11px', color: '#4a2216',
    backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '4px', outline: 'none', boxSizing: 'border-box',
  }

  return createPortal(
    <div ref={ref} role="dialog" aria-label="Advisor notes" onClick={e => e.stopPropagation()} style={{
      position: 'fixed', left, top, width: `${POPOVER_WIDTH}px`, maxHeight: `calc(100vh - ${top + 12}px)`, overflowY: 'auto',
      zIndex: 1050, backgroundColor: '#fbf8f4', border: '1px solid #998b7e', borderRadius: '6px',
      boxShadow: '0 10px 28px rgba(74,34,22,0.22)', padding: '12px 14px',
    }}>
      <p style={{ ...mono, fontSize: '10px', fontWeight: 700, letterSpacing: '0.14em', textTransform: 'uppercase', color: '#756859', marginBottom: '8px' }}>
        Advisor notes
      </p>
      {notes.length === 0 && (
        <p style={{ fontSize: '12px', color: '#998b7e', marginBottom: '8px' }}>No notes here yet.</p>
      )}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {notes.map(n => (
          <div key={n.id} style={{ opacity: n.resolved ? 0.55 : 1 }}>
            <div className="flex items-baseline" style={{ gap: '6px', flexWrap: 'wrap' }}>
              <span style={{ ...mono, fontSize: '10px', fontWeight: 700, color: '#4a2216' }}>{n.author_name}</span>
              <span style={{ ...mono, fontSize: '9px', color: '#998b7e' }}>{new Date(n.created_at).toLocaleDateString()}</span>
              {ctx.newIds?.has(n.id) && (
                <span style={{ ...mono, fontSize: '8px', fontWeight: 700, letterSpacing: '0.1em', color: '#f2ebe3', backgroundColor: '#7f1d1d', borderRadius: '2px', padding: '1px 4px' }}>NEW</span>
              )}
              {showTargets && ctx.labelFor && (
                <span style={{ ...mono, fontSize: '9px', color: '#1d4f7f' }}>{ctx.labelFor(n)}</span>
              )}
            </div>
            <p style={{ fontSize: '12px', color: '#4a2216', lineHeight: 1.5, marginTop: '2px', whiteSpace: 'pre-wrap', textDecoration: n.resolved ? 'line-through' : 'none' }}>
              {n.body}
            </p>
            <div className="flex" style={{ gap: '10px', marginTop: '3px' }}>
              {ctx.canResolve && (
                <button type="button" onClick={() => ctx.resolve(n, !n.resolved)}
                  style={{ ...mono, fontSize: '9px', color: '#756859', background: 'none', border: 'none', padding: 0, cursor: 'pointer', textDecoration: 'underline' }}>
                  {n.resolved ? 'Reopen' : 'Mark done'}
                </button>
              )}
              {ctx.canWrite && (
                <button type="button" onClick={() => ctx.remove(n)}
                  style={{ ...mono, fontSize: '9px', color: '#756859', background: 'none', border: 'none', padding: 0, cursor: 'pointer', textDecoration: 'underline' }}>
                  Delete
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {ctx.canWrite && (
        <form onSubmit={add} style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginTop: '12px', borderTop: '1px solid #e0d6cc', paddingTop: '10px' }}>
          <input value={name} onChange={e => setName(e.target.value)} placeholder="Your name" maxLength={80} aria-label="Your name" style={field} />
          <textarea value={body} onChange={e => setBody(e.target.value)} rows={3} maxLength={1000} autoFocus
            placeholder={target.courseId != null ? 'e.g. Recommend taking CS 4150 before this' : 'Leave a note for the student'}
            aria-label="Note" style={{ ...field, resize: 'vertical', fontFamily: 'inherit', fontSize: '12px' }} />
          {error && <p role="alert" style={{ ...mono, fontSize: '10px', color: '#7f1d1d' }}>{error}</p>}
          <button type="submit" disabled={busy || !name.trim() || !body.trim()}
            style={{
              ...mono, alignSelf: 'flex-end', padding: '6px 12px', borderRadius: '4px', border: 'none', cursor: 'pointer',
              fontSize: '10px', fontWeight: 700, letterSpacing: '0.12em', textTransform: 'uppercase',
              color: '#f2ebe3', backgroundColor: busy || !name.trim() || !body.trim() ? '#b3a79c' : '#7f1d1d',
            }}>
            {busy ? 'Saving…' : 'Add note'}
          </button>
        </form>
      )}
    </div>,
    document.body,
  )
}
