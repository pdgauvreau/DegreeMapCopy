import { useState } from 'react'
import { SIDEBAR_DEFAULT, SIDEBAR_MIN, SIDEBAR_MAX } from '../lib/useSidebarWidth'

const KEY_STEP = 16

/* Drag handle on the sidebar's right edge. Drag to resize, double-click to
   reset, or focus it and use the arrow keys. Sits in the gap between the
   sidebar and the plan, and shows a line on hover or while dragging. */
export default function SidebarResizer({ width, onResize }) {
  const [drag, setDrag] = useState(null) // { startX, startWidth } while dragging
  const [hovered, setHovered] = useState(false)
  const lit = hovered || drag

  return (
    <div
      role="separator"
      aria-orientation="vertical"
      aria-label="Resize requirements sidebar"
      aria-valuenow={width}
      aria-valuemin={SIDEBAR_MIN}
      aria-valuemax={SIDEBAR_MAX}
      tabIndex={0}
      title="Drag to resize · double-click to reset"
      onPointerDown={e => {
        e.preventDefault()
        e.currentTarget.setPointerCapture(e.pointerId)
        setDrag({ startX: e.clientX, startWidth: width })
      }}
      onPointerMove={e => { if (drag) onResize(drag.startWidth + e.clientX - drag.startX) }}
      onPointerUp={() => setDrag(null)}
      onPointerCancel={() => setDrag(null)}
      onDoubleClick={() => onResize(SIDEBAR_DEFAULT)}
      onKeyDown={e => {
        if (e.key === 'ArrowLeft')  { e.preventDefault(); onResize(width - KEY_STEP) }
        if (e.key === 'ArrowRight') { e.preventDefault(); onResize(width + KEY_STEP) }
      }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        position: 'absolute', top: '32px', bottom: 0, right: '10px', width: '12px',
        cursor: 'col-resize', touchAction: 'none', zIndex: 2,
        display: 'flex', justifyContent: 'center',
      }}
    >
      <span aria-hidden="true" style={{
        width: '2px', height: '100%', borderRadius: '1px',
        backgroundColor: lit ? '#7f1d1d' : 'transparent',
        opacity: drag ? 1 : 0.5,
        transition: 'background-color 0.15s, opacity 0.15s',
      }} />
    </div>
  )
}
