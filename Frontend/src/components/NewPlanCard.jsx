import { useState } from 'react'
import { mono, surface3D } from '../constants/theme'

export default function NewPlanCard({ onClick }) {
  const [hovered, setHovered] = useState(false)
  const [pressed, setPressed] = useState(false)

  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => { setHovered(false); setPressed(false) }}
      onMouseDown={() => setPressed(true)}
      onMouseUp={() => setPressed(false)}
      style={{
        ...surface3D({ hovered, pressed }),
        display: 'flex',
        alignItems: 'center',
        gap: '16px',
        padding: '16px 28px',
      }}
    >
      <div style={{
        width: '28px', height: '28px',
        border: `1px dashed ${hovered || pressed ? '#7f1d1d' : '#998b7e'}`,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        color: hovered || pressed ? '#7f1d1d' : '#998b7e', fontSize: '18px', lineHeight: 1,
        flex: '0 0 auto',
        transition: 'color 0.13s ease, border-color 0.13s ease',
      }}>
        +
      </div>
      <p className="text-xs font-bold uppercase tracking-[0.18em]" style={{ ...mono, color: '#756859' }}>
        New Plan
      </p>
      <p className="text-xs" style={{ ...mono, color: '#998b7e' }}>
        Create a degree plan
      </p>
    </div>
  )
}
