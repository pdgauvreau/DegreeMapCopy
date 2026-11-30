import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { mono } from '../constants/theme'
import Button3D from './Button3D'

const CIS_URL = 'https://cis.utah.edu'

// "ME EN 4000" -> { subject: "ME EN", number: "4000" }
const splitCode = code => {
  const at = code.lastIndexOf(' ')
  return { subject: code.slice(0, at), number: code.slice(at + 1) }
}

const csvCell = v => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v))

/* Export for Schedule Builder: the U's Schedule Builder (in Campus Information
   Services) has no way for another site to fill its cart, so this lays out the
   chosen semesters' courses the way its "Add Course" asks for them (subject,
   then course number), to copy over one by one or all at once, or download. */
export default function ScheduleBuilderExportModal({ semesters, onClose }) {
  // Semesters with courses still to take; completed ones are already done
  const exportable = semesters
    .map(s => ({ ...s, courses: s.courses.filter(c => c.status !== 'completed') }))
    .filter(s => s.courses.length > 0 && s.kind !== 'gap')
  const [picked, setPicked] = useState(() => new Set(exportable.slice(0, 1).map(s => s.id)))
  const [copied, setCopied] = useState(null)   // what was just copied, for the confirmation

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const chosen = exportable.filter(s => picked.has(s.id))
  const toggle = id => setPicked(prev => {
    const next = new Set(prev)
    next.has(id) ? next.delete(id) : next.add(id)
    return next
  })

  const copy = async (text, what) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(what)
    } catch {
      setCopied('Copy failed: select the text and copy it instead')
    }
  }

  const asText = chosen.map(s => `${s.term}\n${s.courses.map(c => `  ${c.code} (${c.credits} cr) ${c.name ?? ''}`.trimEnd()).join('\n')}`).join('\n\n')

  const download = () => {
    const rows = [['Term', 'Subject', 'Course Number', 'Title', 'Credits']]
    chosen.forEach(s => s.courses.forEach(c => {
      const { subject, number } = splitCode(c.code)
      rows.push([s.term, subject, number, c.name ?? '', c.credits])
    }))
    const blob = new Blob([rows.map(r => r.map(csvCell).join(',')).join('\n')], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'schedule-builder-courses.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  const labelStyle = {
    ...mono, fontSize: '10px', fontWeight: 700, textTransform: 'uppercase',
    letterSpacing: '0.16em', color: '#756859', display: 'block', marginBottom: '6px',
  }
  const smallButton = {
    ...mono, fontSize: '9px', fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase',
    padding: '3px 7px', borderRadius: '3px', cursor: 'pointer', color: '#4a2216',
    backgroundColor: 'transparent', border: '1px solid #bfb2a5',
  }

  return createPortal(
    <div onClick={onClose} style={{
      position: 'fixed', inset: 0, backgroundColor: 'rgba(58, 34, 21, 0.45)', zIndex: 1100,
      display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px',
    }}>
      <div role="dialog" aria-labelledby="sb-title" onClick={e => e.stopPropagation()} style={{
        backgroundColor: '#f2ebe3', borderRadius: '6px', width: '100%', maxWidth: '560px',
        maxHeight: 'calc(100vh - 48px)', display: 'flex', flexDirection: 'column',
        boxShadow: '0 16px 48px rgba(58,34,21,0.22)', overflow: 'hidden',
      }}>
        <div style={{ padding: '20px 24px 14px', borderBottom: '1px solid #e0d6cc', flexShrink: 0 }}>
          <p style={{ ...mono, fontSize: '10px', textTransform: 'uppercase', letterSpacing: '0.2em', color: '#756859', marginBottom: '4px' }}>
            Registration
          </p>
          <h2 id="sb-title" style={{ fontSize: '16px', fontWeight: 700, color: '#4a2216' }}>Export for Schedule Builder</h2>
        </div>

        <div style={{ padding: '18px 24px 22px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <p className="text-xs" style={{ color: '#5a3a2a', lineHeight: 1.55 }}>
            Schedule Builder lives inside Campus Information Services, which doesn&apos;t let other sites fill your
            cart. Here are your courses the way its <strong>Add Course</strong> asks for them: pick the subject,
            then type the course number. Open CIS → Registration → Add Class → Schedule Builder alongside this.
          </p>

          {exportable.length === 0 ? (
            <p style={{ ...mono, fontSize: '11px', color: '#7f1d1d' }}>No semesters with courses to take yet.</p>
          ) : (
            <div>
              <span style={labelStyle}>Semesters</span>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {exportable.map(s => (
                  <label key={s.id} style={{
                    ...mono, fontSize: '10px', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase',
                    display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '5px 9px', borderRadius: '4px', cursor: 'pointer',
                    border: `1px solid ${picked.has(s.id) ? '#7f1d1d' : '#bfb2a5'}`, color: picked.has(s.id) ? '#7f1d1d' : '#756859',
                  }}>
                    <input type="checkbox" checked={picked.has(s.id)} onChange={() => toggle(s.id)} />
                    {s.term}
                  </label>
                ))}
              </div>
            </div>
          )}

          {chosen.map(s => (
            <div key={s.id}>
              <span style={labelStyle}>{s.term} · {s.courses.reduce((n, c) => n + c.credits, 0)} cr</span>
              <table style={{ width: '100%', borderCollapse: 'collapse', ...mono, fontSize: '11px', color: '#4a2216' }}>
                <thead>
                  <tr style={{ color: '#998b7e', fontSize: '9px', textTransform: 'uppercase', letterSpacing: '0.1em', textAlign: 'left' }}>
                    <th style={{ padding: '3px 6px', fontWeight: 400 }}>Subject</th>
                    <th style={{ padding: '3px 6px', fontWeight: 400 }}>Number</th>
                    <th style={{ padding: '3px 6px', fontWeight: 400 }}>Title</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {s.courses.map(c => {
                    const { subject, number } = splitCode(c.code)
                    return (
                      <tr key={c.id} style={{ borderTop: '1px solid #e0d6cc' }}>
                        <td style={{ padding: '5px 6px', fontWeight: 700 }}>{subject}</td>
                        <td style={{ padding: '5px 6px', fontWeight: 700 }}>{number}</td>
                        <td style={{ padding: '5px 6px', fontFamily: 'inherit', color: '#756859', maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{c.name}</td>
                        <td style={{ padding: '5px 6px', textAlign: 'right' }}>
                          <button type="button" style={smallButton} onClick={() => copy(number, `${c.code}: copied ${number}`)}
                            title={`Copy ${number}, to paste after choosing ${subject}`}>
                            Copy #
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          ))}

          {copied && <p role="status" style={{ ...mono, fontSize: '10px', color: '#15803d' }}>{copied}</p>}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', flexWrap: 'wrap', marginTop: '4px' }}>
            <Button3D type="button" onClick={onClose}>Close</Button3D>
            <Button3D type="button" onClick={download} disabled={chosen.length === 0}>Download CSV</Button3D>
            <Button3D type="button" onClick={() => copy(asText, 'Course list copied')} disabled={chosen.length === 0}>Copy list</Button3D>
            <Button3D variant="primary" type="button" onClick={() => window.open(CIS_URL, '_blank', 'noopener')}
              style={{ padding: '8px 14px', fontSize: '11px', textTransform: 'uppercase', letterSpacing: '0.14em' }}>
              Open CIS ↗
            </Button3D>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  )
}
