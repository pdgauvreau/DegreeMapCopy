import { useState } from 'react'
import { mono } from '../constants/theme'
import { ABROAD } from '../constants/semesterKinds'

// An open spot in a semester from a premade track, e.g. "Gen Ed (DV)" or
// "CS Elective". Click to choose a course for it; × dismisses it. Optional
// slots ("Free Elective, if needed") are fainter.
// A study abroad placeholder ("Abroad elective") is solid blue rather than
// dashed: its credits already count. Clicking it swaps in a U course.
export default function SlotCard({ slot, compact = false, onOpen, onDismiss }) {
  const [hovered, setHovered] = useState(false)
  const faint = slot.is_optional && !hovered
  const ph = slot.is_placeholder
  const accent = ph ? ABROAD.color : '#7f1d1d'

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => onOpen(slot)}
      onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onOpen(slot) } }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      title={ph ? `${slot.label}: placeholder credits. Click to swap in the U course.` : `Choose a course for ${slot.label}`}
      style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '6px',
        padding: compact ? '5px 7px' : '8px 12px',
        border: `1px ${ph ? 'solid' : 'dashed'} ${hovered ? accent : ph ? ABROAD.border : '#b8aca2'}`,
        borderRadius: compact ? '4px' : '5px',
        backgroundColor: ph ? ABROAD.tint : hovered ? 'rgba(127,29,29,0.04)' : 'transparent',
        opacity: faint ? 0.6 : 1,
        cursor: 'pointer',
        transition: 'border-color 0.15s, background-color 0.15s, opacity 0.15s',
      }}
    >
      <div style={{ minWidth: 0 }}>
        <p className="uppercase" style={{
          ...mono, fontSize: compact ? '10px' : '11px', fontWeight: 700, letterSpacing: '0.06em',
          color: ph ? ABROAD.color : hovered ? '#7f1d1d' : '#756859', lineHeight: '1.5',
          overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: compact ? 'nowrap' : 'normal',
        }}>
          {slot.label}
        </p>
        {!compact && (
          <p style={{ ...mono, fontSize: '9px', color: '#998b7e', textTransform: 'uppercase', letterSpacing: '0.1em' }}>
            {ph ? 'Placeholder · counts' : 'Choose a course'}
          </p>
        )}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
        <span style={{ ...mono, fontSize: compact ? '9px' : '11px', color: ph ? ABROAD.color : '#998b7e', fontWeight: ph ? 700 : 400 }}>{slot.credits}cr</span>
        <button
          onClick={e => { e.stopPropagation(); onDismiss(slot) }}
          title={ph ? 'Remove these placeholder credits' : 'Remove this open slot'}
          aria-label={`Remove ${ph ? 'placeholder' : 'open slot'} ${slot.label}`}
          style={{
            background: 'none', border: 'none', padding: 0, cursor: 'pointer', lineHeight: 1,
            color: '#756859', opacity: hovered ? 0.8 : 0.35, transition: 'opacity 0.15s',
          }}
        >
          <svg width="9" height="9" viewBox="0 0 10 10" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
            <line x1="1" y1="1" x2="9" y2="9" />
            <line x1="9" y1="1" x2="1" y2="9" />
          </svg>
        </button>
      </div>
    </div>
  )
}
