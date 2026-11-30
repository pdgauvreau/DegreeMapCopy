import { useState } from 'react'
import { mono } from '../constants/theme'

const TYPE_LABEL = { major: 'Major', minor: 'Minor', emphasis: 'Emphasis' }

/* The plan's majors and minors, at the top of the sidebar: a chip for each
   (× removes it) and a dropdown to add another. Requirements update to match. */
export default function PlanPrograms({ programs, selectedIds, busy, onAdd, onRemove }) {
  const [confirmRemove, setConfirmRemove] = useState(null)   // program id awaiting "Remove?"
  const selected = selectedIds.map(id => programs.find(p => p.id === id)).filter(Boolean)
  const available = programs.filter(p => !selectedIds.includes(p.id))
  const byType = type => available.filter(p => p.type === type)

  return (
    <section data-tour="programs" style={{ marginBottom: '18px' }}>
      <p className="text-xs uppercase tracking-[0.2em] mb-2" style={{ ...mono, color: '#756859' }}>Programs</p>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '8px' }}>
        {selected.length === 0 && (
          <span className="text-xs" style={{ ...mono, color: '#998b7e' }}>No major or minor yet</span>
        )}
        {selected.map(p => (
          <span key={p.id} style={{
            ...mono, display: 'inline-flex', alignItems: 'center', gap: '6px',
            fontSize: '10px', letterSpacing: '0.06em', textTransform: 'uppercase',
            color: '#7f1d1d', backgroundColor: '#f1eeeb', border: '1px solid #e0d6cc',
            borderRadius: '3px', padding: '3px 6px 3px 8px',
          }}>
            {p.name} · {TYPE_LABEL[p.type] ?? p.type}
            {confirmRemove === p.id ? (
              <>
                <button onClick={() => { setConfirmRemove(null); onRemove(p.id) }} disabled={busy}
                  style={{ ...mono, background: 'none', border: 'none', padding: 0, cursor: 'pointer', fontSize: '10px', color: '#b91c1c', fontWeight: 700 }}>
                  Remove
                </button>
                <button onClick={() => setConfirmRemove(null)}
                  style={{ ...mono, background: 'none', border: 'none', padding: 0, cursor: 'pointer', fontSize: '10px', color: '#756859' }}>
                  Keep
                </button>
              </>
            ) : (
              <button onClick={() => setConfirmRemove(p.id)} disabled={busy}
                title={`Remove ${p.name} from this plan`} aria-label={`Remove ${p.name} from this plan`}
                style={{ background: 'none', border: 'none', padding: 0, cursor: 'pointer', color: '#756859', lineHeight: 1 }}>
                ×
              </button>
            )}
          </span>
        ))}
      </div>

      {available.length > 0 && (
        <select
          value=""
          disabled={busy}
          onChange={e => { if (e.target.value) onAdd(Number(e.target.value)) }}
          aria-label="Add a major or minor"
          style={{
            ...mono, width: '100%', height: '28px', fontSize: '10px', letterSpacing: '0.06em',
            color: '#4a2216', backgroundColor: 'rgba(242,235,227,0.5)',
            border: '1px dashed #998b7e', borderRadius: '4px', padding: '0 6px', cursor: 'pointer',
          }}
        >
          <option value="">{busy ? 'Updating…' : '+ Add a major or minor'}</option>
          {['major', 'minor', 'emphasis'].map(type => byType(type).length > 0 && (
            <optgroup key={type} label={`${TYPE_LABEL[type]}s`}>
              {byType(type).map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </optgroup>
          ))}
        </select>
      )}
    </section>
  )
}
