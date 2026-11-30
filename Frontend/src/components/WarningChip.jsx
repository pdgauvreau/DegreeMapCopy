import { mono } from '../constants/theme'

// Red alert chip for plan problems (unmet prerequisites, a full-time
// semester short on credits). Red is reserved for these, so they stand out.
// tone="caution" is the amber version for soft warnings that don't block
// anything, e.g. a course placed in a term it usually isn't offered.
const TONES = {
  alert:   { color: '#fde2e2', backgroundColor: '#7f1d1d', border: '1px solid #dc2626' },
  caution: { color: '#4a2c05', backgroundColor: '#fbe7b8', border: '1px solid #c98a12' },
}

export default function WarningChip({ title, style, tone = 'alert', children }) {
  return (
    <p
      role={tone === 'alert' ? 'alert' : 'note'}
      title={title}
      style={{
        ...mono,
        display: 'inline-flex', alignItems: 'flex-start', gap: '5px',
        fontSize: '9px', fontWeight: 700, lineHeight: '1.5',
        letterSpacing: '0.06em', textTransform: 'uppercase',
        ...TONES[tone], borderRadius: '3px',
        padding: '2px 6px',
        ...style,
      }}
    >
      <svg width="9" height="9" viewBox="0 0 12 12" fill="none" style={{ flexShrink: 0, marginTop: '2px' }} aria-hidden="true">
        <path d="M6 1.2 11 10.5H1L6 1.2Z" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" />
        <line x1="6" y1="4.8" x2="6" y2="7.2" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
        <circle cx="6" cy="8.9" r="0.7" fill="currentColor" />
      </svg>
      <span>{children}</span>
    </p>
  )
}
