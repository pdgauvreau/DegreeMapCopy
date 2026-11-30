import { useState } from 'react'
import { mono, progress } from '../constants/theme'
import Button3D from './Button3D'
import ProgressBar from './ProgressBar'

export default function PlanCard({ plan, onOpenPlan, onDelete, onDuplicate, onRename, deleteFailed = false, newNotes = 0 }) {
  const [hovered,       setHovered]       = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [renaming,      setRenaming]      = useState(false)
  const [draft,         setDraft]         = useState(plan.name)
  const [deleting,      setDeleting]      = useState(false) // waiting on the server; ignore repeat clicks

  const confirmAndDelete = async () => {
    if (deleting) return
    setDeleting(true)
    try {
      await onDelete?.()
    } finally {
      setDeleting(false)
      setConfirmDelete(false)
    }
  }

  // Enter or clicking away saves; an empty or unchanged name is ignored
  const finishRename = () => {
    if (!renaming) return
    setRenaming(false)
    const name = draft.trim()
    if (name && name !== plan.name) onRename?.(name)
  }
  const { completed, planned, total } = plan.credits
  const credited = completed + planned
  const pct = Math.min(100, Math.round((credited / total) * 100))

  const fg      = hovered ? '#f2ebe3' : '#4a2216'
  const muted   = hovered ? 'rgba(242,235,227,0.55)' : '#756859'
  const faint   = hovered ? 'rgba(242,235,227,0.4)'  : '#998b7e'

  // Clicking anywhere on the card opens the plan; the delete buttons stop
  // their clicks from reaching it. The Open button stays for keyboard users.
  return (
    <div
      className="plan-card-inner"
      onClick={() => onOpenPlan?.(plan)}
      style={{
        backgroundColor: '#f2ebe3',
        borderRadius: '2px',
        display: 'flex',
        alignItems: 'stretch',
        overflow: 'hidden',
        cursor: 'pointer',
      }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {/* ── Info row ─────────────────────────────────────────────── */}
      {/* Wraps on narrow screens instead of letting columns overlap */}
      <div style={{ flex: 1, display: 'flex', flexWrap: 'wrap', alignItems: 'center', columnGap: '32px', rowGap: '14px', padding: '16px 28px', minWidth: 0 }}>
        {/* Name, with the programs underneath */}
        <div style={{ flex: '1 1 240px', minWidth: 0 }}>
          {renaming ? (
            <input
              autoFocus
              value={draft}
              aria-label="Plan name"
              maxLength={80}
              onChange={e => setDraft(e.target.value)}
              onClick={e => e.stopPropagation()}
              onFocus={e => e.target.select()}
              onKeyDown={e => {
                if (e.key === 'Enter') finishRename()
                if (e.key === 'Escape') setRenaming(false)
              }}
              onBlur={finishRename}
              className="font-bold uppercase"
              style={{
                width: '100%', maxWidth: '360px',
                color: fg, fontSize: '14px', letterSpacing: '0.05em', lineHeight: '1.5',
                background: 'transparent', border: 'none', outline: 'none',
                borderBottom: `1px solid ${hovered ? 'rgba(242,235,227,0.6)' : '#7f1d1d'}`,
                padding: 0,
              }}
            />
          ) : (
            <h2
              className="font-bold uppercase"
              style={{
                color: fg,
                fontSize: '14px',
                letterSpacing: '0.05em',
                lineHeight: '1.5',
                overflowWrap: 'anywhere',
                transition: 'color 0.35s',
              }}
            >
              {plan.name}
            </h2>
          )}

          {plan.programs.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '8px' }}>
              {plan.programs.map(p => (
                <span
                  key={p}
                  className="text-xs px-2.5 py-1 uppercase tracking-[0.08em]"
                  style={{
                    ...mono,
                    color: hovered ? '#f2ebe3' : '#7f1d1d',
                    border: `1px solid ${hovered ? 'rgba(242,235,227,0.25)' : '#e8e0d8'}`,
                    backgroundColor: hovered ? 'rgba(255,255,255,0.08)' : '#f1eeeb',
                    borderRadius: '3px',
                    lineHeight: '1.6',
                    whiteSpace: 'nowrap',
                    transition: 'all 0.35s',
                  }}
                >
                  {p}
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Credits + progress */}
        <div style={{ flex: '0 0 170px' }}>
          <div className="flex justify-between items-baseline mb-2">
            <span className="text-xs uppercase tracking-[0.12em]"
              style={{ ...mono, color: muted, transition: 'color 0.35s' }}>
              Credits
            </span>
            <span className="text-xs"
              style={{ ...mono, color: hovered ? '#f2ebe3' : (pct > 0 ? '#7f1d1d' : '#998b7e'), transition: 'color 0.35s' }}>
              {credited}/{total} · {pct}%
            </span>
          </div>
          <ProgressBar
            completed={completed}
            planned={planned}
            total={total}
            height="7px"
            trackColor={hovered ? progress.trackOnDark : progress.track}
            completedColor={hovered ? progress.completedOnDark : progress.completedFill}
            plannedColor={hovered ? progress.plannedOnDark : progress.plannedFill}
          />
        </div>

        {/* Edited / delete */}
        {confirmDelete ? (
          <div className="flex items-center gap-3" style={{ flex: '0 0 auto' }}>
            <span className="text-xs whitespace-nowrap" style={{ ...mono, color: hovered ? 'rgba(242,235,227,0.7)' : '#7f1d1d' }}>
              {deleting ? 'Deleting…' : 'Delete?'}
            </span>
            <Button3D
              onDark={hovered}
              tone="danger"
              disabled={deleting}
              onClick={e => { e.stopPropagation(); confirmAndDelete() }}
              style={{ fontWeight: 700 }}
            >
              Yes
            </Button3D>
            <Button3D
              onDark={hovered}
              onClick={e => { e.stopPropagation(); setConfirmDelete(false) }}
            >
              No
            </Button3D>
          </div>
        ) : (
          <div className="flex items-center gap-4" style={{ flex: '0 0 auto' }}>
            {newNotes > 0 && (
              <span className="text-xs whitespace-nowrap" title="Your advisor left notes on this plan. Open it to read them."
                style={{
                  ...mono, fontSize: '10px', fontWeight: 700, letterSpacing: '0.1em', textTransform: 'uppercase',
                  color: hovered ? '#f2ebe3' : '#7f1d1d', border: `1px solid ${hovered ? 'rgba(242,235,227,0.5)' : 'rgba(127,29,29,0.35)'}`,
                  borderRadius: '3px', padding: '2px 7px', transition: 'color 0.35s, border-color 0.35s',
                }}>
                {newNotes} new advisor note{newNotes === 1 ? '' : 's'}
              </span>
            )}
            {deleteFailed ? (
              <span className="text-xs whitespace-nowrap" role="alert"
                style={{ ...mono, color: hovered ? '#fecaca' : '#b91c1c', transition: 'color 0.35s' }}>
                Couldn't delete. Try again.
              </span>
            ) : (
              <span className="text-xs whitespace-nowrap"
                style={{ ...mono, color: faint, transition: 'color 0.35s' }}>
                Edited {plan.lastEdited}
              </span>
            )}
            {onRename && (
              <Button3D
                onDark={hovered}
                onClick={e => { e.stopPropagation(); setDraft(plan.name); setRenaming(true) }}
              >
                Rename
              </Button3D>
            )}
            <Button3D
              onDark={hovered}
              onClick={e => { e.stopPropagation(); onDuplicate?.() }}
              title="Make a copy to try a what-if"
            >
              Duplicate
            </Button3D>
            <Button3D
              onDark={hovered}
              tone="danger"
              onClick={e => { e.stopPropagation(); setConfirmDelete(true) }}
            >
              Delete
            </Button3D>
          </div>
        )}
      </div>

      {/* ── Open action ──────────────────────────────────────────── */}
      <Button3D
        variant="primary"
        onClick={e => { e.stopPropagation(); onOpenPlan?.(plan) }}
        style={{
          flex: '0 0 auto',
          alignSelf: 'center',
          margin: '10px 12px 10px 0',
          padding: '13px 30px',
          fontSize: '11px',
          fontWeight: 700,
          textTransform: 'uppercase',
          letterSpacing: '0.18em',
          whiteSpace: 'nowrap',
        }}
      >
        Open Plan →
      </Button3D>
    </div>
  )
}
