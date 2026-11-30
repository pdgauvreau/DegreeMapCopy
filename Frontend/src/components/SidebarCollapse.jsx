import { useState } from 'react'
import { mono } from '../constants/theme'

// "« Hide" at the top of the sidebar, beside its resize handle
export function SidebarHideButton({ onHide }) {
  const [hovered, setHovered] = useState(false)
  return (
    <button
      onClick={onHide}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      title="Hide the sidebar"
      aria-label="Hide the requirements sidebar"
      className="uppercase"
      style={{
        ...mono, position: 'absolute', top: '8px', right: '24px', zIndex: 3,
        background: 'none', border: 'none', padding: '2px 4px', cursor: 'pointer',
        fontSize: '10px', letterSpacing: '0.14em',
        color: hovered ? '#7f1d1d' : '#998b7e', transition: 'color 0.15s',
      }}
    >
      « Hide
    </button>
  )
}

// Slim tab on the left edge that brings a hidden sidebar back
export function SidebarShowTab({ onShow }) {
  const [hovered, setHovered] = useState(false)
  return (
    <button
      onClick={onShow}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      title="Show the requirements sidebar"
      aria-label="Show the requirements sidebar"
      className="uppercase"
      style={{
        ...mono, alignSelf: 'flex-start', marginTop: '32px', marginRight: '16px', flexShrink: 0,
        writingMode: 'vertical-rl',
        padding: '12px 5px', fontSize: '10px', letterSpacing: '0.18em',
        color: hovered ? '#f2ebe3' : '#7f1d1d',
        backgroundColor: hovered ? '#7f1d1d' : 'rgba(127,29,29,0.06)',
        border: '1px solid rgba(127,29,29,0.35)', borderRadius: '5px',
        cursor: 'pointer', transition: 'color 0.15s, background-color 0.15s',
      }}
    >
      Requirements »
    </button>
  )
}
