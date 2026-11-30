import { mono } from '../constants/theme'
import { SEMESTER_KINDS, ABROAD } from '../constants/semesterKinds'

/* Choose what a semester is (Regular / Study abroad / Gap), plus an optional
   note for study abroad and gaps. Used when adding a semester and when
   changing one. */
export default function SemesterKindPicker({ kind, note, onKindChange, onNoteChange }) {
  const current = SEMESTER_KINDS.find(k => k.value === kind) ?? SEMESTER_KINDS[0]
  const accent = k => (k === 'abroad' ? ABROAD.color : k === 'gap' ? '#756859' : '#7f1d1d')

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      <div role="radiogroup" aria-label="Semester type" style={{ display: 'flex', gap: '6px' }}>
        {SEMESTER_KINDS.map(k => {
          const on = k.value === kind
          return (
            <button
              key={k.value}
              type="button"
              role="radio"
              aria-checked={on}
              onClick={() => onKindChange(k.value)}
              style={{
                ...mono, flex: 1, padding: '8px 6px', borderRadius: '5px', cursor: 'pointer',
                fontSize: '10px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em',
                border: `1px solid ${on ? accent(k.value) : '#bfb2a5'}`,
                color: on ? '#f2ebe3' : '#756859',
                backgroundColor: on ? accent(k.value) : 'transparent',
                transition: 'background-color 0.15s, border-color 0.15s, color 0.15s',
              }}
            >
              {k.label}
            </button>
          )
        })}
      </div>
      <p className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.5 }}>{current.blurb}</p>
      {current.notePlaceholder && (
        <input
          value={note}
          onChange={e => onNoteChange(e.target.value)}
          maxLength={120}
          placeholder={current.notePlaceholder}
          aria-label={kind === 'abroad' ? 'Where' : 'What'}
          style={{
            ...mono, width: '100%', padding: '9px 12px', fontSize: '12px', color: '#4a2216',
            backgroundColor: '#f8f4f0', border: '1px solid #bfb2a5', borderRadius: '5px',
            outline: 'none', boxSizing: 'border-box',
          }}
          onFocus={e => e.target.style.borderColor = '#7f1d1d'}
          onBlur={e => e.target.style.borderColor = '#bfb2a5'}
        />
      )}
    </div>
  )
}
